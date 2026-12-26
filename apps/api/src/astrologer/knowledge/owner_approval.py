"""NEXT-V1-ENABLE-ALL: readings the owner approved for display while the expert's review is pending.

The owner (Atul) decided on 2026-12-23 that the drafts written after Pandit Shastri's general
approval of 2026-12-06 are shown by default: the readings of the matching, yoga, transit and
divisional-chart packs and the Hindi of the expert-held texts.  Each such record has the status
:data:`OWNER_APPROVED` and an :class:`OwnerApproval`; wherever it is shown it carries
:data:`OWNER_APPROVED_LABEL`.  **It is not a review**: nothing here is REVIEWED or
``REVIEWER_APPROVED``, every wording guard still applies to every text, and Pandit Shastri's
itemised verdicts are still recorded from the packs (approve, edit, hold or reject; a held or
rejected reading stops being shown).

``python -m astrologer.knowledge.owner_approval --approve --approved-on YYYY-MM-DD --channel TEXT``
records the owner's decision on every record that is still ``DRAFT``; a text its guard refuses is
left ``DRAFT`` and named.
"""

import argparse
import json
import sys
from collections.abc import Callable, Sequence
from datetime import date
from pathlib import Path
from typing import Any, Final, Literal

from pydantic import BaseModel, ConfigDict

from astrologer.knowledge.fear_sweep import HELD_BY, HELD_ON, HOLDS

OWNER_NAME: Final = "Project owner (Atul)"
OWNER_APPROVED: Final = "OWNER_APPROVED_REVIEW_PENDING"
OWNER_APPROVED_LABEL: Final[Literal["Owner-approved; Pandit Shastri's review pending"]] = (
    "Owner-approved; Pandit Shastri's review pending"
)
# NEXT-V142 (owner decision, 2026-12-26): the owner's approval is final; no review is planned.
OWNER_FINAL: Final = "OWNER_APPROVED_FINAL"
OWNER_FINAL_LABEL: Final[Literal["Owner-approved, not independently certified"]] = (
    "Owner-approved, not independently certified"
)
REVIEWER_LABEL: Final[Literal["Reviewed by Pandit Shastri"]] = "Reviewed by Pandit Shastri"
ReadingLabel = Literal[
    "Reviewed by Pandit Shastri",
    "Owner-approved; Pandit Shastri's review pending",
    "Owner-approved, not independently certified",
]
ReadingStatus = Literal[
    "DRAFT",
    "OWNER_APPROVED_REVIEW_PENDING",
    "OWNER_APPROVED_FINAL",
    "REVIEWER_APPROVED",
    "REJECTED",
    "HELD",
]
OPEN_FOR_REVIEW: Final = frozenset({"DRAFT", OWNER_APPROVED})
"""The statuses on which the reviewer's verdict is still open (his packs show the tick boxes)."""


class OwnerApproval(BaseModel):
    """The owner's decision to show a text before the expert's itemised review."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    approved_by: str = OWNER_NAME
    approved_on: date
    channel: str


class ReadingHold(BaseModel):
    """NEXT-V11-REVIEWED: why a reading is held although it was approved: the owner's standing
    fear rule (``knowledge.fear_sweep``)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    held_by: str
    held_on: date
    kind: str
    reason: str


def may_be_shown(status: str, reviewer_approval: object, owner_approval: object) -> bool:
    """Whether a reading may be shown: the reviewer approved it, or the owner did while the
    reviewer's verdict is open or for good.  A held or rejected reading never is."""
    if status == "REVIEWER_APPROVED":
        return reviewer_approval is not None
    return status in {OWNER_APPROVED, OWNER_FINAL} and owner_approval is not None


def reading_label(status: str) -> ReadingLabel:
    """The label a shown reading carries."""
    if status == "REVIEWER_APPROVED":
        return REVIEWER_LABEL
    return OWNER_FINAL_LABEL if status == OWNER_FINAL else OWNER_APPROVED_LABEL


def reviewed_on(status: str, approval: Any) -> str | None:
    """The date shown with a reviewed reading's label ("23 Dec 2026"), else None."""
    if status != "REVIEWER_APPROVED" or approval is None:
        return None
    return display_date(approval.approved_on)


def display_date(on: date) -> str:
    return f"{on.day} {on:%b %Y}"


def verdict_line(reading: Any) -> str:
    """A pack's status line for one reading: its status, the review's date and how it reached
    engineering, and why it is held."""
    parts = [f"Status: **{reading.status}**"]
    if (approval := reading.reviewer_approval) is not None:
        edited = ", edited" if approval.edited else ""
        parts.append(
            f"approved by {approval.reviewer}, {approval.approved_on.isoformat()}{edited} "
            f"({approval.channel})"
        )
    if (hold := reading.hold) is not None:
        parts.append(
            f"held from display by the owner's fear rule, {hold.held_on.isoformat()} "
            f"({hold.kind}): {hold.reason.rstrip('.')}"
        )
    line = "; ".join(parts) + "."
    if reading.hold is None:
        return line
    # NEXT-GENTLE-LIVE: the held reading may be shown in a gentler wording.
    from astrologer.knowledge.gentle_wordings import pack_line

    return " ".join(filter(None, (line, pack_line(reading.reading_id))))


def pack_state_line(corpus: Any) -> str:
    """What a pack says of its readings' state: how many are open, reviewed and held."""
    statuses = [reading.status for reading in corpus.readings]
    waiting = sum(status in OPEN_FOR_REVIEW for status in statuses)
    held = sum(reading.hold is not None for reading in corpus.readings)
    reviewed = statuses.count("REVIEWER_APPROVED")
    parts = []
    if reviewed or held:
        parts.append(
            f'{reviewed} you approved are shown with the label "{REVIEWER_LABEL}" and the date'
        )
    if held:
        parts.append(
            f"{held} are held from display by the owner's fear rule although approved (each says "
            "why, and whether a gentler wording is shown in its place)"
        )
    if waiting:
        parts.append(
            f'{waiting} are shown as "{OWNER_APPROVED_LABEL}" and need your verdict: approve, '
            "edit, hold or reject"
        )
    return "; ".join(parts) + "."


def approve_whole[C: BaseModel](corpus: C, approval: BaseModel) -> tuple[C, list[str], list[str]]:
    """``corpus`` with the reviewer's approval, given for the pack as a whole, on every reading
    whose verdict is open; one the owner's fear sweep holds keeps the approval and is ``HELD``.
    Returns the ids reviewed and the ids held."""
    data: Any = corpus
    reviewed: list[str] = []
    held: list[str] = []
    readings = []
    for reading in data.readings:
        if reading.status in OPEN_FOR_REVIEW:
            hold = HOLDS.get(reading.reading_id)
            (reviewed if hold is None else held).append(reading.reading_id)
            update: dict[str, Any] = {"status": "REVIEWER_APPROVED", "reviewer_approval": approval}
            if hold is not None:
                update["status"] = "HELD"
                update["hold"] = ReadingHold(
                    held_by=HELD_BY, held_on=HELD_ON, kind=hold.kind, reason=hold.why
                )
            reading = reading.model_copy(update=update)
        readings.append(reading)
    if not reviewed and not held:
        return corpus, reviewed, held
    version = f"v{int(data.version.removeprefix('v')) + 1}"
    changed = {"version": version, "readings": tuple(readings)}
    return corpus.model_copy(update=changed), reviewed, held


def status_counts(statuses: Sequence[str]) -> str:
    """A pack's line of counts."""
    return (
        f"{statuses.count(OWNER_APPROVED)} owner-approved with your review pending (shown), "
        f"{statuses.count('DRAFT')} DRAFT, {statuses.count('REVIEWER_APPROVED')} approved by you, "
        f"{statuses.count('HELD')} held, {statuses.count('REJECTED')} rejected"
    )


def approve_corpus[C: BaseModel](
    corpus: C, approval: OwnerApproval, violation: Callable[[str], str | None]
) -> tuple[C, list[str], list[str]]:
    """``corpus`` with the owner's approval on every ``DRAFT`` reading that passes its guard, the
    ids approved and the ones refused."""
    data: Any = corpus
    approved: list[str] = []
    refused: list[str] = []
    readings = []
    for reading in data.readings:
        if reading.status == "DRAFT":
            if (problem := violation(reading.text)) is not None:
                refused.append(f"{reading.reading_id}: {problem}")
            else:
                approved.append(reading.reading_id)
                reading = reading.model_copy(
                    update={"status": OWNER_APPROVED, "owner_approval": approval}
                )
        readings.append(reading)
    if not approved:
        return corpus, approved, refused
    version = f"v{int(data.version.removeprefix('v')) + 1}"
    update = {"version": version, "readings": tuple(readings)}
    return corpus.model_copy(update=update), approved, refused


def before_whole_approval[C: BaseModel](corpus: C) -> C:
    """``corpus`` as it was before the reviewer's approval of the pack as a whole and the fear
    sweep (NEXT-V11-REVIEWED): every such reading owner-approved, his review pending (the tests
    rebuild earlier answers)."""
    data: Any = corpus
    readings = tuple(
        reading.model_copy(
            update={"status": OWNER_APPROVED, "reviewer_approval": None, "hold": None}
        )
        if reading.owner_approval is not None and reading.status in {"REVIEWER_APPROVED", "HELD"}
        else reading
        for reading in data.readings
    )
    return corpus.model_copy(update={"version": "v2", "readings": readings})


def before_owner_approval[C: BaseModel](corpus: C) -> C:
    """``corpus`` as it was before the owner's approval: every such reading ``DRAFT`` (the owner's
    sheet lists the fixed texts without readings; the tests rebuild earlier answers)."""
    data: Any = before_whole_approval(corpus)
    readings = tuple(
        reading.model_copy(update={"status": "DRAFT", "owner_approval": None})
        if reading.status == OWNER_APPROVED
        else reading
        for reading in data.readings
    )
    return corpus.model_copy(update={"readings": readings})


def main(argv: Sequence[str] | None = None) -> int:
    from astrologer.composition.matching_guard import matching_reading_violation
    from astrologer.composition.transit_guard import transit_reading_violation
    from astrologer.composition.varga_guard import varga_reading_violation
    from astrologer.composition.yoga_guard import reading_violation
    from astrologer.knowledge import (
        hindi_expert_texts,
        matching_interpretation,
        transit_interpretation,
        varga_interpretation,
        yoga_interpretation,
    )

    parser = argparse.ArgumentParser(description="Record the owner's approval of the drafts.")
    parser.add_argument("--approve", action="store_true", required=True)
    parser.add_argument("--approved-on", type=date.fromisoformat, required=True)
    parser.add_argument("--channel", required=True)
    args = parser.parse_args(argv)
    approval = OwnerApproval(approved_on=args.approved_on, channel=args.channel)
    data = Path(__file__).parent / "data"
    corpora: tuple[tuple[str, BaseModel, Callable[[str], str | None]], ...] = (
        (
            matching_interpretation.CORPUS_FILE,
            matching_interpretation.active_matching_interpretation(),
            matching_reading_violation,
        ),
        (
            yoga_interpretation.CORPUS_FILE,
            yoga_interpretation.active_yoga_interpretation(),
            reading_violation,
        ),
        (
            transit_interpretation.CORPUS_FILE,
            transit_interpretation.active_transit_interpretation(),
            transit_reading_violation,
        ),
        (
            varga_interpretation.CORPUS_FILE,
            varga_interpretation.active_varga_interpretation(),
            varga_reading_violation,
        ),
    )
    outcome: dict[str, Any] = {}
    for name, corpus, violation in corpora:
        updated, approved, refused = approve_corpus(corpus, approval, violation)
        if approved:
            text = json.dumps(updated.model_dump(mode="json"), indent=2, ensure_ascii=False)
            (data / name).write_text(text + "\n")
        outcome[name] = {"approved": len(approved), "refused": refused}
    hindi, approved, refused = hindi_expert_texts.approve_by_owner(
        hindi_expert_texts.load_corpus(), approval
    )
    if approved:
        hindi_expert_texts.write_corpus(hindi)
    outcome[hindi_expert_texts.RECORD.name] = {"approved": len(approved), "refused": refused}
    print(json.dumps(outcome, ensure_ascii=False, indent=2))
    return 1 if any(item["refused"] for item in outcome.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
