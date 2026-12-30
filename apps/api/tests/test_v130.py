"""NEXT-V130 (2026-12-25): Pandit Shastri's go-ahead, relayed by the owner: the Hindi of the 67
readings is reviewed and the questions of method are answered "approved as currently implemented".
The readings the fear rule holds and the 18 held rules stay held."""

import json
from datetime import date
from pathlib import Path

import pytest
from before_v11 import hindi_v6, hindi_v8
from consultation_quality_benchmark import _OPEN_METHOD, _strings_shown
from fastapi.testclient import TestClient

from astrologer.common.config import Settings
from astrologer.composition.fear_guard import evidence_note_violation
from astrologer.composition.hindi_guard import hindi_guard_violations
from astrologer.knowledge import hindi_expert_texts, method_answers, review_status, whole_approval
from astrologer.knowledge.fear_sweep import HOLDS
from astrologer.knowledge.general_approval import active_general_approvals, review_pack_items
from astrologer.knowledge.review_status import METHODS_ANSWERED, as_reviewed
from astrologer.knowledge.varga_interpretation import VARGA_SOURCES
from astrologer.knowledge.yoga_interpretation import NO_VERSE_LOCATED
from astrologer.localization.localize import translate_text
from astrologer.localization.texts_panel import OWNER_APPROVED_NOTE
from astrologer.main import create_app

REPO = Path(__file__).resolve().parents[3]
ON = date(2026, 12, 25)
REGISTER = active_general_approvals()
REVIEWED = [i for i in review_pack_items() if REGISTER.status(i) == "REVIEWER_APPROVED"]
NOTES = [NO_VERSE_LOCATED, *(s.note for s in VARGA_SOURCES.values() if "25 Dec 2026" in s.note)]
BIRTH = {
    "birth_date": "1990-01-21",
    "birth_time": "09:00",
    "timezone": "UTC",
    "latitude": 0,
    "longitude": 0,
}


# --- the Hindi of the readings -------------------------------------------------------------------


def test_the_67_readings_hindi_is_reviewed_as_drafted() -> None:
    before = {r.item_id: r for r in hindi_v6().records}
    # NEXT-V170 added one text (item 1.41, record v8); NEXT-ADFIXES changed brackets (record v9).
    corpus = hindi_v8()
    changed = [r for r in corpus.records if r.item_id in before and r != before[r.item_id]]
    assert len(changed) == 67 and corpus.version == "v8"
    for record in changed:
        assert record.status == "REVIEWER_APPROVED" and record.hindi == record.draft
        assert record.approval is not None and not record.approval.edited
        assert record.approval.approved_on == ON
        assert record.source_id not in HOLDS
    assert [r for r in corpus.records if r.status == "HELD"] == [
        r for r in before.values() if r.status == "HELD"
    ]


def test_the_confirmation_is_recorded_once(capsys: pytest.CaptureFixture[str]) -> None:
    after, approved, refused = whole_approval.confirm_readings(
        hindi_v6(), approved_on=ON, channel="test"
    )
    assert (len(approved), refused, after.version) == (67, [], "v7")
    args = ["--confirm-readings", "--approved-on", "2026-12-25", "--channel", "again"]
    with pytest.raises(SystemExit):
        whole_approval.main(args)
    assert "already confirmed" in capsys.readouterr().err


def test_a_held_reading_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    corpus = hindi_v6()
    record = next(r for r in corpus.records if hindi_expert_texts.is_reading_hindi(r))
    monkeypatch.setitem(HOLDS, record.source_id, next(iter(HOLDS.values())))
    after, approved, refused = whole_approval.confirm_readings(
        corpus, approved_on=ON, channel="test"
    )
    assert len(approved) == 66 and refused == [f"{record.item_id}: held by the fear rule"]
    assert record in after.records


# --- the questions of method ---------------------------------------------------------------------


def test_every_question_is_answered_but_those_that_need_new_wording() -> None:
    answers = method_answers.active_method_answers()
    assert answers is not None and answers.answered_on == ON
    questions = {q.question_id: q for q in method_answers.method_questions()}
    answered = {q.question_id for q in answers.questions}
    assert len(answered) == 47
    assert set(questions) - answered == set(method_answers.NOT_ANSWERED)
    assert all(questions[q.question_id].sha256 == q.question_sha256 for q in answers.questions)


def test_a_question_that_changes_is_open_again() -> None:
    question = next(q for q in method_answers.method_questions() if q.question_id == "varga.1")
    assert method_answers.answer_line("varga.1", question.text) is not None
    assert method_answers.answer_line("varga.1", question.text + " And v.6?") is None
    assert method_answers.answer_line("final-review.q3", "any text") is None


def test_the_evidence_leaves_no_question_of_method_open() -> None:
    said = 0
    for item in REVIEWED:
        shown = as_reviewed(REGISTER, item)
        for text in (
            shown.interpretive_reasoning,
            shown.transcription_notes or "",
            *shown.conventions,
        ):
            assert _OPEN_METHOD.search(text) is None, text
            said += "25 Dec 2026" in text
    assert said > 0
    # Each wording is in use: the phrase it replaces is in a record.
    kept = json.dumps(
        [i.justification.model_dump(mode="json") for i in REVIEWED], ensure_ascii=False
    )
    kept = kept.replace("provisional record", "record").replace(" (with the flag)", "")
    assert all(question in kept for question, _ in METHODS_ANSWERED)


def test_the_approval_is_not_told_as_a_page_check_or_a_source() -> None:
    page = METHODS_ANSWERED[0][1]
    assert "no page check of his own is recorded" in page
    assert NO_VERSE_LOCATED.startswith("No verse naming this condition was found")
    for question, answer in METHODS_ANSWERED:
        # A note a guard holds ("that conflict …") was held before, and stays so.
        assert "verified" not in answer
        assert evidence_note_violation(answer) == evidence_note_violation(question)


def test_without_a_recorded_answer_the_old_notes_stay(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(review_status, "methods_approved_on", lambda: None)
    texts = [as_reviewed(REGISTER, i).transcription_notes or "" for i in REVIEWED]
    assert any("not yet verified by the reviewer" in text for text in texts)


@pytest.mark.parametrize("note", NOTES)
def test_each_reworded_note_has_its_hindi_and_names_the_recorded_date(note: str) -> None:
    assert len(NOTES) == 3
    assert method_answers.methods_approved_on() in note
    hindi = translate_text(note)
    assert hindi is not None and hindi[1] == () and "25 दिसंबर 2026" in hindi[0]
    assert hindi_guard_violations(hindi[0]) == []


# --- what stays held -----------------------------------------------------------------------------


def test_the_held_items_stay_held() -> None:
    assert len(HOLDS) == 24
    pack = (REPO / "research/final-review/review-pack.md").read_text()
    assert pack.count("Answer: ______________________________") == 3


# --- the replies ---------------------------------------------------------------------------------


@pytest.mark.parametrize("area", ["wealth", "career", "marriage", "property", "education"])
def test_a_reply_leaves_nothing_open_in_either_language(area: str) -> None:
    client = TestClient(create_app(Settings(llm_enabled=False, plain_words_enabled=True)))
    for language in ("en", "hi"):
        reply = client.post(
            "/api/v1/consultation",
            json={
                "birth_input": BIRTH,
                "as_of": "2026-12-25T00:00:00Z",
                "question": f"What does my chart say about {area}?",
                "language": language,
            },
        ).json()
        assert [text for text in _strings_shown(reply) if _OPEN_METHOD.search(text)] == []
        sent = json.dumps(reply, ensure_ascii=False)
        # NEXT-V142: no Hindi awaits him; the owner's approval of the gentler wordings is final.
        assert OWNER_APPROVED_NOTE not in sent
        if area == "wealth":
            note = (reply.get("localization") or {}).get("hindi_reviewed_note")
            assert note == (
                None
                if language == "en"
                else "यहाँ दिखाई गई व्याख्याओं की हिंदी: पंडित शास्त्री द्वारा समीक्षित · 25 दिसंबर 2026।"
            )
