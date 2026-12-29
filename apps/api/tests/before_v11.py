"""NEXT-V11-REVIEWED: the records as they were before Pandit Shastri's approval of the packs as a
whole and the owner's fear sweep, rebuilt from the shipped ones.  The ``before_v11_reviewed``
fixture runs the app on them; the tests of the recorders tick packs whose items are still open."""

from astrologer.knowledge import commentary, general_approval, hindi_expert_texts
from astrologer.knowledge.fear_sweep import HELD_BY, HELD_ON, RELEASED
from astrologer.knowledge.owner_approval import OWNER_APPROVED, ReadingHold
from astrologer.knowledge.whole_approval import UNSETTLED, is_settled_hindi


def general_approvals_v4() -> general_approval.GeneralApprovalRegister:
    """NEXT-V124: P1 and P6 under the general approval, the rest reviewed as a whole."""
    register = general_approval.active_general_approvals()
    items = tuple(
        item.model_copy(update={"status": "REVIEWER_GENERAL_APPROVAL", "review": None})
        if item.item_id in UNSETTLED
        else item
        for item in register.items
    )
    return register.model_copy(update={"version": "v4", "items": items})


# NEXT-V170: Pandit Shastri's own reading of the 10th lord in the 7th house came later.
LATER = frozenset({"1.41"})


def hindi_v8() -> hindi_expert_texts.HindiExpertCorpus:
    """NEXT-ADFIXES: the Hindi record of release 1.9.2, each text as drafted and approved, with the
    brackets that repeat the word before them."""
    corpus = hindi_expert_texts.load_corpus()
    records = tuple(
        item
        if item.hindi is None or item.hindi == item.draft or item.approval is None
        else item.model_copy(
            update={
                "hindi": item.draft,
                "hindi_sha256": item.draft_sha256,
                "approval": item.approval.model_copy(update={"notes": ""}),
            }
        )
        for item in corpus.records
    )
    return corpus.model_copy(update={"version": "v8", "records": records})


def hindi_v6() -> hindi_expert_texts.HindiExpertCorpus:
    """NEXT-V130: the Hindi record of release 1.2.6, the Hindi of the 67 readings owner-approved
    with his confirmation pending."""
    corpus = hindi_v8()
    records = tuple(
        item.model_copy(update={"status": OWNER_APPROVED, "approval": None})
        if hindi_expert_texts.is_reading_hindi(item)
        else item
        for item in corpus.records
        if item.item_id not in LATER
    )
    return corpus.model_copy(update={"version": "v6", "records": records})


def hindi_v5() -> hindi_expert_texts.HindiExpertCorpus:
    """NEXT-V124: the Hindi record of release 1.2.3, the two texts of P1 and P6 owner-approved."""
    corpus = hindi_v6()
    records = tuple(
        item.model_copy(update={"status": OWNER_APPROVED, "approval": None})
        if is_settled_hindi(item)
        else item
        for item in corpus.records
    )
    return corpus.model_copy(update={"version": "v5", "records": records})


def general_approvals_v3() -> general_approval.GeneralApprovalRegister:
    """Every item under the general approval, none reviewed."""
    register = general_approval.active_general_approvals()
    items = tuple(
        item.model_copy(update={"status": "REVIEWER_GENERAL_APPROVAL", "review": None})
        for item in register.items
    )
    return register.model_copy(update={"version": "v3", "review": None, "items": items})


def commentary_v2() -> commentary.CommentaryCorpus:
    """The 35 commentaries under the general approval."""
    corpus = commentary.active_commentary_corpus()
    records = tuple(
        record.model_copy(update={"status": "REVIEWER_GENERAL_APPROVAL", "reviewer_approval": None})
        for record in corpus.records
    )
    return corpus.model_copy(update={"version": "v2", "records": records})


def hindi_v2() -> hindi_expert_texts.HindiExpertCorpus:
    """The 122 Hindi texts of the first pack, owner-approved with the review pending."""
    corpus = hindi_expert_texts.load_corpus()
    records = tuple(
        item.model_copy(
            update={
                "status": OWNER_APPROVED,
                "hindi": item.draft,
                "hindi_sha256": item.draft_sha256,
                "approval": None,
                "hold": None,
            }
        )
        for item in corpus.records
        if item.item_id[0] in "123" and item.item_id not in LATER
    )
    return corpus.model_copy(update={"version": "v2", "records": records})


def hindi_v4() -> hindi_expert_texts.HindiExpertCorpus:
    """NEXT-V121: the Hindi record of release 1.2, with the four texts of the released readings
    held."""
    corpus = hindi_v5()
    holds = {text: release.hold for release in RELEASED.values() for text in release.texts}
    records = tuple(
        item
        if (hold := holds.get(item.source_id or "")) is None
        else item.model_copy(
            update={
                "status": "HELD",
                "hold": ReadingHold(
                    held_by=HELD_BY, held_on=HELD_ON, kind=hold.kind, reason=hold.why
                ),
            }
        )
        for item in corpus.records
    )
    return corpus.model_copy(update={"version": "v4", "records": records})
