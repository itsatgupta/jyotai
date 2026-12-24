"""NEXT-TRANSITS-01: combustion, Gajakesari yoga's second clause, transits (gochara), the
transit questions, the transit readings and their review pack, and the cross-check.

Synthetic births only.  A unit case may place planets where no sky could (its longitudes are set
by hand); the calculated cases use real ephemeris positions for synthetic births.
"""

import json
import logging
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from functools import cache
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

import astrologer.api.analyze as analyze_api
from astrologer.application.consultation import ConsultationStore
from astrologer.application.transits import (
    MOON_LINE,
    POSITION_LINE,
    RETROGRADE_LINE,
    SADE_SATI_LINE,
    UNAVAILABLE_LINE,
    VERDICT_LINE,
    build_transits,
    date_label,
    fixed_texts,
    instant_for,
    transit_line,
)
from astrologer.application.yogas import (
    CONDITIONS,
    GAJAKESARI_SECOND_CONDITION,
    build_yogas,
)
from astrologer.astrology.chart import Chart, ChartEngine, ZodiacSign
from astrologer.astrology.combustion import (
    COMBUSTION_ORBS,
    RETROGRADE_ORBS,
    chart_combustion,
    combustion_fact,
    separation_from_sun,
)
from astrologer.astrology.ephemeris import CelestialBody
from astrologer.astrology.gochara import (
    GOCHARA_BODIES,
    MAX_SPEED_DEGREES_PER_DAY,
    GocharaEngine,
    GocharaRangeError,
    count_signs,
)
from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider
from astrologer.astrology.yogas import YOGAS_VERSION, YogaKind, gajakesari_yoga
from astrologer.birth.models import BirthInput
from astrologer.common.config import Settings
from astrologer.composition.no_repeat import sentences
from astrologer.composition.transit_guard import (
    transit_reading_violation,
    transit_wording_violation,
)
from astrologer.composition.yoga_guard import yoga_wording_violation
from astrologer.knowledge.owner_approval import (
    OWNER_APPROVED,
    OWNER_APPROVED_LABEL,
    REVIEWER_LABEL,
    before_whole_approval,
)
from astrologer.knowledge.plain_words_review import transit_texts
from astrologer.knowledge.transit_interpretation import (
    TRANSIT_SOURCES,
    ReviewerApproval,
    active_transit_interpretation,
)
from astrologer.knowledge.transit_review_pack import apply_review, render
from astrologer.main import create_app
from astrologer.questions.transit_scope import TransitQuestionKind, transit_question
from astrologer.validation import transits_crosscheck

REPO = Path(__file__).resolve().parents[3]
PACK = REPO / "docs" / "review" / "transit-review-pack.md"
CROSSCHECK = REPO / "docs" / "validation" / "TRANSITS-CROSSCHECK.md"
B = CelestialBody
S = ZodiacSign
SIGNS = list(ZodiacSign)
DELHI = {"timezone": "Asia/Kolkata", "latitude": 28.61, "longitude": 77.21}
EXAMPLE = {"birth_date": "1990-01-21", "birth_time": "12:00:00", **DELHI}
ON = date(2026, 12, 20)


@cache
def _calculated(birth: tuple[tuple[str, Any], ...]) -> Chart:
    return ChartEngine(SwissEphemerisProvider()).calculate(BirthInput.model_validate(dict(birth)))


def _chart(birth: dict[str, Any]) -> Chart:
    return _calculated(tuple(sorted(birth.items())))


def _noon(day: str) -> Chart:
    return _chart({"birth_date": day, "birth_time": "12:00:00", **DELHI})


def placed(lagna: ZodiacSign, retrograde: tuple[CelestialBody, ...] = (), **where: float) -> Chart:
    """A D1 with ``lagna`` rising and each named planet at the sidereal longitude given (the
    others far from every sign used here); signs and houses follow the longitudes."""
    base = _chart(EXAMPLE)
    start = SIGNS.index(lagna)
    defaults = {
        B.SUN: 125.0,
        B.MOON: 5.0,
        B.MARS: 185.0,
        B.MERCURY: 245.0,
        B.JUPITER: 305.0,
        B.VENUS: 35.0,
        B.SATURN: 65.0,
        B.RAHU: 95.0,
        B.KETU: 275.0,
    }
    planets = []
    for planet in base.planets:
        longitude = Decimal(str(where.get(planet.body.value, defaults[planet.body])))
        sign = SIGNS[int(longitude // 30)]
        planets.append(
            planet.model_copy(
                update={
                    "longitude": longitude,
                    "sign": sign,
                    "degree_in_sign": longitude % 30,
                    "house_number": (SIGNS.index(sign) - start) % 12 + 1,
                    "retrograde": planet.body in retrograde,
                }
            )
        )
    return base.model_copy(
        update={
            "ascendant": base.ascendant.model_copy(update={"sign": lagna}),
            "houses": tuple(
                house.model_copy(update={"sign": SIGNS[(start + house.number - 1) % 12]})
                for house in base.houses
            ),
            "planets": tuple(planets),
        }
    )


# --- combustion -----------------------------------------------------------------------------------


def test_the_orbs_are_the_surya_siddhantas() -> None:
    assert {body.value: int(orb) for body, orb in COMBUSTION_ORBS.items()} == {
        "moon": 12,
        "mars": 17,
        "mercury": 14,
        "jupiter": 11,
        "venus": 10,
        "saturn": 15,
    }
    assert {body.value: int(orb) for body, orb in RETROGRADE_ORBS.items()} == {
        "mercury": 12,
        "venus": 8,
    }


def test_the_distance_is_the_shorter_way_round() -> None:
    assert separation_from_sun(Decimal("355"), Decimal("5")) == Decimal("10")
    assert separation_from_sun(Decimal("5"), Decimal("355")) == Decimal("10")
    assert separation_from_sun(Decimal("100"), Decimal("280")) == Decimal("180")


@pytest.mark.parametrize(
    ("body", "distance", "retrograde", "combust"),
    [
        (B.JUPITER, "10.999", False, True),
        (B.JUPITER, "11", False, False),  # exactly the orb: not closer than it
        (B.MERCURY, "13", False, True),
        (B.MERCURY, "13", True, False),  # retrograde: the smaller orb, 12
        (B.MERCURY, "11.9", True, True),
        (B.VENUS, "9", False, True),
        (B.VENUS, "9", True, False),  # retrograde: 8
        (B.SATURN, "14.99", True, True),  # Saturn has one orb, retrograde or not
        (B.MOON, "12", False, False),
    ],
)
def test_combustion_edges(
    body: CelestialBody, distance: str, retrograde: bool, combust: bool
) -> None:
    fact = combustion_fact(
        body, Decimal("100") + Decimal(distance), Decimal("100"), retrograde=retrograde
    )
    assert fact.combust is combust
    assert fact.retrograde_orb is (retrograde and body in RETROGRADE_ORBS)


def test_the_sun_and_the_nodes_are_never_combust() -> None:
    with pytest.raises(ValueError):
        combustion_fact(B.RAHU, Decimal("1"), Decimal("1"), retrograde=True)
    facts = chart_combustion(_chart(EXAMPLE)).facts
    assert [fact.body for fact in facts] == [
        B.MOON,
        B.MARS,
        B.MERCURY,
        B.JUPITER,
        B.VENUS,
        B.SATURN,
    ]


def test_the_context_snapshot_carries_the_charts_combustion() -> None:
    client = TestClient(create_app(Settings(_env_file=None, llm_enabled=False)))  # type: ignore[call-arg]
    data = client.post(
        "/api/v1/context/snapshot",
        json={"birth_input": EXAMPLE, "as_of": "2026-12-20T00:00:00+00:00"},
    ).json()
    facts = {fact["body"]: fact for fact in data["d1_combustion"]["facts"]}
    assert set(facts) == {"moon", "mars", "mercury", "jupiter", "venus", "saturn"}
    assert data["d1_combustion"]["methodology"]["version"] == "combustion-v1"
    expected = chart_combustion(_chart(EXAMPLE)).by_body()
    assert all(facts[b.value]["combust"] is expected[b].combust for b in expected)
    assert [body for body, fact in facts.items() if fact["combust"]] == ["venus", "saturn"]


# --- Gajakesari yoga's second clause ----------------------------------------------------------


def _second_clause_chart(**changes: float) -> Chart:
    # Aries Lagna; the Moon in Aries; Venus and Mercury in Libra (the 7th from the Moon); Jupiter
    # in Leo (the 5th: not a kendra); the Sun in Capricorn, far from all three.
    where = {"moon": 10.0, "venus": 195.0, "mercury": 200.0, "jupiter": 130.0, "sun": 285.0}
    return placed(S.ARIES, **{**where, **changes})


def test_the_second_clause_alone_makes_gajakesari_yoga() -> None:
    (fact,) = gajakesari_yoga(_second_clause_chart())
    assert fact.gajakesari_clauses == ("moon_aspected_by_three",)
    assert [aspect.planet for aspect in fact.moon_aspects] == [B.VENUS, B.JUPITER, B.MERCURY]
    assert [aspect.moon_counted_from_planet for aspect in fact.moon_aspects] == [7, 9, 7]
    assert [planet.planet for planet in fact.planets] == [B.JUPITER, B.MOON, B.VENUS, B.MERCURY]


@pytest.mark.parametrize(
    "changes",
    [
        {"sun": 200.0},  # Venus and Mercury combust
        {"sun": 135.0},  # Jupiter combust
        {"mercury": 350.0},  # Mercury in Pisces, debilitated (and not in the 7th)
        {"venus": 160.0},  # Venus in Virgo, debilitated (and not aspecting the Moon)
        {"jupiter": 70.0},  # Jupiter in Gemini (the 3rd from the Moon): no aspect, no kendra
    ],
)
def test_the_second_clause_needs_all_three_free_of_debilitation_and_combustion(
    changes: dict[str, float],
) -> None:
    assert gajakesari_yoga(_second_clause_chart(**changes)) == []


def test_a_retrograde_mercury_uses_its_smaller_orb_in_the_clause() -> None:
    # Mercury 13 degrees from the Sun: combust direct (orb 14), not retrograde (orb 12).
    direct = _second_clause_chart(mercury=200.0, sun=213.0, venus=185.0)
    retro = placed(
        S.ARIES,
        retrograde=(B.MERCURY,),
        moon=10.0,
        venus=185.0,
        mercury=200.0,
        jupiter=130.0,
        sun=213.0,
    )
    assert gajakesari_yoga(direct) == []
    (fact,) = gajakesari_yoga(retro)
    assert fact.gajakesari_clauses == ("moon_aspected_by_three",)


def test_a_planet_in_the_moons_own_sign_does_not_aspect_it() -> None:
    # Jupiter with the Moon: the first clause (the 1st from the Moon), not the second.
    (fact,) = gajakesari_yoga(_second_clause_chart(jupiter=15.0))
    assert fact.gajakesari_clauses == ("jupiter_kendra_from_moon",)


def test_synthetic_births_with_the_second_clause() -> None:
    (alone,) = gajakesari_yoga(_noon("1990-06-04"))
    (both,) = gajakesari_yoga(_noon("1993-11-26"))
    assert alone.gajakesari_clauses == ("moon_aspected_by_three",)
    assert both.gajakesari_clauses == ("jupiter_kendra_from_moon", "moon_aspected_by_three")
    assert YOGAS_VERSION == "yogas-v2"


def test_the_second_clause_is_shown_with_its_condition_source_and_walkthrough() -> None:
    for day, conditions in (
        ("1990-06-04", [GAJAKESARI_SECOND_CONDITION]),
        ("1993-11-26", [CONDITIONS[YogaKind.GAJAKESARI], GAJAKESARI_SECOND_CONDITION]),
    ):
        result = build_yogas(_noon(day))
        (yoga,) = [item for item in result.yogas if item.kind is YogaKind.GAJAKESARI]
        assert yoga.condition == " ".join(conditions)
        assert yoga.source_ids == ("bphs.hi.anekayoga.v1-2", "surya_siddhanta.9.6-9.8.10.1")
        assert "none of the three is debilitated or combust" in yoga.met
        assert result.calculation_version == "yogas-v2"
        assert yoga_wording_violation(yoga.condition) is None
        assert yoga_wording_violation(yoga.met) is None
        assert result.plain_words is not None
        texts = [paragraph.text for paragraph in result.plain_words.paragraphs]
        fixed = [p.text for p in result.plain_words.paragraphs if p.topic != "reading"]
        said = [sentence for text in texts for sentence in sentences(text)]
        assert len(said) == len(set(said))
        assert any("the verse's second condition for Gajakesari yoga" in t for t in texts)
        assert all(yoga_wording_violation(text) is None for text in fixed)


def test_in_ten_years_of_noon_births_the_clause_is_rare() -> None:
    # The transit pack's figure (1.2): 1990-1999, noon at New Delhi.
    alone = both = 0
    day = date(1990, 1, 1)
    while day < date(2000, 1, 1):
        facts = gajakesari_yoga(_noon(day.isoformat()))
        if facts and "moon_aspected_by_three" in facts[0].gajakesari_clauses:
            alone += facts[0].gajakesari_clauses == ("moon_aspected_by_three",)
            both += len(facts[0].gajakesari_clauses) == 2
        day += timedelta(days=1)
    assert (alone + both, alone) == (8, 3)


# --- transits (gochara) -----------------------------------------------------------------------


@cache
def _engine() -> GocharaEngine:
    return GocharaEngine(SwissEphemerisProvider())


def test_count_signs_counts_the_starting_sign_as_the_first() -> None:
    assert count_signs(S.ARIES, S.ARIES) == 1
    assert count_signs(S.SCORPIO, S.PISCES) == 5
    assert count_signs(S.PISCES, S.ARIES) == 2


def test_a_snapshot_has_every_planet_between_its_entry_and_exit() -> None:
    chart = _chart(EXAMPLE)
    instant = datetime(2026, 12, 20, 6, 30, tzinfo=UTC)
    snapshot = _engine().snapshot(chart, instant)
    assert [planet.body for planet in snapshot.planets] == list(GOCHARA_BODIES)
    assert snapshot.natal_lagna_sign is S.ARIES and snapshot.natal_moon_sign is S.SCORPIO
    for planet in snapshot.planets:
        assert planet.entered.instant <= instant < planet.leaves.instant
        assert planet.entered.to_sign is planet.sign is planet.leaves.from_sign
        assert planet.house_from_lagna == count_signs(S.ARIES, planet.sign)
        assert planet.house_from_moon == count_signs(S.SCORPIO, planet.sign)
        # The change is to the second: one second before, still the old sign.
        before = _engine().longitude(planet.body, planet.leaves.instant - timedelta(seconds=1))[0]
        after = _engine().longitude(planet.body, planet.leaves.instant)[0]
        assert SIGNS[int(before // 30)] is planet.sign
        assert SIGNS[int(after // 30)] is planet.leaves.to_sign
    by_body = snapshot.by_body()
    rahu, ketu = by_body[B.RAHU], by_body[B.KETU]
    assert count_signs(rahu.sign, ketu.sign) == 7
    assert rahu.leaves.instant == ketu.leaves.instant
    # Jupiter is retrograde in Leo on that date and leaves it back into Cancer.
    jupiter = by_body[B.JUPITER]
    assert jupiter.retrograde and jupiter.leaves.to_sign is S.CANCER and jupiter.leaves.backward


def test_transits_are_calculated_for_1900_to_2100_only() -> None:
    with pytest.raises(GocharaRangeError):
        _engine().snapshot(_chart(EXAMPLE), datetime(1899, 12, 31, tzinfo=UTC))
    with pytest.raises(ValueError):
        _engine().snapshot(_chart(EXAMPLE), datetime(2026, 1, 1))  # no time zone


def test_no_planet_moves_faster_than_its_bound() -> None:
    # The step bound the search relies on, sampled every 12 hours over 2020-2030.
    fastest = dict.fromkeys(GOCHARA_BODIES, 0.0)
    moment = datetime(2020, 1, 1, tzinfo=UTC)
    while moment < datetime(2031, 1, 1, tzinfo=UTC):
        for body in GOCHARA_BODIES:
            fastest[body] = max(fastest[body], abs(float(_engine().longitude(body, moment)[1])))
        moment += timedelta(hours=12)
    assert all(fastest[body] < MAX_SPEED_DEGREES_PER_DAY[body] for body in GOCHARA_BODIES), fastest


def test_saturn_and_jupiter_sign_changes_match_drik_panchang_within_a_day() -> None:
    rows, extra = transits_crosscheck.cross_check(_engine())
    assert len(rows) == 23 and extra == 0
    assert all(row.passed and row.same_date for row in rows)
    assert max(abs(row.difference_minutes or 0) for row in rows) <= 120


def test_the_cross_check_notices_a_wrong_date() -> None:
    wrong = transits_crosscheck.Published(B.SATURN, "March 31, 2025 11:01 PM", "Meena", False)
    nearest = min(
        transits_crosscheck.calculated_changes(_engine())[B.SATURN],
        key=lambda change: abs(change.instant - wrong.instant),
    )
    assert not transits_crosscheck.Row(wrong, nearest).passed


def test_the_cross_check_document_is_current() -> None:
    rows, extra = transits_crosscheck.cross_check(_engine())
    assert CROSSCHECK.read_text() == transits_crosscheck.render(rows, extra)


# --- the transit questions ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Am I in Sade Sati?", ("sade_sati", "saturn")),
        ("Shani ki sade sati kab hai?", ("sade_sati", "saturn")),
        ("शनि की साढ़े साती चल रही है क्या?", ("sade_sati", "saturn")),
        ("Am I in shani dhaiya?", ("sade_sati", "saturn")),
        ("Do I need a remedy for Sade Sati?", ("sade_sati", "saturn")),
        ("Is Saturn bad for me?", ("verdict", "saturn")),
        ("Is Jupiter's transit good for me?", ("verdict", "jupiter")),
        ("Is Rahu malefic for me?", ("verdict", "rahu")),
        ("Is my transit bad?", ("verdict", "saturn")),
        ("Where is Saturn now?", ("position", "saturn")),
        ("Where is Rahu currently?", ("position", "rahu")),
        ("Shani gochar 2027", ("position", "saturn")),
        ("Will Saturn transit affect my career?", ("position", "saturn")),
        ("Is Mars good for marriage?", None),
        ("Is my Saturn Mahadasha good?", None),
        ("Saturn in my 10th house, is it good?", None),
        ("What does Saturn mean?", None),
        ("What is my Moon sign?", None),
        ("Which Dasha applies now?", None),
        ("How is my career in 2027?", None),
        ("Is today good for business?", None),
        ("Which planetary placement supports this?", None),
    ],
)
def test_transit_questions(question: str, expected: tuple[str, str] | None) -> None:
    found = transit_question(question)
    assert (None if found is None else (found.kind.value, found.body.value)) == expected


def _consult(question: str, consultation_id: str | None = None) -> dict[str, Any]:
    client = TestClient(
        create_app(Settings(_env_file=None, llm_enabled=False, plain_words_enabled=True))  # type: ignore[call-arg]
    )
    body: dict[str, Any] = {
        "birth_input": EXAMPLE,
        "as_of": "2026-12-20T06:30:00+00:00",
        "question": question,
    }
    if consultation_id:
        body["consultation_id"] = consultation_id
    response = client.post("/api/v1/consultation", json=body)
    assert response.status_code == 200, response.text
    return response.json()


def test_the_consultation_answers_a_transit_question_with_one_line_of_fact() -> None:
    analyze_api.consultation_store = ConsultationStore()
    sade = _consult("Am I in Sade Sati?")["analysis"]
    (answer,) = sade["answers"]
    assert sade["routing"]["intents"][0]["domain"] == "general"
    assert answer["answer"] == (
        "As of 20 Dec 2026, Saturn is moving through the 5th sign from your Moon (Pisces), from "
        "29 Mar 2025 to 3 Jun 2027. Tradition names Saturn's passage through the 12th, 1st and "
        '2nd signs from the Moon "Sade Sati", and through the 4th or the 8th "Dhaiya"; JyotAI '
        'shows it as a calculated fact, with no verdict, in "Transits now" on your chart page.'
    )
    assert answer["evidence"] == [] and answer.get("plain_words") is None
    verdict = _consult("Is Saturn bad for me?")["analysis"]["answers"][0]["answer"]
    assert verdict.startswith("JyotAI gives no verdict on any planet or transit for you.")
    assert "Pisces: your 12th house from the Lagna and the 5th sign from your Moon" in verdict
    for line in (answer["answer"], verdict):
        assert transit_wording_violation(line) is None
        assert "dosha" not in line.lower()


def test_a_follow_up_transit_question_gets_its_line_too() -> None:
    analyze_api.consultation_store = ConsultationStore()
    first = _consult("How is my career in 2027?")
    consultation_id = first["state"]["consultation_id"]
    second = _consult("Where is Jupiter now?", consultation_id)
    line = second["analysis"]["answers"][0]["answer"]
    assert line.startswith("As of 20 Dec 2026, Jupiter is moving through Leo")


def test_a_transit_line_says_so_when_the_transit_cannot_be_calculated() -> None:
    question = transit_question("Where is Saturn now?")
    assert question is not None
    line = transit_line(_chart(EXAMPLE), _engine(), question, datetime(1800, 1, 1, tzinfo=UTC))
    assert line == UNAVAILABLE_LINE


# --- "Transits now" ---------------------------------------------------------------------------


def _transits(birth: dict[str, Any] = EXAMPLE, on: date = ON, panel: bool = True) -> Any:
    chart = _chart(birth)
    return build_transits(
        chart,
        _engine(),
        instant=instant_for(on, chart.birth_input.timezone, datetime.now(UTC)),
        requested_date=on,
        include_panel=panel,
    )


@pytest.mark.usefixtures("before_v11_reviewed")
def test_transits_now_shows_calculated_facts_saturn_and_jupiter_first() -> None:
    result = _transits()
    assert result.instant_utc == "2026-12-20T06:30:00+00:00"  # noon at New Delhi
    assert result.date_label == "20 Dec 2026"
    assert [item.body for item in result.highlighted] == ["saturn", "jupiter"]
    assert [item.body for item in result.planets] == [
        "sun",
        "moon",
        "mars",
        "mercury",
        "venus",
        "rahu",
        "ketu",
    ]
    saturn, jupiter = result.highlighted
    assert saturn.line == (
        "Saturn is in Pisces: your 12th house from the Lagna and the 5th sign from your Moon. "
        "It entered Pisces from Aquarius on 29 Mar 2025 and leaves it for Aries on 3 Jun 2027."
    )
    assert saturn.moon_line == (
        "Saturn is moving through the 5th sign from your Moon, from 29 Mar 2025 to 3 Jun 2027."
    )
    assert jupiter.line.endswith(RETROGRADE_LINE)
    assert all(item.moon_line is None for item in result.planets)
    # Rahu and Ketu are not called retrograde: backward is their usual motion.
    assert all(
        RETROGRADE_LINE not in item.line for item in result.planets if item.body in ("rahu", "ketu")
    )
    assert [r.body for r in result.readings] == ["saturn", "jupiter"]
    assert result.interpretation_release.endswith("@v2")
    texts = [result.lead, *result.notes, *(i.line for i in (*result.highlighted, *result.planets))]
    assert all(transit_wording_violation(text) is None for text in texts)


@pytest.mark.usefixtures("before_v11_reviewed")
def test_the_walkthrough_counts_each_sign_once_and_says_each_sentence_once() -> None:
    result = _transits()
    assert result.plain_words is not None
    paragraphs = result.plain_words.paragraphs
    assert [p.topic for p in paragraphs][0] == "basis" and paragraphs[-1].topic == "nodes"
    signs = [p.heading for p in paragraphs if p.topic == "sign"]
    assert "Leo: Jupiter and Mars" in signs and len(signs) == len(set(signs)) == 8
    said = [sentence for p in paragraphs for sentence in sentences(p.text)]
    assert len(said) == len(set(said))
    assert all(transit_wording_violation(p.text) is None for p in paragraphs)
    readings = [p for p in paragraphs if p.topic == "reading"]
    assert len(readings) == 2 and {p.label for p in readings} == {OWNER_APPROVED_LABEL}
    assert _transits(panel=False).plain_words is None


def test_the_walkthrough_when_the_lagna_and_the_moon_share_a_sign() -> None:
    result = _transits({"birth_date": "1990-01-03", "birth_time": "12:00:00", **DELHI})
    assert result.natal_lagna_sign == result.natal_moon_sign
    assert result.plain_words is not None
    basis = result.plain_words.paragraphs[0].text
    assert "the same number" in basis
    assert all("counting from" not in p.text.split(";")[-1] for p in result.plain_words.paragraphs)


@pytest.mark.usefixtures("before_v11_reviewed")
def test_an_approved_reading_is_shown_word_for_word_with_its_label() -> None:
    corpus = before_whole_approval(active_transit_interpretation())
    target = next(r for r in corpus.readings if r.body == "saturn" and r.house_from_moon == 5)
    approved = corpus.model_copy(
        update={
            "readings": tuple(
                r.model_copy(
                    update={
                        "status": "REVIEWER_APPROVED",
                        "reviewer_approval": ReviewerApproval(
                            reviewer="Pandit Shastri", approved_on=ON, channel="test"
                        ),
                    }
                )
                if r.reading_id == target.reading_id
                else r
                for r in corpus.readings
            )
        }
    )
    chart = _chart(EXAMPLE)
    result = build_transits(
        chart,
        _engine(),
        instant=instant_for(ON, chart.birth_input.timezone, datetime.now(UTC)),
        interpretation=approved,
    )
    # Saturn is in the 5th from this Moon; Jupiter's reading keeps the owner's label.
    saturn, jupiter = result.readings
    assert saturn.text == target.text and saturn.label == REVIEWER_LABEL
    assert jupiter.body == "jupiter" and jupiter.label == OWNER_APPROVED_LABEL


def test_the_fixed_texts_pass_the_transit_guard() -> None:
    for title, text in fixed_texts():
        assert transit_wording_violation(text) is None, title
    for title, text in transit_texts():
        assert transit_wording_violation(text) is None, title
    for line in (SADE_SATI_LINE, VERDICT_LINE, POSITION_LINE, MOON_LINE):
        assert "dosha" not in line.lower()


@pytest.mark.parametrize(
    "text",
    [
        "Saturn is in your 12th: Sade Sati dosha.",
        "Beware of this transit.",
        "Chant a mantra as a remedy.",
        "This transit is bad for you.",
        "Jupiter will bring success.",
        "Wear a blue sapphire gemstone.",
        "A difficult period of suffering.",
    ],
)
def test_the_transit_guard_bars_dosha_warnings_fear_remedies_and_verdicts(text: str) -> None:
    assert transit_wording_violation(text) is not None


def test_the_transit_guard_lets_neutral_facts_through() -> None:
    for text in (
        "Jupiter is in Gemini: your 3rd house from the Lagna.",
        'Tradition names it "Sade Sati".',
        "The Sun is in Sagittarius.",
    ):
        assert transit_wording_violation(text) is None


def test_date_labels_and_the_dated_instant() -> None:
    assert date_label(date(2025, 3, 29)) == "29 Mar 2025"
    assert instant_for(ON, "Asia/Kolkata", datetime.now(UTC)) == datetime(
        2026, 12, 20, 6, 30, tzinfo=UTC
    )
    now = datetime(2026, 12, 20, 1, 2, 3, tzinfo=UTC)
    assert instant_for(None, "Asia/Kolkata", now) == now


# --- the endpoint -------------------------------------------------------------------------------


def test_the_transits_endpoint(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)
    off = TestClient(create_app(Settings(_env_file=None, llm_enabled=False)))  # type: ignore[call-arg]
    on = TestClient(
        create_app(Settings(_env_file=None, llm_enabled=False, plain_words_enabled=True))  # type: ignore[call-arg]
    )
    body = {"birth_input": EXAMPLE, "date": "2026-12-20"}
    data_off = off.post("/api/v1/transits", json=body).json()
    data_on = on.post("/api/v1/transits", json=body).json()
    assert "plain_words" not in data_off and data_on["plain_words"]["model_id"] == "none"
    assert {k: v for k, v in data_on.items() if k != "plain_words"} == data_off
    assert data_off["calculation_version"] == "gochara-v1"
    today = off.post("/api/v1/transits", json={"birth_input": EXAMPLE})
    assert today.status_code == 200 and "requested_date" not in today.json()
    for wrong in ("1800-01-01", "2200-01-01"):
        assert off.post("/api/v1/transits", json={**body, "date": wrong}).status_code == 422
    assert off.post("/api/v1/transits", json={**body, "extra": 1}).status_code == 422
    logged = " ".join(record.getMessage() for record in caplog.records)
    assert "transits_answered dated=True panel=False" in logged
    assert "1990-01-21" not in logged and "28.61" not in logged


# --- the readings and the review pack ---------------------------------------------------------


@pytest.mark.usefixtures("before_v11_reviewed")
def test_the_readings_are_owner_approved_cited_and_pass_the_reading_guard() -> None:
    corpus = before_whole_approval(active_transit_interpretation())
    assert corpus.release_id == "jyotish.transit.interpretation@v2"
    assert len(corpus.readings) == len(corpus.shown()) == 24 and corpus.approved() == {}
    assert {(r.body, r.house_from_moon) for r in corpus.readings} == {
        (body, house) for body in ("saturn", "jupiter") for house in range(1, 13)
    }
    for reading in corpus.readings:
        assert reading.status == OWNER_APPROVED and reading.verse_quote
        assert reading.source_ids[0] == "phaladeepika.26.1"
        assert all(source in TRANSIT_SOURCES for source in reading.source_ids)
        assert transit_reading_violation(reading.text) is None, reading.reading_id
        assert transit_wording_violation(reading.text) is None, reading.reading_id


@pytest.mark.usefixtures("before_v11_reviewed")
def test_only_the_readings_of_saturn_and_jupiter_where_they_are_now_are_sent() -> None:
    result = _transits()
    corpus = active_transit_interpretation()
    places = {(item.body, item.house_from_moon) for item in result.highlighted}
    sent = json.dumps(result.model_dump(mode="json"), ensure_ascii=False)
    # By its first sentence: one the two readings share is said once.
    first = {(r.body, r.house_from_moon): sentences(r.text)[0] for r in corpus.readings}
    assert {place for place, text in first.items() if text in sent} == places
    assert {r.label for r in result.readings} == {OWNER_APPROVED_LABEL}
    assert "awaits" not in " ".join(result.notes)


def test_the_pack_is_current_and_no_reading_is_open() -> None:
    pack = PACK.read_text()
    assert pack == render(active_transit_interpretation())
    assert "- [ ] Approve\n" not in pack  # NEXT-V11-REVIEWED: approved as a whole


@pytest.mark.usefixtures("before_v11_reviewed")
def test_only_the_reviewers_ticks_make_one_reviewed() -> None:
    corpus = before_whole_approval(active_transit_interpretation())
    pack = render(corpus)
    assert pack.count("- [ ] Approve\n") == 24
    first = corpus.readings[0].reading_id
    ticked = pack.replace("- [ ] Approve\n", "- [x] Approve\n", 1)
    updated, outcome = apply_review(ticked, corpus, approved_on=ON)
    assert outcome["approved"] == [first] and updated.version == "v3"
    assert set(updated.approved()) == {
        (corpus.readings[0].body, corpus.readings[0].house_from_moon)
    }
    # An edit that fails the guard is refused and named.
    edit = pack.replace("- [ ] Approve with my edit\n", "- [x] Approve with my edit\n", 1).replace(
        "Edit:\n", "Edit: This transit is a dosha; do a remedy.\n", 1
    )
    _, refused = apply_review(edit, corpus, approved_on=ON)
    assert refused["refused"] and refused["approved"] == []


def test_the_review_sheet_part_f_lists_every_transit_text() -> None:
    titles = [title for title, _ in transit_texts()]
    assert len(titles) == len(set(titles)) == 40
    assert [title for title, _ in fixed_texts()] == [
        t.removeprefix("Transits: ") for t in titles[:20]
    ]
    assert TransitQuestionKind.SADE_SATI.value == "sade_sati"


def test_the_webs_texts_on_the_sheet_are_the_webs() -> None:
    import re

    from astrologer.knowledge.plain_words_review import WEB_TRANSIT_TEXTS

    source = "".join(
        (REPO / "apps/web/src/components" / name).read_text()
        for name in ("Transits.tsx", "Workspace.tsx")
    )
    # NEXT-HINDI-01: the web wraps its texts in t("…") (a sentence around a link is three calls).
    source = re.sub(r'\{t\("((?:[^"\\]|\\.)*)"\)\}', r"\1", source)
    web = re.sub(r"<[^>]+>", "", source)  # a link's markup inside a sentence
    for title, text in WEB_TRANSIT_TEXTS:
        for part in text.split(" · "):
            for piece in part.split("{orb}"):
                assert piece in web, (title, piece)
