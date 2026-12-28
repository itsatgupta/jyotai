"""NEXT-V160: the house-lord readings (12 lords × 12 houses): the record, its guards in both
languages, the chart page's endpoint, the domain answers and the PDF.  Synthetic births only."""

import hashlib
import json
import re
from collections import Counter
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from astrologer.api import horoscope as horoscope_api
from astrologer.application.horoscope import english_violation, hindi_violations
from astrologer.application.house_lords import NO_READING, d1_facts, lord_heading, placement
from astrologer.astrology.chart import ChartEngine
from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider
from astrologer.birth.models import BirthInput
from astrologer.common.config import Settings
from astrologer.composition.horoscope_models import HoroscopeDocument
from astrologer.composition.no_repeat import sentences
from astrologer.knowledge.fear_sweep import HOLDS
from astrologer.knowledge.gentle_wordings import shown_wordings
from astrologer.knowledge.hindi_expert_texts import approved_for
from astrologer.knowledge.house_lords import (
    HouseLordReading,
    active_house_lords,
    new_readings,
    problem_with,
    reused_rule_ids,
)
from astrologer.knowledge.house_lords_sheet import SHEET, render
from astrologer.knowledge.owner_approval import OWNER_FINAL, OWNER_FINAL_LABEL
from astrologer.main import create_app

FIXTURE = Path(__file__).parent / "fixtures" / "consultation_quality_vargas_v1.json"
RECORDS = active_house_lords().records
NEW = [record for record in RECORDS if record.status == OWNER_FINAL]
HINDI_SENTENCE = re.compile(r"(?<=[।.!?])\s+")


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(create_app(Settings(plain_words_enabled=True, _env_file=None)))  # type: ignore[call-arg]


BIRTHS = [birth["birth_input"] for birth in json.loads(FIXTURE.read_text())["births"]]


# --- the record -----------------------------------------------------------------------------------


def test_every_placement_has_one_record() -> None:
    assert len(RECORDS) == 144
    assert Counter(record.status for record in RECORDS) == {
        "OWNER_APPROVED_FINAL": 53,
        "HELD": 51,
        "REUSED": 40,  # NEXT-V170: + the 10th lord in the 7th, Pandit Shastri's own reading
    }


def test_the_reused_readings_are_exactly_those_the_app_already_shows() -> None:
    named = {(r.lord, r.house): set(r.reuses) for r in RECORDS if r.reuses}
    assert named == {place: set(ids) for place, ids in reused_rule_ids().items()}
    # None of them is held: the rules held for a placement stay held.
    held = frozenset(HOLDS) - frozenset(shown_wordings())
    assert not held & {rule_id for ids in named.values() for rule_id in ids}


@pytest.mark.parametrize("record", NEW, ids=lambda r: f"{r.lord}-in-{r.house}")
def test_a_new_reading_passes_every_guard_in_both_languages(record: HouseLordReading) -> None:
    assert problem_with(record) is None
    assert record.english is not None and record.hindi is not None
    assert english_violation(record.english) is None and hindi_violations(record.hindi) == []
    # One short sentence that names its own placement.
    assert len(sentences(record.english)) == 1 and len(record.english.split()) <= 45
    assert re.findall(r"\d+", record.english) == [str(record.lord), str(record.house)]
    assert re.findall(r"\d+", record.hindi) == [str(record.lord), str(record.house)]
    assert record.owner_approval is not None and record.verse is not None
    assert record.sanskrit and record.translation
    approved = approved_for(record.english)
    assert approved is not None and approved.hindi == record.hindi


def test_a_wording_that_fails_a_guard_would_not_be_shown() -> None:
    record = NEW[0]
    bad = record.model_copy(update={"english": "The text describes the death of a son."})
    assert problem_with(bad) is not None
    bad = record.model_copy(update={"hindi": "ग्रंथ रोग का वर्णन करता है।"})
    assert problem_with(bad) is not None


def test_a_held_placement_says_why_and_shows_no_wording() -> None:
    for record in RECORDS:
        if record.status == "HELD":
            assert len(record.why_held) > 40
            assert record.english is None and record.hindi is None
            assert (record.lord, record.house) not in new_readings()
    # The edition prints no verse for the ninth lord in the ninth house.
    assert [(r.lord, r.house) for r in RECORDS if r.verse is None] == [(9, 9)]


def test_each_verse_covers_the_placements_of_one_lord_and_the_pages_follow_the_verses() -> None:
    verses: dict[int, set[int]] = {}
    pages: dict[int, str] = {}
    for record in RECORDS:
        if record.verse is not None and record.pdf_page is not None:
            verses.setdefault(record.verse, set()).add(record.lord)
            assert pages.setdefault(record.verse, record.pdf_page) == record.pdf_page
    assert all(len(lords) == 1 for lords in verses.values())
    first = [int(pages[verse].split("-")[0]) for verse in sorted(pages)]
    assert first == sorted(first) and first[0] == 182 and first[-1] == 196
    # Every verse of the chapter on a placement is used (26 also covers the fourth lord in the 1st).
    assert set(range(1, 92)) - set(verses) == {26}


def test_the_sheet_is_the_record() -> None:
    assert SHEET.read_text("utf-8") == render(active_house_lords())


# --- the chart page -------------------------------------------------------------------------------


@pytest.mark.parametrize("birth", BIRTHS, ids=range(len(BIRTHS)))
def test_the_endpoint_lists_the_twelve_lords_with_their_readings(
    client: TestClient, birth: dict[str, Any]
) -> None:
    english = client.post("/api/v1/house-lords", json={"birth_input": birth}).json()
    hindi = client.post("/api/v1/house-lords", json={"birth_input": birth, "language": "hi"}).json()
    chart = ChartEngine(SwissEphemerisProvider()).calculate(BirthInput.model_validate(birth))
    facts = d1_facts(chart)
    assert [lord["house"] for lord in english["lords"]] == list(range(1, 13))
    texts = []
    for lord in english["lords"]:
        placed = placement(facts, lord["house"])
        assert placed == (lord["planet"], lord["placement_house"])
        assert lord["heading"] == lord_heading(lord["house"], *placed)
        record = active_house_lords().at(lord["house"], lord["placement_house"])
        ids = {reading["reading_id"] for reading in lord["readings"]}
        assert ids == (
            set(record.reuses) or ({record.reading_id} if record.status == OWNER_FINAL else set())
        )
        assert (lord.get("note") == NO_READING) == (record.status == "HELD")
        if record.status == OWNER_FINAL:
            assert [r["label"] for r in lord["readings"]] == [OWNER_FINAL_LABEL]
        texts += [reading["text"] for reading in lord["readings"]]
    said = Counter(sentence for text in texts for sentence in sentences(text))
    assert not [sentence for sentence, times in said.items() if times > 1]
    assert all(english_violation(text) is None for text in _strings(english))
    # Hindi: every text translated, none held back or repeated, no guard word.
    assert hindi["localization"]["untranslated"] == []
    assert hindi["localization"]["english_pending_review"] == []
    assert "fallback" not in hindi["localization"]
    hindi_texts = [reading["text"] for lord in hindi["lords"] for reading in lord["readings"]]
    assert len(hindi_texts) == len(texts)
    assert all(hindi_violations(text) == [] for text in _strings(hindi))
    counts = Counter(s for text in hindi_texts for s in HINDI_SENTENCE.split(text))
    assert not [sentence for sentence, times in counts.items() if times > 1]


def _strings(response: dict[str, Any]) -> Iterator[str]:
    yield from (response["lead"], response["note"])
    for lord in response["lords"]:
        yield lord["heading"]
        for reading in lord["readings"]:
            yield from (reading["text"], reading["label"])


def test_a_reused_reading_reads_as_it_does_in_the_answers(client: TestClient) -> None:
    """The same words, label and date as in "What the texts say for your chart"."""
    compared = 0
    for birth in BIRTHS:
        reply = client.post("/api/v1/house-lords", json={"birth_input": birth}).json()
        here = {r["reading_id"]: r for lord in reply["lords"] for r in lord["readings"]}
        for area in ("career", "wealth", "marriage", "education", "property"):
            for item in _area_items(client, birth, area):
                shown = here.get(item["reading_id"])
                if shown is None:
                    continue
                compared += 1
                assert shown["label"] == item["label"]
                assert shown.get("reviewed_on") == item.get("reviewed_on")
                # A sentence an earlier reading said is left out; no other word changes.
                assert set(sentences(shown["text"])) & set(sentences(item["text"]))
    assert compared > 10


# --- the domain answers ---------------------------------------------------------------------------


def _area_items(client: TestClient, birth: dict[str, Any], area: str) -> list[dict[str, Any]]:
    reply = client.post(
        "/api/v1/analyze",
        json={
            "birth_input": birth,
            "as_of": "2026-06-15T00:00:00Z",
            "question": f"What does my chart say about {area}?",
        },
    )
    assert reply.status_code == 200, reply.text
    (answer,) = reply.json()["answers"]
    groups: list[dict[str, Any]] = answer["texts_say"]["groups"]
    return list(next(group for group in groups if group["scope"] == "area")["items"])


AREA_LORDS = {
    "career": (10,),
    "wealth": (2, 11),
    "marriage": (7,),
    "education": (5,),
    "property": (4,),
}


@pytest.mark.parametrize("area", AREA_LORDS)
def test_an_answer_lists_the_readings_of_its_house_lords(client: TestClient, area: str) -> None:
    for birth in BIRTHS:
        chart = ChartEngine(SwissEphemerisProvider()).calculate(BirthInput.model_validate(birth))
        items = _area_items(client, birth, area)
        ids = {item["reading_id"] for item in items}
        for lord in AREA_LORDS[area]:
            placed = placement(d1_facts(chart), lord)
            assert placed is not None
            record = active_house_lords().at(lord, placed[1])
            if record.status == "HELD":
                assert record.reading_id not in ids
                continue
            expected = set(record.reuses) or {record.reading_id}
            assert expected & ids, (area, lord, placed)
            for item in items:
                if item["reading_id"] == record.reading_id:
                    assert item["kind"] == "house_lord" and item["label"] == OWNER_FINAL_LABEL
                    assert item["heading"] == lord_heading(lord, *placed)


def test_a_children_answer_gains_no_reading_that_is_not_about_children(client: TestClient) -> None:
    new = {record.reading_id for record in NEW}
    for birth in BIRTHS:
        ids = {item["reading_id"] for item in _area_items(client, birth, "children")}
        assert not ids & new


# --- the PDF --------------------------------------------------------------------------------------


@pytest.mark.parametrize("language", ["en", "hi"])
def test_the_pdf_has_every_house_lord_reading_once(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, language: str
) -> None:
    kept: list[HoroscopeDocument] = []
    original = horoscope_api.render_horoscope

    def keep(document: HoroscopeDocument) -> bytes:
        kept.append(document)
        return original(document)

    monkeypatch.setattr(horoscope_api, "render_horoscope", keep)
    heading = "Your house lords" if language == "en" else "आपके भावों के स्वामी"
    for birth in BIRTHS[:3]:
        lords = client.post(
            "/api/v1/house-lords", json={"birth_input": birth, "language": language}
        ).json()["lords"]
        reply = client.post(
            "/api/v1/horoscope/pdf",
            json={"birth_input": birth, "as_of": "2026-06-15T00:00:00Z", "language": language},
        )
        assert reply.status_code == 200 and reply.content.startswith(b"%PDF-")
        document = kept[-1]
        assert document.language == language
        section = next(item for item in document.sections if item.heading == heading)
        table = next(block for block in section.blocks if block.kind == "table")
        assert [(row[0], row[2]) for row in table.rows] == [
            (str(lord["house"]), str(lord["placement_house"])) for lord in lords
        ]
        assert [row[3] == "–" for row in table.rows] == [not lord["readings"] for lord in lords]
        shown = [block for block in section.blocks if block.kind == "reading"]
        assert [(b.reading_id, b.text, b.label) for b in shown] == [
            (r["reading_id"], r["text"], r["label"]) for lord in lords for r in lord["readings"]
        ]
        assert [b.heading for b in shown if b.heading] == [
            lord["heading"] for lord in lords if lord["readings"]
        ]
        # Nothing of the section is said again further down.
        ids = [reading.reading_id for reading in document.readings()]
        assert len(ids) == len(set(ids))
        breaks = HINDI_SENTENCE if language == "hi" else re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'(])")
        said = Counter(s for r in document.readings() for s in breaks.split(r.text))
        assert not [sentence for sentence, times in said.items() if times > 1]


def test_the_new_texts_are_what_the_owner_signed_off() -> None:
    """The 53 readings, bound by one hash: a changed word needs his approval again."""
    texts = [[r.reading_id, r.english, r.hindi] for r in NEW]
    digest = hashlib.sha256(json.dumps(texts, ensure_ascii=False).encode()).hexdigest()
    assert digest == SIGNED_OFF, digest


# The 53 readings as the owner signed them off, 2026-12-28.
SIGNED_OFF = "e1d86754ef3c42f6da2a7f98f82e7c1c8a85d77e8cf4d8e89eb629ba56174ec3"
