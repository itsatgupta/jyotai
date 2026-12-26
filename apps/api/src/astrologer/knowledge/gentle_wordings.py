"""NEXT-GENTLE-LIVE: gentler wordings of the readings that are held.

Two kinds of reading are held: the 24 the owner's fear rule holds (``knowledge.fear_sweep.HOLDS``)
and the 18 provisional rules whose verse's own clause may not be shown (``wording == "held"``).
On 2026-12-26 the owner (Atul) decided, with Pandit Shastri's go-ahead to gentler wording in
principle, that each may be shown in one gentler wording that keeps the source's meaning honestly
and predicts no misfortune: "heavy expense" becomes spending, a theme to be mindful of.

``knowledge/data/jyotish-gentle-wordings.json`` has one record per held item (42), bound to the held
text by its SHA-256.  **The held records are not changed**: the original stays held, with whatever
approval it had, and the gentler wording is laid over it where an answer is built
(:func:`with_gentle`, :func:`shown_wording`).  A record's status:

* ``OWNER_APPROVED_REVIEW_PENDING``: shown, in English and Hindi, labelled "Owner-approved; Pandit
  Shastri's review pending";
* ``OWNER_APPROVED_FINAL`` (NEXT-V142): the same, and the owner's approval is final: no review is
  planned, and the label is "Owner-approved, not independently certified";
* ``REVIEWER_APPROVED``: he approved it, as written or with his edit: "Reviewed by Pandit Shastri";
* ``REJECTED``: he rejected it, so the item is held again;
* ``HELD``: no honest gentler wording exists (``why_held``), so the item stays held;
* ``DRAFT``: not yet approved by the owner; shown nowhere.

A wording that fails a guard, or whose held text has changed, is not shown whatever its status
(:func:`shown_wordings`).  What a wording leaves out is told to the reviewer in his sheet and to the
reader, for all of them together, on the About page: a note beside one reading would hint at what
the owner's rule holds.

Usage (from ``apps/api``)::

    uv run python -m astrologer.knowledge.gentle_wordings --owner-approve \\
        --approved-on YYYY-MM-DD --channel "<the owner's decision>"
    uv run python -m astrologer.knowledge.gentle_wordings \\
        --write ../../docs/review/gentle-wording-sheet.md --pdf
    uv run python -m astrologer.knowledge.gentle_wordings \\
        --apply ../../docs/review/gentle-wording-sheet.md --approved-on YYYY-MM-DD \\
        --channel "<how his verdicts reached engineering>"

NEXT-V142: ``--owner-final --approved-on YYYY-MM-DD --channel "<his decision>"`` made the owner's
approval final (2026-12-26).  The sheet is kept as a record; nothing waits for a tick.
"""

import argparse
import hashlib
import json
import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from functools import cache
from pathlib import Path
from typing import Any, Final, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from astrologer.composition.fear_guard import evidence_note_violation, source_fear_clause
from astrologer.composition.hindi_guard import hindi_guard_violations
from astrologer.composition.matching_guard import matching_reading_violation
from astrologer.composition.no_repeat import sentences
from astrologer.composition.transit_guard import transit_reading_violation
from astrologer.composition.yoga_guard import reading_violation
from astrologer.knowledge.owner_approval import (
    OPEN_FOR_REVIEW,
    OWNER_APPROVED,
    OWNER_APPROVED_LABEL,
    OWNER_FINAL,
    OWNER_FINAL_LABEL,
    REVIEWER_LABEL,
    OwnerApproval,
    ReadingStatus,
    display_date,
    may_be_shown,
    reading_label,
)
from astrologer.knowledge.reviewer_identity import REVIEWER_NAME

RECORD: Final = Path(__file__).parent / "data" / "jyotish-gentle-wordings.json"
CORPUS_ID: Final = "jyotish.gentle-wordings"
SHEET_PDF: Final = Path("docs") / "review" / "gentle-wording-sheet.pdf"
DESKTOP_PDF: Final = Path.home() / "Desktop" / "jyotai-review" / "gentle-wording-sheet.pdf"
Kind = Literal["matching", "yoga", "transit", "rule", "commentary"]


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


class GentleApproval(BaseModel):
    """Pandit Shastri's verdict on one gentler wording."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    reviewer: str = REVIEWER_NAME
    approved_on: date
    channel: str = Field(min_length=3)
    edited: bool = False


class GentleWording(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    item_id: str
    kind: Kind
    held_by: Literal["fear_rule", "held_wording"]
    original_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    """The held text the wording stands in for (:func:`original`)."""
    english: str | None = None
    hindi: str | None = None
    keeps: str = ""
    left_out: str = ""
    why_held: str = ""
    """Why no honest gentler wording exists (``HELD`` only)."""
    status: ReadingStatus = "DRAFT"
    drafted_by: str
    drafted_on: date
    owner_approval: OwnerApproval | None = None
    reviewer_approval: GentleApproval | None = None

    @model_validator(mode="after")
    def _is_consistent(self) -> "GentleWording":
        if self.status == "HELD" and not self.why_held:
            raise ValueError("a held item says why no gentler wording exists")
        if self.status not in {"HELD", "REJECTED"} and self.english is None:
            raise ValueError("a gentler wording has its English")
        if self.status in {OWNER_APPROVED, OWNER_FINAL} and self.owner_approval is None:
            raise ValueError("an owner-approved wording carries his approval")
        if (self.status == "REVIEWER_APPROVED") != (self.reviewer_approval is not None):
            raise ValueError("a reviewed wording (and only one) carries the reviewer's verdict")
        return self


class GentleCorpus(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    corpus_id: Literal["jyotish.gentle-wordings"] = CORPUS_ID
    version: str = Field(pattern=r"^v\d+$")
    records: tuple[GentleWording, ...] = ()

    @model_validator(mode="after")
    def _one_record_per_item(self) -> "GentleCorpus":
        if len({record.item_id for record in self.records}) != len(self.records):
            raise ValueError("one gentler wording per item")
        return self

    @property
    def release_id(self) -> str:
        return f"{self.corpus_id}@{self.version}"


NO_GENTLE_WORDINGS: Final = GentleCorpus(version="v0")
"""No gentler wording: every held item is shown nowhere (the app before 2026-12-26)."""


@cache
def active_gentle_wordings() -> GentleCorpus:
    """The packaged record (loaded once)."""
    return GentleCorpus.model_validate_json(RECORD.read_text("utf-8"))


def write_corpus(corpus: GentleCorpus, path: Path = RECORD) -> None:
    payload = corpus.model_dump(mode="json")
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# --- the held items -------------------------------------------------------------------------------


@dataclass(frozen=True)
class Original:
    """A held item as its own record has it."""

    kind: Kind
    title: str
    reference: str
    source_text: str
    reading: str
    """The reading that is held; for a rule whose wording was never shown, the verse translated."""


def _ordinal(number: int) -> str:
    suffix = {1: "st", 2: "nd", 3: "rd"}.get(number, "th")
    return f"{number}{suffix}"


@cache
def originals() -> Mapping[str, Original]:
    """Every held item, in the packs' order: the fear rule's 24, then the 18 held rules."""
    from astrologer.knowledge.commentary import active_commentary_corpus
    from astrologer.knowledge.fear_sweep import HOLDS
    from astrologer.knowledge.matching_interpretation import active_matching_interpretation
    from astrologer.knowledge.provisional_pack_v7 import ACTIVE_PROVISIONAL_CORPUS
    from astrologer.knowledge.transit_interpretation import (
        PHALADEEPIKA,
        active_transit_interpretation,
    )
    from astrologer.knowledge.yoga_interpretation import YOGA_SOURCES, active_yoga_interpretation

    found: dict[str, Original] = {}
    for koota in active_matching_interpretation().readings:
        found[koota.reading_id] = Original(
            "matching",
            f"The {str(koota.koota or 'total').title()} koota",
            "; ".join(source.url for source in koota.sources),
            " ".join(source.quote for source in koota.sources),
            koota.text,
        )
    for yoga in active_yoga_interpretation().readings:
        sources = [YOGA_SOURCES[source] for source in yoga.source_ids]
        found[yoga.reading_id] = Original(
            "yoga",
            f"{yoga.kind.title()} yoga",
            "; ".join(f"{source.work}, {source.locator}" for source in sources),
            " / ".join(source.quote for source in sources),
            yoga.text,
        )
    for transit in active_transit_interpretation().readings:
        more = f" (Left out of the first wording: {transit.left_out})" if transit.left_out else ""
        found[transit.reading_id] = Original(
            "transit",
            f"{transit.body.title()} in the {_ordinal(transit.house_from_moon)} from the Moon",
            f"{PHALADEEPIKA}, {transit.sloka}",
            transit.verse_quote + more,
            transit.text,
        )
    for rule in ACTIVE_PROVISIONAL_CORPUS.rules:
        verse = rule.justification
        held = rule.wording == "held"
        found[rule.rule_id] = Original(
            "rule",
            f"{rule.rule.name.removesuffix(' (provisional)')}: {rule.domain.value.title()}",
            f"{verse.source_work}, {verse.locator}",
            verse.original_text if held else f"{verse.original_text} {verse.draft_translation}",
            verse.draft_translation if held else rule.statement,
        )
    for commentary in active_commentary_corpus().records:
        found[commentary.commentary_id] = Original(
            "commentary",
            f"Commentary `{commentary.commentary_id}`",
            "; ".join(commentary.sources),
            "",
            commentary.text,
        )
    rules = [rule.rule_id for rule in ACTIVE_PROVISIONAL_CORPUS.rules if rule.wording == "held"]
    return {item: found[item] for item in (*HOLDS, *rules) if item in found}


# --- the guards -----------------------------------------------------------------------------------


def english_violation(item_id: str, kind: Kind, text: str) -> str | None:
    """The first thing in a gentler wording that any guard of its kind bars, else None.  The
    owner's fear rule is always one of them, with the stricter check of an evidence note."""
    from astrologer.knowledge.wording_checks import strict_statement_violation

    problem: str | None
    if kind == "matching":
        problem = matching_reading_violation(text)
    elif kind == "yoga":
        problem = reading_violation(text)
    elif kind == "transit":
        problem = transit_reading_violation(text)
    elif kind == "rule":
        problem = strict_statement_violation(text)
    else:
        from astrologer.knowledge.commentary import commentary_violation, situation_catalogue

        problem = commentary_violation(
            text, next(s for s in situation_catalogue() if s.situation_id == item_id)
        )
    return problem or evidence_note_violation(text)


_HINDI_BREAK: Final = re.compile(r"(?<=[।.!?])\s+")


def hindi_violation(text: str, english: str) -> str | None:
    """Why a gentler Hindi may not be shown: a word of any Hindi guard (no exception is allowed), a
    word of misfortune, other digits, or not one sentence for each English one."""
    if words := hindi_guard_violations(text):
        return ", ".join(words)
    if (word := source_fear_clause(text)) is not None:
        return word
    if not re.search(r"[\u0900-\u097f]", text) or re.search(r"[०-९]", text):
        return "the wording must be Hindi with Western digits"
    if len(_HINDI_BREAK.split(text.strip())) != len(sentences(english)):
        return "the Hindi must have as many sentences as the English"
    return None


def problem_with(record: GentleWording) -> str | None:
    """Why the record's wording may not be shown, else None."""
    held = originals().get(record.item_id)
    if held is None:
        return "the item is not held"
    if record.original_sha256 != sha256(held.reading):
        return "stale: the held text has changed"
    if record.english is None:
        return "no gentler wording"
    if (problem := english_violation(record.item_id, record.kind, record.english)) is not None:
        return problem
    return None if record.hindi is None else hindi_violation(record.hindi, record.english)


@cache
def _shown_from(corpus: GentleCorpus) -> Mapping[str, GentleWording]:
    return {
        record.item_id: record
        for record in corpus.records
        if may_be_shown(record.status, record.reviewer_approval, record.owner_approval)
        and problem_with(record) is None
    }


# --- what the answers read ------------------------------------------------------------------------


def shown_wordings() -> Mapping[str, GentleWording]:
    """The gentler wordings an answer may show, by the held item's id."""
    return _shown_from(active_gentle_wordings())


def shown_wording(item_id: str) -> GentleWording | None:
    return shown_wordings().get(item_id)


def wording_release(item_id: str) -> str | None:
    """The release a shown gentler wording comes from (stored with the answer), else None."""
    return active_gentle_wordings().release_id if item_id in shown_wordings() else None


def reviewed_on(record: GentleWording) -> str | None:
    """The date shown with the reviewer's label, else None."""
    approval = record.reviewer_approval
    return None if approval is None else display_date(approval.approved_on)


def with_gentle[C: BaseModel](corpus: C) -> C:
    """``corpus`` (of the matching, yoga or transit readings) with the gentler wording, its status
    and its approval in place of each held reading that has one to show."""
    shown = shown_wordings()
    data: Any = corpus
    readings = tuple(
        reading.model_copy(
            update={
                "text": gentle.english,
                "status": gentle.status,
                "owner_approval": gentle.owner_approval,
                "reviewer_approval": gentle.reviewer_approval,
                "hold": None,
            }
        )
        if reading.status == "HELD" and (gentle := shown.get(reading.reading_id)) is not None
        else reading
        for reading in data.readings
    )
    return corpus.model_copy(update={"readings": readings})


# A rule's evidence beside a gentler wording: JyotAI's own notes, in place of the author's, which
# speak of the wording that is held.  Their Hindi: ``localization.texts_notices``.
RULE_NOTES: Final[Mapping[str, str]] = {
    OWNER_APPROVED: (
        "The statement gives this verse's theme in gentler words. It was drafted by an AI agent "
        "from the verse, and JyotAI's owner approved it; Pandit Shastri's review is pending."
    ),
    OWNER_FINAL: (
        "The statement gives this verse's theme in gentler words. It was drafted by an AI agent "
        "from the verse, and JyotAI's owner approved it; it is not independently certified."
    ),
    "REVIEWER_APPROVED": (
        "The statement gives this verse's theme in gentler words. It was drafted by an AI agent "
        "from the verse, and Pandit Shastri approved it."
    ),
}


# --- the records' changes -------------------------------------------------------------------------


def _next(corpus: GentleCorpus, records: Sequence[GentleWording]) -> GentleCorpus:
    version = f"v{int(corpus.version.removeprefix('v')) + 1}"
    return GentleCorpus(version=version, records=tuple(records))


def approve_by_owner(
    corpus: GentleCorpus, approval: OwnerApproval
) -> tuple[GentleCorpus, list[str], list[str]]:
    """The owner's approval on every ``DRAFT`` that passes its guards in both languages; the ids
    approved, and the ones refused with why."""
    approved: list[str] = []
    refused: list[str] = []
    records = []
    for record in corpus.records:
        if record.status == "DRAFT":
            problem = problem_with(record) or (None if record.hindi else "no Hindi")
            if problem is not None:
                refused.append(f"{record.item_id}: {problem}")
            else:
                approved.append(record.item_id)
                record = record.model_copy(
                    update={"status": OWNER_APPROVED, "owner_approval": approval}
                )
        records.append(record)
    return (_next(corpus, records) if approved else corpus), approved, refused


def finalise_by_owner(corpus: GentleCorpus, approval: OwnerApproval) -> GentleCorpus:
    """NEXT-V142: the owner's approval made final on every wording that awaited a review."""
    records = [
        record.model_copy(update={"status": OWNER_FINAL, "owner_approval": approval})
        if record.status == OWNER_APPROVED
        else record
        for record in corpus.records
    ]
    return corpus if tuple(records) == corpus.records else _next(corpus, records)


def owner_final_on(corpus: GentleCorpus) -> date | None:
    """When the owner made his approval final, or None while a review is awaited."""
    dates = [r.owner_approval.approved_on for r in corpus.records if r.owner_approval is not None]
    final = any(record.status == OWNER_FINAL for record in corpus.records)
    return max(dates) if final and dates else None


_HEADING: Final = re.compile(r"^### G\d+\. .*?`(?P<item>[^`\s]+)`[ \t]*$", re.M)
_SECTION: Final = re.compile(r"^#{2,3} ", re.M)
_TICK: Final = re.compile(r"^- \[[xX]\] (?P<choice>Approve|Edit|Reject|Keep held)\b", re.M)
_SHOWN_ENGLISH: Final = re.compile(r"^Gentler wording \(English\): (?P<text>.+)$", re.M)
_NO_WORDING: Final = "none; the item stays held"
_EDITS: Final = {
    "english": re.compile(r"^Edit \(English\):(?P<text>(?:.|\n(?!\s*\n|Edit \(|#))*)", re.M),
    "hindi": re.compile(r"^Edit \(हिंदी\):(?P<text>(?:.|\n(?!\s*\n|Edit \(|#))*)", re.M),
}


@dataclass(frozen=True)
class Outcome:
    approved: tuple[str, ...]
    edited: tuple[str, ...]
    rejected: tuple[str, ...]
    refused: tuple[str, ...]
    unticked: tuple[str, ...]
    hindi_needed: tuple[str, ...]
    """Edited in English only: shown in English on a Hindi page until its Hindi is written."""


def _blocks(sheet: str) -> dict[str, str]:
    blocks: dict[str, str] = {}
    for match in _HEADING.finditer(sheet):
        rest = sheet[match.end() :]
        end = _SECTION.search(rest)
        blocks[match.group("item")] = rest[: end.start()] if end else rest
    return blocks


def _edit(block: str, language: str) -> str:
    found = _EDITS[language].search(block)
    return " ".join(found.group("text").split()) if found else ""


def apply_review(
    sheet: str, corpus: GentleCorpus, *, approved_on: date, channel: str
) -> tuple[GentleCorpus, Outcome]:
    """The record with the reviewer's ticks from ``sheet``: Approve and Edit make a wording
    "Reviewed by Pandit Shastri", Reject holds its item again.  For an item with no gentler wording,
    Edit gives his own and "Keep held" changes nothing.  A wording must pass every guard; an item
    needs exactly one tick, and its English in the sheet must be the record's."""
    if not channel.strip():
        raise ValueError("--channel: how the reviewer's verdicts reached engineering")
    blocks = _blocks(sheet)
    done: dict[str, list[str]] = {
        key: [] for key in ("approved", "edited", "rejected", "refused", "unticked", "hindi_needed")
    }
    records: list[GentleWording] = []
    for record in corpus.records:
        records.append(record)
        block = blocks.get(record.item_id)
        if block is None or record.status not in {*OPEN_FOR_REVIEW, OWNER_FINAL, "HELD"}:
            continue
        item = record.item_id
        choices = [match.group("choice") for match in _TICK.finditer(block)]
        if len(choices) != 1:
            done["unticked"].append(item)
            continue
        choice = choices[0]
        in_sheet = _SHOWN_ENGLISH.search(block)
        if in_sheet is None or in_sheet["text"].strip() != (record.english or _NO_WORDING):
            done["refused"].append(f"{item}: stale: the wording in the sheet is not the record's")
            continue
        if choice == "Keep held":
            continue
        if choice == "Reject":
            if record.status != "HELD":
                records[-1] = record.model_copy(update={"status": "REJECTED"})
                done["rejected"].append(item)
            continue
        english, hindi = record.english, record.hindi
        if choice == "Edit":
            new_english, new_hindi = _edit(block, "english"), _edit(block, "hindi")
            if not new_english and not new_hindi:
                done["refused"].append(f"{item}: Edit is ticked but no wording is written")
                continue
            # The Hindi of the draft does not say what a new English says.
            hindi = new_hindi or (None if new_english else hindi)
            english = new_english or english
        if english is None:
            done["refused"].append(f"{item}: the English wording is needed")
            continue
        problem = english_violation(item, record.kind, english) or (
            None if hindi is None else hindi_violation(hindi, english)
        )
        if problem is not None:
            done["refused"].append(f"{item}: {problem}")
            continue
        edited = choice == "Edit"
        records[-1] = record.model_copy(
            update={
                "english": english,
                "hindi": hindi,
                "status": "REVIEWER_APPROVED",
                "reviewer_approval": GentleApproval(
                    approved_on=approved_on, channel=channel.strip(), edited=edited
                ),
            }
        )
        done["edited" if edited else "approved"].append(item)
        if hindi is None:
            done["hindi_needed"].append(item)
    outcome = Outcome(**{key: tuple(value) for key, value in done.items()})
    changed = outcome.approved or outcome.edited or outcome.rejected
    return (_next(corpus, records) if changed else corpus), outcome


# --- the sheet ------------------------------------------------------------------------------------

_RULE: Final = "provisional.bphs.d1.house_lord"
OPEN_QUESTIONS: Final[tuple[tuple[str, str, tuple[str, ...]], ...]] = (
    (
        "Q3",
        "Wording for the held 2nd-lord verses (6th house: v.13; 12th house: v.18)",
        (f"{_RULE}.2.equals_6.wealth.v1", f"{_RULE}.2.equals_12.wealth.v1"),
    ),
    (
        "Q10",
        "Fifth lord in the 2nd or 8th (v.36), 5th (v.38), 6th or 12th (v.39): Children",
        tuple(f"{_RULE}.5.equals_{house}.children.v1" for house in (2, 8, 5, 6, 12)),
    ),
    (
        "Q14",
        "Fifth lord in the 5th (v.38), 9th or 10th (v.41): Education",
        tuple(f"{_RULE}.5.equals_{house}.education.v1" for house in (5, 9, 10)),
    ),
)
"""The final review pack's open questions of wording, and the items that answer each."""


def pack_line(item_id: str) -> str:
    """What a review pack says of a held item's gentler wording."""
    if (gentle := shown_wording(item_id)) is None:
        return ""
    return (
        "A gentler wording is shown in its place, labelled "
        f'"{reading_label(gentle.status)}": '
        "`docs/review/gentle-wording-sheet.md`."
    )


def question_line(question: str) -> str:
    """What the final review pack says beside one of its open questions of wording."""
    items = next((ids for asked, _, ids in OPEN_QUESTIONS if asked == question), ())
    if not items:
        return ""
    shown = sum(shown_wording(item) is not None for item in items)
    if shown and owner_final_on(active_gentle_wordings()) is not None:
        return (
            f"Since 2026-12-26: a gentler wording is shown for {shown} of these {len(items)} "
            "items. The owner's approval of it is final and no review is planned; "
            "`docs/review/gentle-wording-sheet.md` is kept as a record."
        )
    return (
        f"Since 2026-12-26: a gentler wording is shown for {shown} of these {len(items)} items; "
        "the others stay held. `docs/review/gentle-wording-sheet.md` has each, with boxes for your "
        "verdict; those verdicts answer this question."
        if shown
        else "Since 2026-12-26: no honest gentler wording was found, so these stay held. "
        "`docs/review/gentle-wording-sheet.md` says why, with room for a wording of yours."
    )


def _item(number: int, record: GentleWording) -> list[str]:
    held = originals()[record.item_id]
    never = record.held_by == "held_wording"
    lines = [
        f"### G{number}. {held.title} · `{record.item_id}`"
        if held.kind != "commentary"
        else f"### G{number}. Commentary: the 7th lord in the 12th house · `{record.item_id}`",
        "",
        f"Source: {held.reference}",
        "",
    ]
    if held.source_text:
        lines += [f"> {held.source_text}", ""]
    lines += [
        (
            "The verse, translated (held; the app has never shown a reading of it): "
            if never
            else "Original reading (held): "
        )
        + held.reading,
        "",
        f"Gentler wording (English): {record.english or _NO_WORDING}",
        "",
    ]
    if record.english is None:
        lines += [f"Why: {record.why_held}", ""]
    else:
        lines += [
            f"Gentler wording (हिंदी): {record.hindi or 'to be written'}",
            "",
            f"Keeps: {record.keeps}",
            "",
            f"Leaves out: {record.left_out}",
            "",
        ]
    if record.status == "REVIEWER_APPROVED" and record.reviewer_approval is not None:
        approval = record.reviewer_approval
        edited = ", with his edit" if approval.edited else ""
        return [
            *lines,
            f"Status: {REVIEWER_LABEL}, {approval.approved_on.isoformat()}{edited} "
            f"({approval.channel}).",
            "",
        ]
    if record.status == "REJECTED":
        return [*lines, "Status: rejected; the item is held.", ""]
    boxes = (
        ("Keep held", "Edit (your own wording, below)")
        if record.english is None
        else ("Approve", "Edit (your wording, below)", "Reject (the item is held again)")
    )
    return [
        *lines,
        *(f"- [ ] {box}" for box in boxes),
        "",
        "Edit (English):",
        "",
        "Edit (हिंदी):",
        "",
    ]


def render(corpus: GentleCorpus) -> str:
    """The reviewer's sheet as Markdown."""
    worded = [record for record in corpus.records if record.english is not None]
    held = [record for record in corpus.records if record.english is None]
    shown = sum(
        may_be_shown(record.status, record.reviewer_approval, record.owner_approval)
        for record in worded
    )
    number = {record.item_id: n for n, record in enumerate((*worded, *held), 1)}
    by_id = {record.item_id: record for record in corpus.records}
    closed = owner_final_on(corpus)
    lines = [
        "# Gentler wordings: sheet for Pandit Shastri",
        "",
        *(
            ()
            if closed is None
            else (
                f"**Kept as a record; nothing here waits for a tick.** On {closed.isoformat()} the "
                f"project owner (Atul) decided that his approval of the {shown} wordings is final "
                f'and that no review is planned. The app labels them "{OWNER_FINAL_LABEL}". Below '
                "is the sheet as it was prepared.",
                "",
            )
        ),
        "Generated by `cd apps/api && uv run python -m astrologer.knowledge.gentle_wordings "
        "--write ../../docs/review/gentle-wording-sheet.md` (NEXT-GENTLE-LIVE, 2026-12-26); "
        "printable copy `docs/review/gentle-wording-sheet.pdf` (`--pdf`).",
        "",
        f"JyotAI holds {len(corpus.records)} readings: 24 by the owner's fear rule (no reading may "
        "predict loss, illness, death, theft, danger, separation, harm to relatives, or whether or "
        "how many children) and 18 rules whose verse could not be shown as it stands. For "
        f"{len(worded)} of them this sheet has one gentler wording, in English and Hindi. For "
        f"{len(held)} no honest gentler wording was found, and they stay held.",
        "",
        f"- Wordings `{corpus.release_id}`: {shown} shown in the app since the owner's decision of "
        f'2026-12-26, labelled "{OWNER_APPROVED_LABEL}" until you decide.',
        "- They were drafted by an AI agent (Claude, in the engineering session) and passed every "
        "wording guard in both languages.",
        "- **What to check above all:** whether each still says honestly what the verse says. "
        'Where the verse gives an unwelcome result, the wording names the subject as "a theme to '
        'be mindful of"; that phrase is JyotAI\'s, not the verse\'s. "Leaves out" lists what the '
        "reader is not told beside that reading. The app says once, on its About page, that these "
        "wordings are gentler than the source and can leave out part of a verse.",
        "",
        "## How to review",
        "",
        "Tick exactly one box for each item:",
        "",
        f'- **Approve:** the wording is shown as "{REVIEWER_LABEL}" with the date.',
        "- **Edit:** write your wording after `Edit (English):`, `Edit (हिंदी):` or both. It is "
        "shown as reviewed once it passes the same guards. If you write only the English, its "
        "Hindi is written anew.",
        "- **Reject:** the wording is removed and the item is held again.",
        "",
        "Your verdict on a wording admits no rule. It decides only what the app shows.",
        "",
        f"## Part 1. Gentler wordings ({len(worded)})",
        "",
    ]
    for record in worded:
        lines += _item(number[record.item_id], record)
    lines += [f"## Part 2. No honest gentler wording: held ({len(held)})", ""]
    lines += [
        "The app shows nothing for these. If you see an honest wording, tick Edit and write it.",
        "",
    ]
    for record in held:
        lines += _item(number[record.item_id], record)
    lines += ["## Part 3. The three open questions of wording in the final review pack", ""]
    for question, title, items in OPEN_QUESTIONS:
        lines += [f"### {question}. {title}", ""]
        for item in items:
            record = by_id[item]
            answer = record.english or f"held. {record.why_held}"
            lines += [f"- G{number[item]}: {answer}"]
        lines += ["", "Your verdicts on these items answer the question.", ""]
    lines += [
        "## How your verdicts are recorded",
        "",
        "Engineering runs `--apply` on this sheet with the date you give. A wording that a guard "
        "refuses, or an item with no tick or two, changes nothing and is named.",
    ]
    return "\n".join(lines).rstrip() + "\n"


def print_pdf(markdown: str, *, desktop: Path = DESKTOP_PDF) -> int:
    """The sheet as a printable PDF (:data:`SHEET_PDF`) and its copy."""
    import shutil
    import subprocess

    from astrologer.knowledge.review_pack import (
        export_pdf,
        find_repository_root,
        markdown_to_html,
    )

    pdf_path = find_repository_root(Path.cwd()) / SHEET_PDF
    html_path = pdf_path.with_suffix(".html")
    html_path.write_text(
        markdown_to_html(markdown, "Gentler wordings: sheet for Pandit Shastri"), encoding="utf-8"
    )
    try:
        export_pdf(html_path, pdf_path)
    except (RuntimeError, subprocess.SubprocessError, OSError) as error:
        print(f"PDF export failed: {error}", file=sys.stderr)
        return 1
    finally:
        html_path.unlink(missing_ok=True)
    desktop.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(pdf_path, desktop)
    print(f"wrote {pdf_path} and {desktop}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="The gentler wordings and their review sheet.")
    parser.add_argument("--owner-approve", action="store_true", help="record the owner's decision")
    parser.add_argument("--owner-final", action="store_true", help="make his approval final")
    parser.add_argument("--apply", type=Path, help="record the reviewer's ticks of this sheet")
    parser.add_argument("--approved-on", type=date.fromisoformat)
    parser.add_argument("--channel", default="")
    parser.add_argument("--write", type=Path, help="render the sheet to this path")
    parser.add_argument("--pdf", action="store_true", help="also print the sheet to PDF")
    parser.add_argument("--desktop", type=Path, default=DESKTOP_PDF, help="the PDF's copy")
    parser.add_argument("--record", type=Path, default=RECORD, help="the record to read and write")
    args = parser.parse_args(argv)
    if (args.owner_approve or args.owner_final or args.apply) and (
        args.approved_on is None or not args.channel
    ):
        parser.error(
            "--owner-approve, --owner-final and --apply need --approved-on YYYY-MM-DD and --channel"
        )
    corpus = GentleCorpus.model_validate_json(args.record.read_text("utf-8"))
    failed = 0
    if args.owner_approve:
        approval = OwnerApproval(approved_on=args.approved_on, channel=args.channel)
        corpus, approved, refused = approve_by_owner(corpus, approval)
        print(json.dumps({"approved": approved, "refused": refused}, indent=2, ensure_ascii=False))
        write_corpus(corpus, args.record)
        failed = int(bool(refused))
    if args.owner_final:
        final = OwnerApproval(approved_on=args.approved_on, channel=args.channel)
        corpus = finalise_by_owner(corpus, final)
        write_corpus(corpus, args.record)
    if args.apply is not None:
        corpus, outcome = apply_review(
            args.apply.read_text("utf-8"),
            corpus,
            approved_on=args.approved_on,
            channel=args.channel,
        )
        print(json.dumps(outcome.__dict__, indent=2, ensure_ascii=False))
        write_corpus(corpus, args.record)
        failed = int(bool(outcome.refused))
    if args.write is not None:
        args.write.write_text(render(corpus), encoding="utf-8")
    if args.pdf:
        return print_pdf(render(corpus), desktop=args.desktop) or failed
    return failed


if __name__ == "__main__":
    sys.exit(main())
