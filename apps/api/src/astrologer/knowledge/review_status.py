"""NEXT-V125: a reading's evidence says the review status it has now.

The records of the review packs were written before Pandit Shastri approved them: their notes say
"the reviewer has not yet seen this wording", "is asked to decide" and "(provisional)".  Each record
is what he approved, bound by its SHA-256 (``knowledge.general_approval``), so it is not rewritten.
Instead the evidence of a ``REVIEWER_APPROVED`` item is worded here, when it is shown, from the
register: the item's own review (approved individually) or the register's (approved with the packs,
as a whole) and its date.  A DRAFT item, or one under the general approval, keeps its words.

Only the review status is worded anew.

NEXT-V126 (owner, 2026-12-25), in the same way, for what else is no longer true:

* the author line names the owner's adoption with its date (:func:`adopted_on`) on every item the
  owner has approved; "(pending)" stays on an item he has not (the rules with held wording);
* its translation is headed "Translation", and "Draft translation" only on a DRAFT item
  (:func:`translation_heading`);
* a commentary no longer says that JyotAI does not calculate nīca-bhaṅga (it checks one condition of
  it since NEXT-YOGAS-01), and a source it cites is no longer called provisional once it is reviewed
  (:func:`commentary_as_now`).

NEXT-V130: on 2026-12-25 he approved the packs' open questions of method "as currently implemented"
(``knowledge.method_answers``), so a reviewed item's evidence says that in place of each question
(:data:`METHODS_ANSWERED`).  He approved the method: no page check of his own is recorded, and the
notes on the seven Career timing readings say so.
"""

import re
from collections.abc import Mapping
from datetime import date
from typing import Final, Literal

from astrologer.knowledge.career_timing_readings import CAREER_TIMING_WORDING_NOTE
from astrologer.knowledge.general_approval import (
    GeneralApprovalRegister,
    Item,
    item_identity,
)
from astrologer.knowledge.gentle_wordings import RULE_NOTES, GentleWording
from astrologer.knowledge.method_answers import methods_approved_on
from astrologer.knowledge.owner_approval import display_date
from astrologer.knowledge.provisional import (
    PROVISIONAL_AUTHOR_AI_DRAFTED,
    ProvisionalJustification,
    ProvisionalRule,
)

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
# NEXT-V130: each question of method in a reviewed item's evidence, and his answer to it.
METHODS_ANSWERED: Final[tuple[tuple[str, str], ...]] = (
    (
        "the source is not yet verified by the reviewer.",
        "on {date} Pandit Shastri approved the method as currently implemented; no page check of "
        "his own is recorded.",
    ),
    (
        "the expert review decides whether it is a Property or a Wealth clause.",
        "Pandit Shastri was asked whether it is a Property or a Wealth clause, and on {date} "
        "approved it as currently implemented (Property).",
    ),
    (
        "Whether a verse applies unchanged to every chart is for the expert review.",
        "Pandit Shastri was asked whether a verse applies unchanged to every chart, and on "
        "{date} approved this use, as currently implemented.",
    ),
    (
        "Whether the term applies unchanged to every chart is for the expert review.",
        "Pandit Shastri was asked whether the term applies unchanged to every chart, and on "
        "{date} approved this use, as currently implemented.",
    ),
    (
        "the expert review decides whether it belongs to Wealth, to another domain, or to none.",
        "Pandit Shastri was asked whether it belongs to Wealth, to another domain, or to none, and "
        "on {date} approved it as currently implemented (Wealth).",
    ),
    (
        "that conflict is a question for the reviewer in the review pack and is not used here.",
        "that conflict is not used here, which Pandit Shastri approved on {date} as currently "
        "implemented.",
    ),
    (
        "points the same way and is left for the expert review.",
        "points the same way and is not used.",
    ),
    (
        "; the reviewer is asked.",
        "; Pandit Shastri was asked, and on {date} approved this as currently implemented.",
    ),
    (
        "Mars is not used (a review-pack question).",
        "Mars is not used, which Pandit Shastri approved on {date} as currently implemented.",
    ),
    (
        "this record lets an Education answer show it until the expert decides whether the "
        "admitted term may be tagged Education (review-pack question).",
        "this record lets an Education answer show it. Pandit Shastri was asked whether the "
        "admitted term may be tagged Education instead, and on {date} approved the record "
        "as currently implemented.",
    ),
    (
        "whether it covers learning in general or the named branches only is a review-pack "
        "question.",
        "Pandit Shastri was asked whether it covers learning in general or the named branches "
        "only, and on {date} approved it as currently implemented (learning in general).",
    ),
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


# The owner's decision to show an item: the register's (2026-12-11, every item it lists) or, for the
# four Career timing readings he held that day and showed again (P1, P3, P4, P6; NEXT-PANEL-FIX),
# the later one (``docs/admissions/jyotish.general-approval.review-packs.v3.md``).
SHOWN_AGAIN_ON: Final = date(2026, 12, 12)
SHOWN_AGAIN: Final = frozenset(
    {
        P1_ID,
        "provisional.bphs.timing.career.9th_lord.in_10.md.v1",
        "provisional.bphs.timing.career.5th_lord.in_10.md.v1",
        P6_ID,
    }
)
_ADOPTED_AUTHOR: Final = "drafted_by: AI agent; adopted_by: project owner ({date})"
TranslationHeading = Literal["Translation", "Draft translation"]


def adopted_on(register: GeneralApprovalRegister, item: Item) -> date | None:
    """The date the project owner approved the item for display; None while he has not."""
    if register.approval is None or register.status(item) == "DRAFT":
        return None
    item_id = item_identity(item)[1]
    if all(entry.item_id != item_id for entry in register.items):
        return None
    return SHOWN_AGAIN_ON if item_id in SHOWN_AGAIN else register.approval.approved_on


def author_line(register: GeneralApprovalRegister, item: Item) -> str:
    """Who drafted the item and the owner's adoption with its date, or "(pending)"."""
    author = item.justification.author
    adopted = adopted_on(register, item)
    if adopted is None or author != PROVISIONAL_AUTHOR_AI_DRAFTED:
        return author
    return _ADOPTED_AUTHOR.format(date=display_date(adopted))


def translation_heading(register: GeneralApprovalRegister, item: Item) -> TranslationHeading:
    return "Draft translation" if register.status(item) == "DRAFT" else "Translation"


# What a commentary says of the app that is no longer true, and what is, in English and Hindi.  Each
# record stays as Pandit Shastri approved it (bound by its SHA-256).
COMMENTARY_NOW: Final[Mapping[str, tuple[tuple[str, str], ...]]] = {
    "en": (
        (
            "(nīca-bhaṅga), which this app does not calculate, so",
            "(nīca-bhaṅga), which this commentary does not take into account, so",
        ),
    ),
    "hi": (
        (
            "(नीचभंग) की भी जाँच करती है, जिनकी गणना यह ऐप नहीं करता, इसलिए",
            "(नीचभंग) की भी जाँच करती है, जिन पर यह टिप्पणी विचार नहीं करती, इसलिए",
        ),
    ),
}
_PROVISIONAL_SOURCE: Final = re.compile(r"\(provisional (?:rule|signification) (?P<id>[^)\s]+)\)")


def commentary_as_now(text: str, language: Literal["en", "hi"] = "en") -> str:
    """A commentary's text with what it says of the app as it is now."""
    for old, new in COMMENTARY_NOW[language]:
        text = text.replace(old, new)
    return text


def commentary_as_approved(text: str) -> str:
    """The text of the record behind a commentary shown as :func:`commentary_as_now` words it."""
    for old, new in COMMENTARY_NOW["en"]:
        text = text.replace(new, old)
    return text


def source_as_now(register: GeneralApprovalRegister, source: str) -> str:
    """A source a commentary cites: a reading Pandit Shastri approved is not called provisional."""
    reviewed = {entry.item_id for entry in register.items if entry.status == "REVIEWER_APPROVED"}
    return _PROVISIONAL_SOURCE.sub(
        lambda found: (
            f"(reviewed reading {found['id']})" if found["id"] in reviewed else found.group()
        ),
        source,
    )


def _methods_worded(text: str) -> str:
    """A note of a shown item: not called provisional, and with his answer to each question of
    method in place of the question."""
    text = _RECORD.sub("", _TAG.sub("", text)).replace(_FLAG, "")
    if (methods := methods_approved_on()) is not None:
        for question, answer in METHODS_ANSWERED:
            text = text.replace(question, answer.format(date=methods))
    return text


def as_gentle(rule: ProvisionalRule, gentle: GentleWording) -> ProvisionalJustification:
    """NEXT-GENTLE-LIVE: the evidence beside a gentler wording of a held rule: who approved the
    wording and when, and one note of JyotAI's own in place of the author's reasoning, which is
    about the wording that is held.  The conventions stay."""
    adopted = gentle.owner_approval
    justification = rule.justification
    return justification.model_copy(
        update={
            "author": justification.author
            if adopted is None
            else _ADOPTED_AUTHOR.format(date=display_date(adopted.approved_on)),
            "interpretive_reasoning": RULE_NOTES[gentle.status],
            "conventions": tuple(_methods_worded(text) for text in justification.conventions),
            "transcription_notes": None,
        }
    )


def as_reviewed(register: GeneralApprovalRegister, item: Item) -> ProvisionalJustification:
    """The item's justification: its author line with the owner's adoption, and its notes worded
    for the review it has now."""
    justification = item.justification
    author = author_line(register, item)
    if author != justification.author:
        justification = justification.model_copy(update={"author": author})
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
        return _methods_worded(text)

    notes = justification.transcription_notes
    return justification.model_copy(
        update={
            "interpretive_reasoning": worded(justification.interpretive_reasoning),
            "conventions": tuple(worded(text) for text in justification.conventions),
            "transcription_notes": None if notes is None else worded(notes),
        }
    )
