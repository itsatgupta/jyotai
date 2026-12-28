"""NEXT-V150: the full Dasha timeline: nine Mahadashas of nine Antardashas from birth, and what is
completed, current and upcoming at the chosen instant."""

import logging
from datetime import UTC, date, datetime, time, timedelta

import pytest
from fastapi.testclient import TestClient

from astrologer.application.dasha_timeline import TimelineInstantError, build_dasha_timeline
from astrologer.astrology.chart import Chart, ChartEngine
from astrologer.astrology.dasha import DashaLord, VimshottariDashaEngine
from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider
from astrologer.birth.models import BirthInput
from astrologer.main import create_app

NOW = datetime(2026, 12, 28, 6, tzinfo=UTC)
YEAR = timedelta(days=365.25)
BODY = {
    "birth_input": {
        "display_name": "Synthetic Person",
        "place_name": "Synthetic Town",
        "birth_date": "1990-05-15",
        "birth_time": "10:30:00",
        "timezone": "Asia/Kolkata",
        "latitude": 28.6139,
        "longitude": 77.209,
    },
    "as_of": "2026-12-28T06:00:00Z",
}


def _chart(year: int = 1990, month: int = 5, day: int = 15) -> Chart:
    return ChartEngine(SwissEphemerisProvider()).calculate(
        BirthInput(
            birth_date=date(year, month, day),
            birth_time=time(10, 30),
            timezone="Asia/Kolkata",
            latitude=28.6139,
            longitude=77.209,
        )
    )


@pytest.mark.parametrize("birth", [(1990, 5, 15), (1956, 2, 29), (2024, 11, 3), (1975, 8, 9)])
def test_the_cycle_is_the_engines_own_periods(birth: tuple[int, int, int]) -> None:
    chart = _chart(*birth)
    engine = VimshottariDashaEngine()
    cycle = engine.cycle(chart)
    assert len(cycle) == 9 and {period.lord for period in cycle} == set(DashaLord)
    assert all(len(period.antardashas) == 9 for period in cycle)
    assert all(a.end == b.start for a, b in zip(cycle, cycle[1:], strict=False))
    assert abs((cycle[-1].end - cycle[0].start) - 120 * YEAR) < timedelta(seconds=1)
    through = cycle[-1].end
    assert engine.calculate(chart, through).mahadashas[:9] == cycle


@pytest.mark.parametrize("birth", [(1990, 5, 15), (1956, 2, 29), (2024, 11, 3), (1975, 8, 9)])
def test_the_current_periods_are_the_active_dasha(birth: tuple[int, int, int]) -> None:
    chart = _chart(*birth)
    engine = VimshottariDashaEngine()
    timeline = build_dasha_timeline(chart, engine, NOW)
    chain = engine.at(chart, NOW)
    [major] = [period for period in timeline.mahadashas if period.status == "current"]
    [minor] = [period for period in major.antardashas if period.status == "current"]
    assert (major.lord, major.start, major.end) == (
        chain.mahadasha.lord,
        chain.mahadasha.start,
        chain.mahadasha.end,
    )
    assert (minor.lord, minor.start, minor.end) == (
        chain.antardasha.lord,
        chain.antardasha.start,
        chain.antardasha.end,
    )
    every = [p for period in timeline.mahadashas for p in (period, *period.antardashas)]
    assert sum(period.status == "current" for period in every) == 2
    for period in every:
        assert (period.status == "completed") == (period.end <= NOW)
        assert (period.status == "upcoming") == (period.start > NOW)


def test_only_the_first_mahadasha_was_running_at_birth() -> None:
    chart = _chart()
    timeline = build_dasha_timeline(chart, VimshottariDashaEngine(), NOW)
    birth = chart.birth_input.utc_datetime
    assert [p.running_at_birth for p in timeline.mahadashas] == [True] + [False] * 8
    first = timeline.mahadashas[0]
    assert first.start < birth < first.end
    before = [minor.before_birth for minor in first.antardashas]
    assert before == sorted(before, reverse=True)
    assert [m.running_at_birth for m in first.antardashas].index(True) == sum(before)
    assert not any(m.before_birth for p in timeline.mahadashas[1:] for m in p.antardashas)


def test_a_boundary_belongs_to_the_next_period_and_the_cycle_ends() -> None:
    chart = _chart()
    engine = VimshottariDashaEngine()
    cycle = engine.cycle(chart)
    at_boundary = build_dasha_timeline(chart, engine, cycle[2].start)
    assert [p.status for p in at_boundary.mahadashas[:4]] == [
        "completed",
        "completed",
        "current",
        "upcoming",
    ]
    after = build_dasha_timeline(chart, engine, cycle[-1].end)
    assert not after.as_of_in_cycle
    assert {period.status for period in after.mahadashas} == {"completed"}


def test_an_instant_before_the_birth_is_refused() -> None:
    with pytest.raises(TimelineInstantError):
        build_dasha_timeline(
            _chart(1990), VimshottariDashaEngine(), datetime(1980, 1, 1, tzinfo=UTC)
        )
    with pytest.raises(TimelineInstantError):
        build_dasha_timeline(_chart(1990), VimshottariDashaEngine(), datetime(2020, 1, 1))


def test_the_endpoint_answers_and_logs_no_birth_detail(caplog: pytest.LogCaptureFixture) -> None:
    client = TestClient(create_app())
    with caplog.at_level(logging.DEBUG):
        response = client.post("/api/v1/dasha/timeline", json=BODY)
    assert response.status_code == 200
    data = response.json()
    assert len(data["mahadashas"]) == 9 and data["timezone"] == "Asia/Kolkata"
    assert not {"Synthetic", "1990", "28.6139"} & set(caplog.text.split())
    assert "Synthetic" not in response.text


def test_the_endpoint_refuses_a_date_before_birth_and_unknown_fields() -> None:
    client = TestClient(create_app())
    early = client.post("/api/v1/dasha/timeline", json={**BODY, "as_of": "1980-01-01T00:00:00Z"})
    assert early.status_code == 422
    extra = client.post("/api/v1/dasha/timeline", json={**BODY, "question": "x"})
    assert extra.status_code == 422
