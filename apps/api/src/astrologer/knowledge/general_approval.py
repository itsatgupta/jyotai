"""NEXT-GENERAL-APPROVAL: the reviewer's general approval of the review packs, item by item.

Owner's record (Atul, 2026-12-11; the written confirmation is kept by the owner): Pandit Shastri's
general approval covers **all content in the review packs**, not only the 35 commentaries
(``knowledge.commentary``, recorded 2026-12-06).  This register lists what it covers, one entry
per item, each bound to the item's exact content by a SHA-256:

* every provisional rule whose wording is shown and every provisional signification of
  ``research/final-review/review-pack.md``;
* the Career timing readings of ``docs/review/sitting-2-pack.md`` whose wording is shown
  (``knowledge.career_timing_readings``).  The project owner set P1, P3, P4 and P6 back to held on
  2026-12-11 (register v2: P2 and P5 only) and, on 2026-12-12 (NEXT-PANEL-FIX, register v3), showed
  them again: all seven are covered, by v1's entries, and the owner and the reviewer check P1, P3,
  P4 and P6 after launch.

An entry's status is ``REVIEWER_GENERAL_APPROVAL``: the item is shown by default, labelled
:data:`GENERAL_APPROVAL_LABEL`.  **Nothing becomes REVIEWED**: the item keeps its PROVISIONAL
record, stays out of every reviewed corpus, claim ledger and reviewed sentence, and its itemised
review after launch either promotes it (``provisional.promote_to_reviewed``, the reviewer's own
record) or removes it.  An item with no entry, or whose content changed after the entry was
recorded, is DRAFT: shown only with "Show provisional interpretations (beta)".

**Not covered** (owner rule, unchanged): an item whose wording is held is never recorded
(:func:`record` refuses it), whatever the hold's reason; nor is a statement that fails any wording
guard.  The children hard guards, the health and distress replies and every guard are unchanged:
an item covered here still passes them again each time it is shown.

**X18** (the lordship principle) has the reviewer's own itemised verdicts (Sitting 1 item 27,
Sitting 2 items 10, 17 and 30) and is already shown with the label they give it.  The general
approval takes nothing from that, so X18 has no entry here.

Usage (from ``apps/api``)::

    uv run python -m astrologer.knowledge.general_approval --approved-on YYYY-MM-DD \\
        --channel "<how the decision reached engineering>"
"""

import argparse
import hashlib
import json
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from functools import cache
from importlib import resources
from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from astrologer.composition.models import GENERAL_APPROVAL_LABEL as GENERAL_APPROVAL_LABEL
from astrologer.knowledge.career_timing_readings import (
    ACTIVE_CAREER_TIMING_READINGS,
    CareerTimingReading,
    CareerTimingReadingCorpus,
)
from astrologer.knowledge.fear_sweep import is_held
from astrologer.knowledge.models import ReviewCategory, ReviewRecord, ReviewStatus
from astrologer.knowledge.owner_approval import display_date
from astrologer.knowledge.provisional import ProvisionalCorpus, ProvisionalRule
from astrologer.knowledge.provisional_pack_v7 import ACTIVE_PROVISIONAL_CORPUS
from astrologer.knowledge.provisional_signification import (
    ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS,
    ProvisionalSignification,
    ProvisionalSignificationCorpus,
)
from astrologer.knowledge.reviewer_guard import ai_review_violation
from astrologer.knowledge.wording_checks import strict_statement_violation

REGISTER_FILE: Final = "jyotish-general-approval.json"
SCOPE: Final = (
    "General approval of all content in the review packs for launch; itemised review after "
    "launch. It shows each covered item by default under the general-approval label. It makes "
    "nothing reviewed. It does not cover anything held for fear-based, fatalistic, childlessness "
    "or child-sex wording, and it changes no guard. The Career timing readings P1, P3, P4 and P6, "
    "held by the project owner from 2026-12-11, are covered again by the owner's decision of "
    "2026-12-12; the owner and the reviewer check them first after launch."
)
ItemKind = Literal["rule", "signification", "timing"]
ApprovalStatus = Literal["DRAFT", "REVIEWER_GENERAL_APPROVAL", "REVIEWER_APPROVED", "HELD"]
Item = ProvisionalRule | ProvisionalSignification | CareerTimingReading


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


def item_identity(item: Item) -> tuple[ItemKind, str, str]:
    """The item's kind, id and version."""
    if isinstance(item, ProvisionalRule):
        return "rule", item.rule_id, item.rule.rule_version
    if isinstance(item, ProvisionalSignification):
        return "signification", item.term_id, item.term_version
    return "timing", item.reading_id, item.reading_version


def item_domains(item: Item) -> tuple[str, ...]:
    if isinstance(item, ProvisionalRule):
        return (item.domain.value,)
    if isinstance(item, ProvisionalSignification):
        return tuple(tag.domain.value for tag in item.tags)
    return ("career",)


def content_sha256(item: Item) -> str:
    """The binding: the whole record (condition, statement, translation, justification)."""
    payload = json.dumps(item.model_dump(mode="json"), sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def wording_held(item: Item) -> bool:
    """True for a rule or a timing reading whose wording is held: no approval covers it."""
    return isinstance(item, ProvisionalRule | CareerTimingReading) and item.wording == "held"


def uncovered_reason(item: Item) -> str | None:
    """Why the general approval cannot cover ``item``, or None when it can."""
    if isinstance(item, ProvisionalRule | CareerTimingReading) and item.wording == "held":
        return f"wording_held: {item.held_reason}"
    return strict_statement_violation(item.statement)


class GeneralApproval(_Frozen):
    """The decision as the owner relayed it.  Like every review record it may not name or cite an
    AI agent or a pre-review (``reviewer_guard``); its review record is PROVISIONAL."""

    reviewer: Literal["Pandit Shastri"] = "Pandit Shastri"
    qualification: Literal["Acharya"] = "Acharya"
    approved_on: date
    channel: str = Field(min_length=3, max_length=400)
    scope: str = Field(default=SCOPE, min_length=3, max_length=1000)

    @model_validator(mode="after")
    def _a_human_decision(self) -> "GeneralApproval":
        if (problem := ai_review_violation(self.review_record())) is not None:
            raise ValueError(problem)
        return self

    def review_record(self) -> ReviewRecord:
        return ReviewRecord(
            category=ReviewCategory.INTERPRETATION_REVIEW,
            status=ReviewStatus.PROVISIONAL,
            reviewer=f"{self.reviewer}, {self.qualification}",
            reviewed_at=datetime(
                self.approved_on.year, self.approved_on.month, self.approved_on.day, tzinfo=UTC
            ),
            notes=f"{self.channel} {self.scope}",
        )


class ItemReview(_Frozen):
    """NEXT-V11-REVIEWED: the reviewer's approval of the items with the status
    ``REVIEWER_APPROVED``: the date, how it reached engineering and what it covers.  Like every
    review record it may not name or cite an AI agent or a pre-review."""

    reviewer: Literal["Pandit Shastri"] = "Pandit Shastri"
    qualification: Literal["Acharya"] = "Acharya"
    approved_on: date
    channel: str = Field(min_length=3, max_length=400)
    scope: str = Field(min_length=3, max_length=1000)

    @model_validator(mode="after")
    def _a_human_review(self) -> "ItemReview":
        record = ReviewRecord(
            category=ReviewCategory.INTERPRETATION_REVIEW,
            status=ReviewStatus.REVIEWED,
            reviewer=f"{self.reviewer}, {self.qualification}",
            reviewed_at=datetime(
                self.approved_on.year, self.approved_on.month, self.approved_on.day, tzinfo=UTC
            ),
            notes=f"{self.channel} {self.scope}",
        )
        if (problem := ai_review_violation(record)) is not None:
            raise ValueError(problem)
        return self


class ApprovedItem(_Frozen):
    kind: ItemKind
    item_id: str = Field(min_length=1, max_length=128)
    item_version: str = Field(min_length=1, max_length=32)
    domains: tuple[str, ...] = Field(min_length=1)
    content_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    status: Literal["REVIEWER_GENERAL_APPROVAL", "REVIEWER_APPROVED"] = "REVIEWER_GENERAL_APPROVAL"
    review: ItemReview | None = Field(default=None, exclude_if=lambda value: value is None)
    """NEXT-V124: the item's own review, where it is not the register's (P1 and P6)."""

    @model_validator(mode="after")
    def _only_a_reviewed_item_has_a_review(self) -> "ApprovedItem":
        if self.review is not None and self.status != "REVIEWER_APPROVED":
            raise ValueError("only a reviewed item carries a review")
        return self


class GeneralApprovalRegister(_Frozen):
    register_id: Literal["jyotish.general-approval"] = "jyotish.general-approval"
    version: str = Field(pattern=r"^v\d+$")
    approval: GeneralApproval | None = None
    review: ItemReview | None = None
    items: tuple[ApprovedItem, ...] = ()

    @model_validator(mode="after")
    def _is_consistent(self) -> "GeneralApprovalRegister":
        ids = [item.item_id for item in self.items]
        if len(ids) != len(set(ids)):
            raise ValueError("one general-approval entry per item")
        if self.items and self.approval is None:
            raise ValueError("a register with items carries the approval")
        reviewed = any(item.status == "REVIEWER_APPROVED" for item in self.items)
        if reviewed != (self.review is not None):
            raise ValueError("a register with reviewed items (and only one) carries the review")
        return self

    @property
    def release_id(self) -> str:
        return f"{self.register_id}@{self.version}"

    def status(self, item: Item) -> ApprovalStatus:
        """The entry's status (``REVIEWER_APPROVED``, or ``REVIEWER_GENERAL_APPROVAL``) when it
        covers exactly this content and its wording is shown; ``HELD`` for an item the owner's fear
        sweep holds, approved or not (never shown); otherwise ``DRAFT`` (the beta toggle only)."""
        kind, item_id, version = item_identity(item)
        if is_held(item_id):
            return "HELD"
        entry = next((entry for entry in self.items if entry.item_id == item_id), None)
        if (
            entry is None
            or entry.kind != kind
            or entry.item_version != version
            or entry.content_sha256 != content_sha256(item)
            or wording_held(item)
        ):
            return "DRAFT"
        return entry.status

    def review_of(self, item: Item) -> ItemReview | None:
        """The review of a ``REVIEWER_APPROVED`` item: its own, or the register's; else None."""
        if self.status(item) != "REVIEWER_APPROVED":
            return None
        item_id = item_identity(item)[1]
        own = next((entry.review for entry in self.items if entry.item_id == item_id), None)
        return own or self.review

    def reviewed_on(self, item: Item) -> str | None:
        """The date shown with a reviewed item's label, else None."""
        review = self.review_of(item)
        return None if review is None else display_date(review.approved_on)


NO_GENERAL_APPROVAL: Final = GeneralApprovalRegister(version="v0")
"""No item covered: every provisional item is DRAFT (the state before 2026-12-11)."""


@dataclass(frozen=True)
class RecordOutcome:
    recorded: tuple[str, ...]
    not_covered: tuple[tuple[str, str], ...]


def review_pack_items(
    rules: ProvisionalCorpus = ACTIVE_PROVISIONAL_CORPUS,
    significations: ProvisionalSignificationCorpus = ACTIVE_PROVISIONAL_SIGNIFICATION_CORPUS,
    timing: CareerTimingReadingCorpus = ACTIVE_CAREER_TIMING_READINGS,
) -> tuple[Item, ...]:
    """Every provisional item of the review packs, held ones included."""
    return (*rules.rules, *significations.terms, *timing.readings)


def record(
    items: Sequence[Item], *, approved_on: date, channel: str, version: str = "v1"
) -> tuple[GeneralApprovalRegister, RecordOutcome]:
    """The register for ``items``: every item the approval can cover, and why each other is not."""
    covered: list[ApprovedItem] = []
    refused: list[tuple[str, str]] = []
    for item in items:
        kind, item_id, item_version = item_identity(item)
        if (reason := uncovered_reason(item)) is not None:
            refused.append((item_id, reason))
            continue
        covered.append(
            ApprovedItem(
                kind=kind,
                item_id=item_id,
                item_version=item_version,
                domains=item_domains(item),
                content_sha256=content_sha256(item),
            )
        )
    register = GeneralApprovalRegister(
        version=version,
        approval=GeneralApproval(approved_on=approved_on, channel=channel),
        items=tuple(covered),
    )
    return register, RecordOutcome(tuple(entry.item_id for entry in covered), tuple(refused))


@cache
def active_general_approvals() -> GeneralApprovalRegister:
    """The packaged register (loaded once)."""
    text = resources.files("astrologer.knowledge.data").joinpath(REGISTER_FILE).read_text("utf-8")
    return GeneralApprovalRegister.model_validate(json.loads(text))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Record the reviewer's general approval.")
    parser.add_argument("--approved-on", type=date.fromisoformat, required=True)
    parser.add_argument("--channel", required=True, help="how the decision reached engineering")
    parser.add_argument("--register-version", default="v1")
    parser.add_argument(
        "--output", type=Path, default=Path(__file__).parent / "data" / REGISTER_FILE
    )
    args = parser.parse_args(argv)
    register, outcome = record(
        review_pack_items(),
        approved_on=args.approved_on,
        channel=args.channel,
        version=args.register_version,
    )
    args.output.write_text(
        json.dumps(register.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(outcome.__dict__, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
