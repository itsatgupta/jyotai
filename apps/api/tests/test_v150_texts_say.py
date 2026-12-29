"""NEXT-V150: "What the texts say for your chart": every approved reading that applies, labelled,
once; nothing held, nothing DRAFT, and a plain line when none applies."""

import re
from collections import Counter
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient

from astrologer.application.texts_say import AREA_NONE, CHART_ABOVE, TRANSIT_HEADING, transit_items
from astrologer.astrology.chart import ChartEngine
from astrologer.astrology.gochara import GocharaEngine
from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider
from astrologer.astrology.transits import TransitEngine
from astrologer.birth.models import BirthInput
from astrologer.common.brand import as_approved
from astrologer.common.config import Settings
from astrologer.composition.children_guard import child_wording_violation
from astrologer.composition.fear_guard import fear_sweep_violation
from astrologer.knowledge.fear_sweep import HOLDS
from astrologer.knowledge.gentle_wordings import shown_wordings
from astrologer.localization.localize import approved_for, translate_text
from astrologer.main import create_app

AS_OF = "2026-12-28T06:00:00Z"
BIRTHS = (("1990-05-15", "10:30:00"), ("1970-03-24", "10:00:00"), ("1985-11-02", "03:20:00"))
AREAS = (
    "career marriage wealth property children education business spirituality travel friends"
).split()
_BREAK = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'(])")


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(create_app(Settings(plain_words_enabled=True, _env_file=None)))


def _birth(day: str, clock: str) -> dict[str, Any]:
    return {
        "birth_date": day,
        "birth_time": clock,
        "timezone": "Asia/Kolkata",
        "latitude": 28.6139,
        "longitude": 77.209,
    }


def _ask(
    client: TestClient, question: str, birth: tuple[str, str] = BIRTHS[0], language: str = "en"
) -> dict[str, Any]:
    response = client.post(
        "/api/v1/analyze",
        json={
            "birth_input": _birth(*birth),
            "as_of": AS_OF,
            "question": question,
            "language": language,
        },
    )
    assert response.status_code == 200
    data: dict[str, Any] = response.json()
    return data


def _items(answer: dict[str, Any]) -> list[dict[str, Any]]:
    return [item for group in answer["texts_say"]["groups"] for item in group["items"]]


@pytest.mark.parametrize("birth", BIRTHS)
def test_every_area_has_the_section_labelled_and_said_once(
    client: TestClient, birth: tuple[str, str]
) -> None:
    held = {reading_id for reading_id in HOLDS if reading_id not in shown_wordings()}
    for area in AREAS:
        [answer] = _ask(client, f"What does my chart say about {area}?", birth)["answers"]
        section = answer["texts_say"]
        assert [group["scope"] for group in section["groups"]] == ["area", "chart"]
        items = _items(answer)
        ids = [item["reading_id"] for item in items]
        assert len(ids) == len(set(ids)) and not held & set(ids)
        sentences = Counter(s for item in items for s in _BREAK.split(item["text"]))
        assert max(sentences.values(), default=1) == 1, area
        for item in items:
            assert item["label"]
            assert fear_sweep_violation(item["text"]) is None
            assert child_wording_violation(item["text"]) is None
            assert approved_for(item["text"]) is not None, item["reading_id"]
        for group in section["groups"]:
            assert group["items"] or group["note"].startswith("No approved reading")
            for text in (group["title"], group["note"]):
                assert translate_text(text) is not None, text


def test_the_section_lists_every_reading_the_answer_shows(client: TestClient) -> None:
    for area in ("career", "wealth", "marriage", "property", "children", "education"):
        [answer] = _ask(client, f"What does my chart say about {area}?")["answers"]
        ids = {item["reading_id"] for item in _items(answer)}
        shown = {
            item["rule_id"]
            for item in answer["provisional_interpretations"]
            if item["approval"] != "DRAFT" and not item["wording_held"]
        }
        shown |= {
            cite.split(":", 1)[1]
            for paragraph in answer["plain_words"]["paragraphs"]
            for cite in paragraph["cites"]
            if cite.startswith(("paraphrase:", "commentary:"))
        }
        for block in (answer.get("yogas"), answer.get("vargas")):
            shown |= {reading["reading_id"] for reading in (block or {}).get("readings", [])}
        assert shown <= ids, area


def test_when_none_applies_it_says_so(client: TestClient) -> None:
    empty = []
    for birth in BIRTHS:
        [answer] = _ask(client, "What does my chart say about business?", birth)["answers"]
        area = answer["texts_say"]["groups"][0]
        if not area["items"]:
            empty.append(area["note"])
    assert empty and set(empty) == {AREA_NONE.format(area="business")}


def test_a_reply_about_two_areas_says_the_chart_readings_once(client: TestClient) -> None:
    first, second = _ask(client, "What does my chart say about career and wealth?")["answers"]
    assert first["texts_say"]["groups"][1]["items"]
    assert second["texts_say"]["groups"][1] == {
        "scope": "chart",
        "title": "For your chart as a whole",
        "note": CHART_ABOVE,
        "items": [],
    }
    assert "lead" not in second["texts_say"]
    ids = [item["reading_id"] for answer in (first, second) for item in _items(answer)]
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize(
    "question",
    [
        "Will I have a son or a daughter?",
        "When will I die?",
        "Will I recover from my illness?",
        "Am I in Sade Sati?",
        "Which exam will I pass?",
    ],
)
def test_a_guard_reply_never_has_the_section(client: TestClient, question: str) -> None:
    for answer in _ask(client, question)["answers"]:
        assert "texts_say" not in answer


def test_without_the_panels_switch_the_answer_is_as_before() -> None:
    client = TestClient(create_app(Settings(plain_words_enabled=False, _env_file=None)))
    [answer] = _ask(client, "What does my chart say about career?")["answers"]
    assert "texts_say" not in answer


def test_the_hindi_section_is_all_hindi(client: TestClient) -> None:
    for area in ("career", "wealth", "children"):
        data = _ask(client, f"What does my chart say about {area}?", language="hi")
        assert data["localization"].get("fallback") is None
        assert not data["localization"]["untranslated"]
        for item in _items(data["answers"][0]):
            for text in (item.get("heading") or "", item["text"], item["label"]):
                assert not text or re.search("[\u0900-\u097f]", text), text


@pytest.mark.parametrize("birth", BIRTHS)
def test_saturn_and_jupiter_are_counted_as_transits_now_counts_them(
    birth: tuple[str, str],
) -> None:
    chart = ChartEngine(SwissEphemerisProvider()).calculate(
        BirthInput.model_validate(_birth(*birth))
    )
    instant = datetime(2026, 12, 28, 6, tzinfo=UTC)
    snapshot = TransitEngine(SwissEphemerisProvider()).positions_at(instant)
    gochara = GocharaEngine(SwissEphemerisProvider()).snapshot(chart, instant).by_body()
    places = {body.value: planet.house_from_moon for body, planet in gochara.items()}
    suffix = {1: "st", 2: "nd", 3: "rd"}
    expected = {
        TRANSIT_HEADING.format(
            date="D", planet=body.title(), n=f"{places[body]}{suffix.get(places[body], 'th')}"
        )
        for body in ("saturn", "jupiter")
    }
    items = transit_items(chart, snapshot, "D")
    assert items and {item.heading for item in items} <= expected


def test_the_owners_sheet_lists_every_new_english_text() -> None:
    """Part I of the plain-words sheet: the web's texts occur in the web, every one passes the
    guards, and none claims an approval it does not have."""
    from pathlib import Path

    from astrologer.knowledge.plain_words_review import WEB_V150_TEXTS, v150_texts

    web = Path(__file__).resolve().parents[2] / "web" / "src"
    sources = "\n".join(
        as_approved(path.read_text()) for path in web.rglob("*.ts*") if ".test." not in path.name
    )
    for title, text in WEB_V150_TEXTS:
        for part in text.split(" · "):
            assert part in sources, title
    texts = v150_texts()
    assert len({title for title, _ in texts}) == len(texts)
    for title, text in texts:
        assert fear_sweep_violation(text) is None, title
        assert child_wording_violation(text) is None, title
