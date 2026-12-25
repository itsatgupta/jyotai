"""NEXT-V126: the evidence says what is true now (owner-approved correction, Atul, 2026-12-25): the
owner's adoption with its date, "Translation" on an approved reading, and nothing said to be not
calculated or provisional that is; English and Hindi."""

import json
import re
from typing import Any

import pytest
from consultation_quality_benchmark import (
    _AUTHOR,
    _AUTHOR_HINDI,
    _STALE_EVIDENCE,
    _STALE_STATUS,
    _strings_shown,
    _walk_dicts,
)
from fastapi.testclient import TestClient
from test_general_approval import READINGS

from astrologer.common.config import Settings
from astrologer.composition.hindi_guard import hindi_guard_violations
from astrologer.knowledge.commentary import (
    CommentaryLibrary,
    CommentaryRecord,
    _as_now,
    active_commentary_corpus,
    commentary_violation,
    situation_catalogue,
)
from astrologer.knowledge.fear_sweep import is_held
from astrologer.knowledge.general_approval import (
    NO_GENERAL_APPROVAL,
    active_general_approvals,
    content_sha256,
    item_identity,
    review_pack_items,
)
from astrologer.knowledge.hindi_expert_texts import approved_for
from astrologer.knowledge.provisional import PROVISIONAL_AUTHOR_AI_DRAFTED
from astrologer.knowledge.provisional_pack_v7 import NOT_DRAFTED, REVIEWER_QUESTIONS
from astrologer.knowledge.review_status import (
    SHOWN_AGAIN,
    as_reviewed,
    author_line,
    translation_heading,
)
from astrologer.localization.localize import translate_text
from astrologer.main import create_app

REGISTER = active_general_approvals()
ITEMS = review_pack_items()
RECORDS = {record.commentary_id: record for record in active_commentary_corpus().records}
SITUATIONS = {situation.situation_id: situation for situation in situation_catalogue()}
CHANGED = {name: _as_now(r) for name, r in RECORDS.items() if _as_now(r) is not r}
DEBILITATED = {
    "career.synthesis.lord10_debilitation_sign",
    "marriage.synthesis.lord7_debilitation_sign",
    "marriage.synthesis.venus_debilitation_sign",
}


@pytest.mark.parametrize("item", ITEMS, ids=lambda item: item_identity(item)[1])
def test_the_author_line_and_heading_follow_the_owners_approval(item: Any) -> None:
    before = content_sha256(item)
    line, heading = author_line(REGISTER, item), translation_heading(REGISTER, item)
    if REGISTER.status(item) == "DRAFT":
        assert line == PROVISIONAL_AUTHOR_AI_DRAFTED and heading == "Draft translation"
    else:
        day = 12 if item_identity(item)[1] in SHOWN_AGAIN else 11
        assert line == f"drafted_by: AI agent; adopted_by: project owner ({day} Dec 2026)"
        assert heading == "Translation"
    assert as_reviewed(REGISTER, item).author == line
    # The record is as Pandit Shastri approved it.
    assert content_sha256(item) == before
    assert item.justification.author == PROVISIONAL_AUTHOR_AI_DRAFTED
    found = translate_text(line)
    assert found is not None and _AUTHOR_HINDI.fullmatch(found[0]) and _AUTHOR.fullmatch(line)
    assert hindi_guard_violations(found[0]) == []


def test_the_four_readings_shown_again_carry_the_later_date() -> None:
    codes = {"P1", "P3", "P4", "P6"}
    assert {item_identity(READINGS[code])[1] for code in codes} == SHOWN_AGAIN
    assert author_line(NO_GENERAL_APPROVAL, READINGS["P1"]) == PROVISIONAL_AUTHOR_AI_DRAFTED
    assert translation_heading(NO_GENERAL_APPROVAL, READINGS["P1"]) == "Draft translation"


def test_no_commentary_shown_says_the_app_does_not_calculate_a_neecha_bhanga() -> None:
    assert {n for n, r in CHANGED.items() if r.text != RECORDS[n].text} == DEBILITATED
    for name in DEBILITATED:
        old, new = RECORDS[name].text, CHANGED[name].text
        assert "which this app does not calculate, so" in old
        # One clause, word for word otherwise.
        assert new == old.replace(
            "which this app does not calculate", "which this commentary does not take into account"
        )
        assert commentary_violation(new, SITUATIONS[name]) is None
        hindi, was = approved_for(new), approved_for(old)
        assert hindi is not None and was is not None
        assert hindi.hindi == was.hindi.replace(
            "जिनकी गणना यह ऐप नहीं करता", "जिन पर यह टिप्पणी विचार नहीं करती"
        )
        assert hindi.hindi != was.hindi and hindi_guard_violations(hindi.hindi) == []


def test_a_reviewed_reading_a_commentary_cites_is_not_called_provisional() -> None:
    sourced = {n: r for n, r in CHANGED.items() if r.sources != RECORDS[n].sources}
    assert len(sourced) == 7
    for record in sourced.values():
        for source in record.sources:
            assert "(provisional " not in source
            found = translate_text(source)
            assert found is not None and _STALE_EVIDENCE.search(found[0]) is None
    for record in RECORDS.values():
        if not is_held(record.commentary_id):
            assert (
                _STALE_EVIDENCE.search(" ".join((_as_now(record).text, *_as_now(record).sources)))
                is None
            )


def test_the_library_gives_the_text_as_it_is_now_and_keeps_the_record() -> None:
    kept: CommentaryRecord = RECORDS["career.synthesis.lord10_debilitation_sign"]
    assert "does not calculate" in kept.text and CommentaryLibrary().active
    assert _as_now(_as_now(kept)) == _as_now(kept)


@pytest.mark.parametrize("language", ["en", "hi"])
@pytest.mark.parametrize(
    ("born", "time", "question", "expected"),
    [
        ("1995-03-15", "15:00", "What does my chart say about my career?", "neecha"),
        ("1995-04-15", "09:00", "What does my chart say about marriage?", "neecha"),
        ("1995-01-15", "09:00", "What does my chart say about marriage?", "source"),
    ],
)
def test_a_reply_says_nothing_untrue(
    language: str, born: str, time: str, question: str, expected: str
) -> None:
    client = TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))
    birth = {
        "birth_date": born,
        "birth_time": time,
        "timezone": "UTC",
        "latitude": 0,
        "longitude": 0,
    }
    response = client.post(
        "/api/v1/consultation",
        json={
            "birth_input": birth,
            "as_of": "2026-12-01T00:00:00Z",
            "question": question,
            "language": language,
        },
    )
    assert response.status_code == 200, response.text
    reply = response.json()["analysis"]
    said = json.dumps(reply, ensure_ascii=False)
    new = {
        "neecha": (
            "which this commentary does not take into account",
            "जिन पर यह टिप्पणी विचार नहीं करती",
        ),
        "source": ("(reviewed reading ", "(समीक्षित पाठ "),
    }[expected]
    assert new[language == "hi"] in said
    for text in _strings_shown(reply):
        assert _STALE_EVIDENCE.search(text) is None and _STALE_STATUS.search(text) is None, text
    known = _AUTHOR if language == "en" else _AUTHOR_HINDI
    authors = [d["justification"]["author"] for d in _walk_dicts(reply) if "justification" in d]
    assert all(known.fullmatch(author) for author in authors)
    assert not any(re.search("pending|लंबित", author) for author in authors)


def test_the_review_pack_says_the_d7_and_d24_are_calculated() -> None:
    notes = " ".join((*NOT_DRAFTED["children"], *NOT_DRAFTED["education"]))
    questions = " ".join(part for question in REVIEWER_QUESTIONS for part in question)
    for text in (notes, questions):
        assert "D7" in text and "D24" in text
        assert re.search(r"not calculated|calculates D1, D2|provisional toggle", text) is None
    assert notes.count("calculated since 2026-12-20 (vargas-v2)") == 2
