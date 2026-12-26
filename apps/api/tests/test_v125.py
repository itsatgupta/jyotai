"""NEXT-V125: no text says a review is pending that is done (owner-approved correction, Atul,
2026-12-24): the evidence of the approved readings, and the lines beside them, English and Hindi."""

import re
from pathlib import Path
from typing import Any

import pytest
from consultation_quality_benchmark import _STALE_STATUS, _strings_shown
from test_general_approval import READINGS
from test_v124 import CODES, _reply

from astrologer.application.matching_questions import MATCHING_REPLIES, MatchingQuestionKind
from astrologer.composition.children_guard import child_wording_violation
from astrologer.composition.fear_guard import evidence_note_violation
from astrologer.composition.hindi_guard import hindi_guard_violations
from astrologer.knowledge.general_approval import (
    NO_GENERAL_APPROVAL,
    active_general_approvals,
    content_sha256,
    item_identity,
    review_pack_items,
)
from astrologer.knowledge.review_status import (
    REVIEW_NOTES,
    as_reviewed,
    review_note,
    review_scope,
)
from astrologer.knowledge.whole_approval import UNSETTLED
from astrologer.localization.localize import translate_text

REPO = Path(__file__).resolve().parents[3]
REGISTER = active_general_approvals()
APPROVED = [item for item in review_pack_items() if REGISTER.status(item) == "REVIEWER_APPROVED"]
_OLD = re.compile(r"(?i)provisional|general approval|with the flag|not yet seen|asked to decide\\.")


def _notes(item: Any) -> str:
    shown = as_reviewed(REGISTER, item)
    return " ".join(
        (shown.interpretive_reasoning, *shown.conventions, shown.transcription_notes or "")
    )


def test_only_p1_and_p6_are_approved_individually() -> None:
    assert len(APPROVED) > 30
    own = {item_identity(i)[1] for i in APPROVED if review_scope(REGISTER, i) == "individual"}
    assert own == set(UNSETTLED) == set(REVIEW_NOTES)
    assert {review_scope(REGISTER, item) for item in APPROVED} == {"whole", "individual"}
    # Nothing is said of an item no review covers.
    p1 = READINGS["P1"]
    assert review_scope(NO_GENERAL_APPROVAL, p1) is None
    assert review_note(NO_GENERAL_APPROVAL, p1) is None
    assert as_reviewed(NO_GENERAL_APPROVAL, p1) is p1.justification


@pytest.mark.parametrize("item", APPROVED, ids=lambda item: item_identity(item)[1])
def test_the_evidence_of_a_reviewed_item_names_no_finished_step_as_open(item: Any) -> None:
    before = content_sha256(item)
    notes = _notes(item)
    assert _OLD.search(notes) is None and "  " not in notes
    # The record he approved is as it was; its verse and translation are untouched (its author line
    # names the owner's adoption: ``test_v126``).
    assert content_sha256(item) == before
    shown, kept = as_reviewed(REGISTER, item), item.justification
    changed = {"author", "interpretive_reasoning", "conventions", "transcription_notes"}
    assert shown.model_dump(exclude=changed) == kept.model_dump(exclude=changed)


@pytest.mark.parametrize("code", sorted(READINGS))
def test_each_career_timing_reading_says_how_its_wording_was_approved(code: str) -> None:
    notes = as_reviewed(REGISTER, READINGS[code]).transcription_notes or ""
    how = (
        "individually, as written, on 24 Dec 2026."
        if code in CODES
        else "with the review packs, as a whole, on 23 Dec 2026."
    )
    assert notes.endswith(
        f"drafted by an AI agent from the verse; Pandit Shastri approved it {how}"
    )
    # NEXT-V130: he approved the method; no page check by him is recorded, and the note says so.
    assert "the source is not yet verified by the reviewer" not in notes
    assert (
        "on 25 Dec 2026 Pandit Shastri approved the method as currently implemented; no page "
        "check of his own is recorded."
    ) in notes


def test_the_questions_on_p1_and_p6_read_as_answered() -> None:
    assert (
        "The Sanskrit order is followed; Pandit Shastri was asked to decide, and approved the "
        "reading as written on 24 Dec 2026."
    ) in _notes(READINGS["P1"])
    assert (
        "The reviewer held this inference on 2026-11-24 and approved it as written on 24 Dec 2026."
    ) in _notes(READINGS["P6"])


@pytest.mark.parametrize("code", CODES)
def test_the_review_note_passes_every_guard_in_both_languages(code: str) -> None:
    note = review_note(REGISTER, READINGS[code])
    assert note is not None and "24 Dec 2026 he approved the reading as written" in note
    assert child_wording_violation(note) is None and evidence_note_violation(note) is None
    found = translate_text(note)
    assert found is not None and found[1] == () and "24 दिसंबर 2026" in found[0]
    assert hindi_guard_violations(found[0]) == []


@pytest.mark.parametrize("code", CODES)
@pytest.mark.parametrize("language", ["en", "hi"])
def test_a_reply_says_the_decision_and_nothing_stale(code: str, language: str) -> None:
    reply = _reply(code, language)
    items = {item["rule_id"]: item for item in _items(reply)}
    item = items[READINGS[code].reading_id]
    assert item["review_scope"] == "individual"
    date = "24 Dec 2026" if language == "en" else "24 दिसंबर 2026"
    assert date in item["review_note"]
    assert all(
        other["review_scope"] == "whole" and "review_note" not in other
        for rule_id, other in items.items()
        if rule_id not in UNSETTLED
    )
    assert [text for text in _strings_shown(reply) if _STALE_STATUS.search(text)] == []


def _items(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, dict):
        own = [value] if "justification" in value and "badge" in value else []
        return own + [item for part in value.values() for item in _items(part)]
    return [item for part in value for item in _items(part)] if isinstance(value, list) else []


def test_the_reply_on_a_koota_says_its_reading_is_shown() -> None:
    line = MATCHING_REPLIES[MatchingQuestionKind.MEANING]
    assert "the readings Pandit Shastri has reviewed" in line and "not shown" not in line
    assert "a meaning for a marriage" in line


def test_the_about_page_explains_the_labels_in_use_and_dates_each_approval() -> None:
    about = (REPO / "apps/web/src/components/About.tsx").read_text()
    # NEXT-GENTLE-LIVE: the gentler wordings carry the owner-approved label.
    for name in ("REVIEWED_COMMENTARY_LABEL", "OWNER_APPROVED_LABEL", "OWNER_ONLY_LABEL"):
        assert f"<dt>{{t({name})}}</dt>" in about
    assert "GENERAL_APPROVAL_LABEL" not in about and "eneral approval" not in about
    dates = {REGISTER.reviewed_on(item) for item in APPROVED}
    assert dates == {"23 Dec 2026", "24 Dec 2026"}
    assert all(f"On {date} he approved" in about for date in dates if date)
