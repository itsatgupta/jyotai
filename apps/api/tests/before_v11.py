"""NEXT-V11-REVIEWED: the records as they were before Pandit Shastri's approval of the packs as a
whole and the owner's fear sweep, rebuilt from the shipped ones.  The ``before_v11_reviewed``
fixture runs the app on them; the tests of the recorders tick packs whose items are still open."""

from astrologer.knowledge import commentary, general_approval, hindi_expert_texts
from astrologer.knowledge.owner_approval import OWNER_APPROVED


def general_approvals_v3() -> general_approval.GeneralApprovalRegister:
    """Every item under the general approval, none reviewed."""
    register = general_approval.active_general_approvals()
    items = tuple(
        item.model_copy(update={"status": "REVIEWER_GENERAL_APPROVAL"}) for item in register.items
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
        if item.item_id[0] in "123"
    )
    return corpus.model_copy(update={"version": "v2", "records": records})
