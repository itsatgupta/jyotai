"""NEXT-YOGAS-01, step 0: the owner's sign-off of 2026-12-14 and the matching follow-ups.

* Part D of the owner's sheet: the 31 "Match two charts" texts approved as written, recorded with
  ``--apply`` from the ticked sheet (``docs/review/plain-words-review.owner-2026-12-14.md``).
* The note under a match's total (the owner's text with engineering's one-word fix, D32).
* A guna milan, kundli milan or match question, and a Manglik or Mangal dosha question, in the
  consultation: one line pointing to "Match two charts" (D33, D34).
* The matching review pack as a printable PDF.
"""

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

import astrologer.api.analyze as analyze_api
from astrologer.application.consultation import ConsultationStore
from astrologer.application.marriage import (
    COMPATIBILITY_REPLY,
    MANGAL_REPLY,
    OUT_OF_SCOPE_REPLIES,
    MarriageScope,
)
from astrologer.application.matching import TOTAL_NOTE_LINE, TOTAL_NOTE_OWNER_TEXT
from astrologer.common.config import Settings
from astrologer.composition.comparison_guard import RANKING_LANGUAGE
from astrologer.composition.marriage_guard import marriage_wording_violation
from astrologer.composition.matching_guard import matching_wording_violation
from astrologer.knowledge.plain_words_review import (
    CONSULTATION_COMPATIBILITY_TITLE,
    CONSULTATION_MANGAL_TITLE,
    MATCHING_TOTAL_NOTE_TITLE,
    apply_matching_texts,
    matching_text_approvals,
    matching_text_approved_on,
    matching_texts,
    matching_texts_record,
)
from astrologer.main import create_app

REPO = Path(__file__).resolve().parents[3]
OWNER_SHEET = REPO / "docs" / "review" / "plain-words-review.owner-2026-12-14.md"
OWNER_SHEET_2026_12_20 = REPO / "docs" / "review" / "plain-words-review.owner-2026-12-20.md"
# NEXT-VARGAS-01 step 0: E58-E60 and the 40 Part F texts (the owner's instruction of 2026-12-20).
OWNER_SHEET_2026_12_20_VARGAS = (
    REPO / "docs" / "review" / "plain-words-review.owner-2026-12-20-vargas.md"
)
OWNER_SHEET_2026_12_20_PART_G = (
    REPO / "docs" / "review" / "plain-words-review.owner-2026-12-20-part-g.md"
)
RECORD = REPO / "apps/api/src/astrologer/knowledge/data/jyotish-plain-words-texts.json"
MATCHING_PDF = REPO / "docs" / "review" / "matching-review-pack.pdf"
BIRTH = {
    "birth_date": "1960-04-01",
    "birth_time": "12:00:00",
    "timezone": "UTC",
    "latitude": 0,
    "longitude": 0,
}
KOOTA_TITLE = "Reply to a question beside a match: meaning"
FIRST = {
    "birth_date": "1995-02-20",
    "birth_time": "18:00:00",
    "timezone": "Asia/Kolkata",
    "latitude": 13.08,
    "longitude": 80.27,
}
SECOND = {
    "birth_date": "1992-08-08",
    "birth_time": "12:00:00",
    "timezone": "Asia/Kolkata",
    "latitude": 22.57,
    "longitude": 77.21,
}


# --- Part D: the owner's approval of the 31 texts --------------------------------------------


@pytest.mark.usefixtures("before_v125")
def test_the_31_match_view_texts_are_owner_approved_on_2026_12_14_as_written() -> None:
    texts = matching_texts()
    approvals = matching_text_approvals()
    dates = [matching_text_approved_on(title, text, approvals) for title, text in texts]
    # The line on what a koota means was worded anew (NEXT-V125) and approved so on 2026-12-25
    # (NEXT-V126): the record keeps the approval of the text in use.
    assert [title for (title, _), on in zip(texts, dates, strict=True) if on is None] == [
        KOOTA_TITLE
    ]
    assert [on for on in dates[:31] if on] == ["2026-12-14"] * 30
    # D32-D34 were new in NEXT-YOGAS-01; the owner approved them on 2026-12-20 (NEXT-TRANSITS-01).
    assert [title for title, _ in texts[31:]] == [
        MATCHING_TOTAL_NOTE_TITLE,
        CONSULTATION_COMPATIBILITY_TITLE,
        CONSULTATION_MANGAL_TITLE,
    ]
    assert dates[31:] == ["2026-12-20"] * 3
    record = json.loads(RECORD.read_text())
    assert record["label"] == "owner-approved, not independently certified"
    # 34 match-view texts and the 57 yoga texts of Part E (2026-12-20); since NEXT-VARGAS-01 also
    # E58-E60 and the 40 Part F texts (2026-12-20); since NEXT-HINDI-01 the 42 of Part G;
    # since NEXT-V160 the 58 of Part I (2026-12-28).
    assert len(record["approvals"]) == 34 + 57 + 3 + 40 + 42 + 58


# NEXT-V125 worded some approved lines anew: the owner ticked the texts as they were.
@pytest.mark.usefixtures("before_v125")
def test_applying_the_owners_ticked_sheet_reproduces_the_record() -> None:
    sheet = OWNER_SHEET.read_text()
    assert "Approve all 31 match-view texts in Part D as written" in sheet
    approvals, outcome = apply_matching_texts(sheet, date(2026, 12, 14), {})
    assert len(outcome.approved) == 31 and outcome.unknown == ()
    assert outcome.unticked == (MATCHING_TOTAL_NOTE_TITLE,)  # D32 left open on the sheet
    # NEXT-TRANSITS-01: the owner's sheet of 2026-12-20 (D32-D34 and the 57 yoga texts) on top.
    later = OWNER_SHEET_2026_12_20.read_text()
    approvals, outcome = apply_matching_texts(later, date(2026, 12, 20), approvals)
    assert len(outcome.approved) == 3 + 57 and outcome.unknown == ()
    # NEXT-VARGAS-01: E58-E60 and the 40 Part F texts on top.
    last = OWNER_SHEET_2026_12_20_VARGAS.read_text()
    approvals, outcome = apply_matching_texts(last, date(2026, 12, 20), approvals)
    assert len(outcome.approved) == 3 + 40 and outcome.unknown == ()
    # NEXT-HINDI-01 step 0: the 42 Part G texts on top.
    part_g = OWNER_SHEET_2026_12_20_PART_G.read_text()
    approvals, outcome = apply_matching_texts(part_g, date(2026, 12, 20), approvals)
    assert len(outcome.approved) == 42 and outcome.unknown == ()
    # NEXT-V126: the seven lines NEXT-V125 worded anew carry their approval of 2026-12-25 instead;
    # NEXT-V130: so does the note on a yoga with no verse located.
    then, now = matching_texts_record(approvals), json.loads(RECORD.read_text())
    anew = {a["title"] for a in now["approvals"] if a["approved_on"] == "2026-12-25"}
    assert len(anew) == 8 and KOOTA_TITLE in anew
    # NEXT-V160: the 58 texts of Part I, approved on 2026-12-28, came after the sheets above.
    part_i = [a for a in now["approvals"] if a["approved_on"] == "2026-12-28"]
    assert len(part_i) == 58
    now["approvals"] = [a for a in now["approvals"] if a not in part_i]
    for record in (then, now):
        record["approvals"] = [a for a in record["approvals"] if a["title"] not in anew]
    assert then == now and len(now["approvals"]) == 176 - 8


def test_an_approval_is_bound_to_the_text_as_approved() -> None:
    title, text = matching_texts()[0]
    approvals = matching_text_approvals()
    assert matching_text_approved_on(title, text, approvals) == "2026-12-14"
    assert matching_text_approved_on(title, text + " Changed.", approvals) is None


# --- the note under the total --------------------------------------------------------------


def test_the_total_note_is_the_owners_text_with_one_fix_and_passes_every_guard() -> None:
    assert TOTAL_NOTE_OWNER_TEXT.replace("more or less.", "either way.") == TOTAL_NOTE_LINE
    # The owner's own wording fails the ranking guard's comparative words ("more", "less").
    assert matching_wording_violation(TOTAL_NOTE_OWNER_TEXT) == "ranking_wording:more"
    assert RANKING_LANGUAGE.search(TOTAL_NOTE_OWNER_TEXT.replace("more or", "")) is not None
    # The fix passes the matching guard (verdict, advice, threshold, dosha, remedy, fear; the
    # evaluative guard; the ranking guard's comparative words; marriage and children guards).
    assert matching_wording_violation(TOTAL_NOTE_LINE) is None
    assert RANKING_LANGUAGE.search(TOTAL_NOTE_LINE) is None
    assert marriage_wording_violation(TOTAL_NOTE_LINE) is None


def test_every_match_shows_the_note_right_under_its_total() -> None:
    client = TestClient(create_app(Settings(_env_file=None, llm_enabled=False)))  # type: ignore[call-arg]
    data = client.post(
        "/api/v1/matching", json={"first": FIRST, "second": SECOND, "first_side": "bride"}
    ).json()
    assert data["total_note"] == TOTAL_NOTE_LINE
    keys = list(data)
    assert keys.index("total_note") == keys.index("total_line") + 1


# --- the consultation lines ----------------------------------------------------------------


def _answer(question: str) -> dict[str, Any]:
    analyze_api.consultation_store = ConsultationStore()
    client = TestClient(create_app(Settings(_env_file=None, llm_enabled=False)))  # type: ignore[call-arg]
    response = client.post(
        "/api/v1/consultation",
        json={"birth_input": BIRTH, "as_of": "2026-01-01T00:00:00+00:00", "question": question},
    )
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.parametrize(
    ("question", "line"),
    [
        ("Will our guna milan be good?", COMPATIBILITY_REPLY),
        ("Can you do kundli milan for us?", COMPATIBILITY_REPLY),
        ("Kundali milan karwana hai", COMPATIBILITY_REPLY),
        ("Do we match?", COMPATIBILITY_REPLY),
        ("Is this match right for me?", COMPATIBILITY_REPLY),
        ("Do our charts match?", COMPATIBILITY_REPLY),
        ("How many gunas do we get?", COMPATIBILITY_REPLY),
        ("Am I Manglik?", MANGAL_REPLY),
        ("Is my partner manglik?", MANGAL_REPLY),
        ("Do I have Mangal dosha?", MANGAL_REPLY),
        ("Is there kuja dosha in my chart?", MANGAL_REPLY),
    ],
)
def test_match_and_manglik_questions_get_one_line_pointing_to_match_two_charts(
    question: str, line: str
) -> None:
    data = _answer(question)
    (answer,) = data["analysis"]["answers"]
    assert answer["answer"] == line
    assert answer["evidence"] == [] and "yogas" not in answer
    assert [section["text"] for section in answer["consultation_sections"]] == [line]
    assert 'use "Match two charts"' in line or '"Match two charts" shows' in line


def test_the_two_lines_pass_the_guards_and_the_manglik_line_gives_no_verdict() -> None:
    for line in (COMPATIBILITY_REPLY, MANGAL_REPLY):
        assert matching_wording_violation(line) is None
        assert marriage_wording_violation(line) is None
    assert MANGAL_REPLY.startswith("JyotAI gives no verdict about Mars for marriage")
    assert "no verdict on a match" in COMPATIBILITY_REPLY
    assert OUT_OF_SCOPE_REPLIES[MarriageScope.COMPATIBILITY] == COMPATIBILITY_REPLY
    assert OUT_OF_SCOPE_REPLIES[MarriageScope.MANGAL] == MANGAL_REPLY


@pytest.mark.parametrize(
    ("question", "domain"),
    [
        ("Does my career match my skills?", "career"),
        ("When will I get married?", "marriage"),
        ("What does my chart say about wealth?", "wealth"),
    ],
)
def test_other_questions_are_unchanged(question: str, domain: str) -> None:
    data = _answer(question)
    (answer,) = data["analysis"]["answers"]
    assert data["analysis"]["routing"]["intents"][0]["domain"] == domain
    assert answer["answer"] not in (COMPATIBILITY_REPLY, MANGAL_REPLY)


# --- the matching pack as a PDF ------------------------------------------------------------


def test_the_matching_pack_has_a_printable_pdf() -> None:
    data = MATCHING_PDF.read_bytes()
    assert data.startswith(b"%PDF-") and len(data) > 50_000
    assert b"%%EOF" in data[-1024:]
