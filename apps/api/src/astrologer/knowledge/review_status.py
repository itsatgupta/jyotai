"""NEXT-V125: a reading's evidence says the review status it has now.

The records of the review packs were written before Pandit Shastri approved them: their notes say
"the reviewer has not yet seen this wording", "is asked to decide" and "(provisional)".  Each record
is what he approved, bound by its SHA-256 (``knowledge.general_approval``), so it is not rewritten.
Instead the evidence of a ``REVIEWER_APPROVED`` item is worded here, when it is shown, from the
register: the item's own review (approved individually) or the register's (approved with the packs,
as a whole) and its date.  A DRAFT item, or one under the general approval, keeps its words.

Only the review status is worded anew.  Questions of method that are still open (which domain a
term belongs to, the source's page check) stay as recorded.
"""

import re
from typing import Final, Literal

from astrologer.knowledge.career_timing_readings import CAREER_TIMING_WORDING_NOTE
from astrologer.knowledge.general_approval import (
    GeneralApprovalRegister,
    Item,
    item_identity,
)
from astrologer.knowledge.owner_approval import display_date
from astrologer.knowledge.provisional import ProvisionalJustification

ReviewScope = Literal["whole", "individual"]
"""Approved with the review packs, together, or on its own."""

P1_ID: Final = "provisional.bphs.timing.career.10th_lord.dasha.v1"
P6_ID: Final = "provisional.bphs.timing.career.5th_lord.joined_10th_lord.md.v1"

# What the reviewer was asked on an item he approved individually, and what he decided.
REVIEW_NOTES: Final[dict[str, str]] = {
    P1_ID: (
        "Pandit Shastri was asked which house lord's Dasha the verse speaks of, because the "
        "edition's Hindi differs from its Sanskrit. On {date} he approved the reading as written, "
        "with the tenth-house lord."
    ),
    P6_ID: (
        "Pandit Shastri was asked how to divide the printed words that describe this period. On "
        "{date} he approved the reading as written, with the word division it uses."
    ),
}
_WORDING: Final[dict[ReviewScope, str]] = {
    "whole": (
        "The statement was drafted by an AI agent from the verse; Pandit Shastri approved it with "
        "the review packs, as a whole, on {date}."
    ),
    "individual": (
        "The statement was drafted by an AI agent from the verse; Pandit Shastri approved it "
        "individually, as written, on {date}."
    ),
}
# The open question of an item, once he has answered it.
_ANSWERED: Final = (
    (
        "the reviewer is asked to decide.",
        "Pandit Shastri was asked to decide, and approved the reading as written on {date}.",
    ),
    ("and is asked to decide it.", "and approved it as written on {date}."),
)
# "Domain tag: Wealth (provisional)." and "the separate provisional Wealth and Property records".
_TAG: Final = re.compile(r" \(provisional\)")
_RECORD: Final = re.compile(r"\bprovisional (?=(?:[A-Z][a-z]+ (?:and [A-Z][a-z]+ )?)?records?\b)")
_FLAG: Final = " (with the flag)"


def review_scope(register: GeneralApprovalRegister, item: Item) -> ReviewScope | None:
    """Whether a reviewed item was approved on its own or with the packs; None if not reviewed."""
    review = register.review_of(item)
    if review is None:
        return None
    item_id = item_identity(item)[1]
    own = any(entry.item_id == item_id and entry.review is not None for entry in register.items)
    return "individual" if own else "whole"


def review_note(register: GeneralApprovalRegister, item: Item) -> str | None:
    """What was asked and decided on an individually approved item, else None."""
    if review_scope(register, item) != "individual":
        return None
    note = REVIEW_NOTES.get(item_identity(item)[1])
    return None if note is None else note.format(date=register.reviewed_on(item))


def as_reviewed(register: GeneralApprovalRegister, item: Item) -> ProvisionalJustification:
    """The item's justification, its notes worded for the review it has now."""
    justification = item.justification
    review = register.review_of(item)
    scope = review_scope(register, item)
    if review is None or scope is None:
        return justification
    date = display_date(review.approved_on)

    def worded(text: str) -> str:
        text = text.replace(CAREER_TIMING_WORDING_NOTE, _WORDING[scope].format(date=date))
        if scope == "individual":
            for asked, answered in _ANSWERED:
                text = text.replace(asked, answered.format(date=date))
        return _RECORD.sub("", _TAG.sub("", text)).replace(_FLAG, "")

    notes = justification.transcription_notes
    return justification.model_copy(
        update={
            "interpretive_reasoning": worded(justification.interpretive_reasoning),
            "conventions": tuple(worded(text) for text in justification.conventions),
            "transcription_notes": None if notes is None else worded(notes),
        }
    )
