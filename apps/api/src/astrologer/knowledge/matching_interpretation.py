"""NEXT-MATCHING-01: readings of the kootas and of the total.

Nine neutral descriptions, written by Claude Opus 5.5 in the engineering session (no API call): one
per koota, saying what the published source says the koota is traditionally read to show (or that
it says nothing), and one on how the total is traditionally read.  Each cites the page it rests on,
with the page's own words quoted.  They are **new content**, outside Pandit Shastri's general
approval of the earlier review packs until he approves each (``REVIEWER_APPROVED``) through
``docs/review/matching-review-pack.md`` (``python -m astrologer.knowledge.matching_review_pack
--apply SHEET --approved-on YYYY-MM-DD``).
Since NEXT-V1-ENABLE-ALL they are shown on the owner's approval of 2026-12-23 with his review
pending (``knowledge.owner_approval``); only his verdict makes one reviewed.

Every draft passes the matching wording guard (no verdict, advice, ranking, threshold, dosha, remedy
or fear word) and the existing guards, so an approved reading can never say what the guard bars.
"""

import json
from datetime import date
from importlib import resources
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from astrologer.knowledge.owner_approval import (
    OwnerApproval,
    ReadingHold,
    ReadingStatus,
    may_be_shown,
)

CORPUS_FILE: Final = "jyotish-matching-interpretation.json"
CORPUS_ID: Final = "jyotish.matching.interpretation"


class ReadingSource(BaseModel):
    model_config = ConfigDict(frozen=True)

    source_id: str
    url: str
    quote: str = Field(description="The page's own words, verbatim, or 'not stated'.")


class DraftedBy(BaseModel):
    model_config = ConfigDict(frozen=True)

    model_id: str
    prompt_version: str
    drafted_on: date


class ReviewerApproval(BaseModel):
    model_config = ConfigDict(frozen=True)

    reviewer: str
    approved_on: date
    edited: bool = False
    channel: str


class MatchingReading(BaseModel):
    """One reading: a koota's (``koota`` set) or the total's (``koota`` None)."""

    model_config = ConfigDict(frozen=True)

    reading_id: str
    version: str
    koota: str | None
    text: str
    sources: tuple[ReadingSource, ...]
    status: ReadingStatus
    drafted_by: DraftedBy
    reviewer_approval: ReviewerApproval | None = None
    owner_approval: OwnerApproval | None = None
    hold: ReadingHold | None = None
    note_for_reviewer: str = ""


class MatchingInterpretationCorpus(BaseModel):
    model_config = ConfigDict(frozen=True)

    corpus_id: Literal["jyotish.matching.interpretation"] = CORPUS_ID
    version: str
    scope: str
    readings: tuple[MatchingReading, ...]

    @property
    def release_id(self) -> str:
        return f"{self.corpus_id}@{self.version}"

    def approved(self) -> tuple[MatchingReading, ...]:
        """The readings the expert reviewer approved item by item."""
        return tuple(
            reading
            for reading in self.readings
            if reading.status == "REVIEWER_APPROVED" and reading.reviewer_approval is not None
        )

    def shown(self) -> tuple[MatchingReading, ...]:
        """The readings that may be shown: those the expert reviewer approved, and those the
        owner approved while his review is pending (``knowledge.owner_approval``)."""
        return tuple(
            reading
            for reading in self.readings
            if may_be_shown(reading.status, reading.reviewer_approval, reading.owner_approval)
        )


def active_matching_interpretation() -> MatchingInterpretationCorpus:
    """The packaged corpus."""
    text = resources.files("astrologer.knowledge.data").joinpath(CORPUS_FILE).read_text("utf-8")
    return MatchingInterpretationCorpus.model_validate(json.loads(text))
