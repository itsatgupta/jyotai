"""NEXT-V142: the owner's approval of the 27 gentler wordings is final (owner decision, Atul,
2026-12-26): their label, the record, and what the app no longer says."""

from datetime import date
from pathlib import Path

import pytest

from astrologer.common.brand import as_approved
from astrologer.composition.hindi_guard import hindi_guard_violations
from astrologer.knowledge import gentle_wordings as g
from astrologer.knowledge.owner_approval import (
    OWNER_APPROVED,
    OWNER_FINAL,
    OWNER_FINAL_LABEL,
    OwnerApproval,
    may_be_shown,
    reading_label,
)
from astrologer.localization.localize import translate_text

REPO = Path(__file__).resolve().parents[3]
HINDI_LABEL = "JyotAI के संचालक द्वारा अनुमोदित, स्वतंत्र रूप से प्रमाणित नहीं"


def test_the_record_has_the_owners_final_approval_with_its_date() -> None:
    corpus = g.active_gentle_wordings()
    final = [record for record in corpus.records if record.status == OWNER_FINAL]
    assert len(final) == len(g.shown_wordings()) == 27
    assert not [record for record in corpus.records if record.status == OWNER_APPROVED]
    for record in final:
        assert record.owner_approval is not None and record.reviewer_approval is None
        assert record.owner_approval.approved_on == date(2026, 12, 26)
        assert "NEXT-V142" in record.owner_approval.channel
    assert g.owner_final_on(corpus) == date(2026, 12, 26)
    assert (corpus.version, g.wording_release(final[0].item_id)) == ("v3", corpus.release_id)


def test_making_it_final_changes_only_what_awaited_a_review(before_v142: None) -> None:
    earlier = g.active_gentle_wordings()
    assert g.owner_final_on(earlier) is None
    approval = OwnerApproval(approved_on=date(2026, 12, 26), channel="test")
    final = g.finalise_by_owner(earlier, approval)
    for old, new in zip(earlier.records, final.records, strict=True):
        same = {"status", "owner_approval"} if old.status == OWNER_APPROVED else set()
        assert new.model_dump(exclude=same) == old.model_dump(exclude=same)
    assert final.version == "v3" and g.finalise_by_owner(final, approval) == final


def test_a_final_wording_needs_the_owners_approval() -> None:
    assert not may_be_shown(OWNER_FINAL, None, None)
    record = next(iter(g.shown_wordings().values()))
    with pytest.raises(ValueError, match="carries his approval"):
        g.GentleWording.model_validate({**record.model_dump(), "owner_approval": None})


def test_the_label_is_the_owners_in_both_languages() -> None:
    assert reading_label(OWNER_FINAL) == OWNER_FINAL_LABEL
    assert OWNER_FINAL_LABEL == "Owner-approved, not independently certified"
    label = translate_text(OWNER_FINAL_LABEL)
    assert label is not None and label[0] == HINDI_LABEL
    web = as_approved((REPO / "apps/web/src/lib/hindi.ts").read_text("utf-8"))
    assert f'"{OWNER_FINAL_LABEL}": "{HINDI_LABEL}"' in web
    note = translate_text(g.RULE_NOTES[OWNER_FINAL])
    assert note is not None and not hindi_guard_violations(note[0])


def test_the_web_says_nowhere_that_his_review_is_pending() -> None:
    for name in ("components/About.tsx", "components/Reading.tsx", "lib/provisional.ts"):
        text = (REPO / "apps/web/src" / name).read_text("utf-8").lower()
        assert "review pending" not in text and "review is pending" not in text
        assert "review of it is pending" not in text
    hindi = (REPO / "apps/web/src/lib/hindi.ts").read_text("utf-8")
    assert "समीक्षा लंबित" not in hindi and "review pending" not in hindi
