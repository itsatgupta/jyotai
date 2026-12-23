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

OWNER_NAME: Final = "Project owner (Atul)"
OWNER_APPROVED: Final = "OWNER_APPROVED_REVIEW_PENDING"
OWNER_APPROVED_LABEL: Final = "Owner-approved; Pandit Shastri's review pending"
REVIEWER_LABEL: Final = "Reviewed by Pandit Shastri"
ReadingStatus = Literal[
    "DRAFT", "OWNER_APPROVED_REVIEW_PENDING", "REVIEWER_APPROVED", "REJECTED", "HELD"
]
OPEN_FOR_REVIEW: Final = frozenset({"DRAFT", OWNER_APPROVED})
"""The statuses on which the reviewer's verdict is still open (his packs show the tick boxes)."""


class OwnerApproval(BaseModel):
    """The owner's decision to show a text before the expert's itemised review."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    approved_by: str = OWNER_NAME
    approved_on: date
    channel: str


def may_be_shown(status: str, reviewer_approval: object, owner_approval: object) -> bool:
    """Whether a reading may be shown: the reviewer approved it, or the owner did while the
    reviewer's verdict is open.  A held or rejected reading never is."""
    if status == "REVIEWER_APPROVED":
        return reviewer_approval is not None
    return status == OWNER_APPROVED and owner_approval is not None


def reading_label(status: str) -> str:
    """The label a shown reading carries."""
    return REVIEWER_LABEL if status == "REVIEWER_APPROVED" else OWNER_APPROVED_LABEL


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


def before_owner_approval[C: BaseModel](corpus: C) -> C:
    """``corpus`` as it was before the owner's approval: every such reading ``DRAFT`` (the owner's
    sheet lists the fixed texts without readings; the tests rebuild earlier answers)."""
    data: Any = corpus
    readings = tuple(
        reading.model_copy(update={"status": "DRAFT", "owner_approval": None})
        if reading.status == OWNER_APPROVED
        else reading
        for reading in data.readings
    )
    return corpus.model_copy(update={"readings": readings})


def main(argv: Sequence[str] | None = None) -> int:
    from astrologer.composition.matching_guard import matching_wording_violation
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
            matching_wording_violation,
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
