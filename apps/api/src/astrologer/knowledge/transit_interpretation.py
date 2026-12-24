"""NEXT-TRANSITS-01: the sources and the readings of transits (gochara).

**Sources.** :data:`TRANSIT_SOURCES` quotes Mantreswara's Phaladeepika, chapter 26 (Gocharaphala,
"Transits of Planets"), in V. Subrahmanya Sastri's translation on wisdomlib, whose OCR the site
marks as not proofread: from where transits are counted (sloka 1), the houses each planet's
transit is read in (sloka 2), Jupiter's results (slokas 18-20), Saturn's (slokas 22-23), vedha
(slokas 5 and 7) and the general sloka 33.  Each quote is at most 125 characters, copied as printed
by a fetch agent on 2026-12-20 (OCR marks kept); every reading also carries the words of its own
place in the verse (``verse_quote``).

**Readings.** Twenty-four neutral descriptions, one for Saturn and one for Jupiter in each sign
counted from the Moon, written by Claude Opus 5.5 in the engineering session (no API call).  Each
says what the verse links that transit with.  Where the verse's result for a place is about
illness, death, loss or other fear-based matters, the reading names only the area it concerns and
does not restate it; what is left out is recorded (``left_out``) and shown in the review pack.
Pandit Shastri reviews each through ``docs/review/transit-review-pack.md``
(``python -m astrologer.knowledge.transit_review_pack --apply SHEET --approved-on YYYY-MM-DD``);
since NEXT-V1-ENABLE-ALL they are shown on the owner's approval of 2026-12-23 with his review
pending (``knowledge.owner_approval``); only his verdict makes one reviewed.  Readings of the other
planets' transits are not drafted.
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

CORPUS_FILE: Final = "jyotish-transit-interpretation.json"
CORPUS_ID: Final = "jyotish.transit.interpretation"
TransitReadingBody = Literal["saturn", "jupiter"]

PHALADEEPIKA: Final = "Phaladeepika of Mantreswara, V. Subrahmanya Sastri's translation (wisdomlib)"
PHALADEEPIKA_CH26: Final = (
    "https://www.wisdomlib.org/hinduism/book/phaladeepika-by-mantreswara-text-and-translation/"
    "d/doc1621598.html"
)


class TransitSource(BaseModel):
    """One cited passage: where it is, and its own words as printed."""

    model_config = ConfigDict(frozen=True)

    source_id: str
    work: str
    locator: str
    quote: str
    url: str | None = None
    cite: str = Field(description="The short citation shown beside a reading.")
    note: str = ""


def _source(source_id: str, locator: str, quote: str, cite: str, note: str = "") -> TransitSource:
    return TransitSource(
        source_id=source_id,
        work=PHALADEEPIKA,
        locator=locator,
        quote=quote,
        url=PHALADEEPIKA_CH26,
        cite=cite,
        note=note,
    )


TRANSIT_SOURCES: Final[dict[str, TransitSource]] = {
    source.source_id: source
    for source in (
        _source(
            "phaladeepika.26.1",
            "Chapter 26 (Transits of Planets), sloka 1; page 321",
            "One ought therefore to calculate and predict from the Moon's place",
            "Phaladeepika 26.1",
            "Transits are counted from the Moon's sign (the Janma Rasi).",
        ),
        _source(
            "phaladeepika.26.2",
            "Chapter 26, sloka 2; page 321",
            "Mars and Saturn in the 6 th and 3 rd ... Jupiter in the 7 th, 9 th, 2 nd and 5 th ... "
            "all planets in the 11 th",
            "Phaladeepika 26.2",
            "The places from the Moon in which each planet's transit is read as giving its "
            "desired results.",
        ),
        _source(
            "phaladeepika.26.5",
            "Chapter 26, sloka 5 (vedha for Saturn); page 322",
            "The same remark applies to Saturn, but in this case the effect will not be marred if "
            "the Sun should transit at the time",
            "Phaladeepika 26.5",
            "Vedha (obstruction) by a planet in a corresponding place; JyotAI does not check it.",
        ),
        _source(
            "phaladeepika.26.7",
            "Chapter 26, sloka 7 (vedha for Jupiter); page 323",
            "During his transit in the 2 nd 11 th, 9 th, 5 th and 7 th, Jupiter is good if the "
            "corresponding (Vedha) places, viz., 12 th",
            "Phaladeepika 26.7",
            "Vedha (obstruction) by a planet in a corresponding place; JyotAI does not check it.",
        ),
        _source(
            "phaladeepika.26.18-20",
            "Chapter 26, slokas 18-20 (Jupiter's transit from the Moon); pages 328-329",
            "During Jupiter's transit through the Janma Rasi, the person concerned may have to "
            "leave his country, incur heavy",
            "Phaladeepika 26.18-20",
        ),
        _source(
            "phaladeepika.26.22-23",
            "Chapter 26, slokas 22-23 (Saturn's transit from the Moon); page 330",
            "During Saturn's transit through the Janmarasi, the native will suffer from disease; "
            "he will perform funeral rites;",
            "Phaladeepika 26.22-23",
        ),
        _source(
            "phaladeepika.26.33",
            "Chapter 26, sloka 33; page 335",
            "Saturn, the Sun, Mars and Jupiter when they transit the 12 th, 8 th or the 1 st, "
            "(counted from the Moon's place)",
            "Phaladeepika 26.33",
            "A general sloka on the 12th, 8th and 1st from the Moon; its result is fear-based and "
            "is not shown or restated.",
        ),
    )
}
SOURCE_NOTE: Final = (
    "wisdomlib marks every page of this chapter 'has not been proofread'; the quotes keep its OCR "
    "spacing ('7 th'). Page numbers are wisdomlib's page markers."
)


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


class TransitReading(BaseModel):
    """One reading of Saturn's or Jupiter's transit through one sign counted from the Moon."""

    model_config = ConfigDict(frozen=True)

    reading_id: str
    version: str
    body: TransitReadingBody
    house_from_moon: int = Field(ge=1, le=12)
    text: str
    source_ids: tuple[str, ...]
    sloka: str
    verse_quote: str
    left_out: str = ""
    status: ReadingStatus
    drafted_by: DraftedBy
    reviewer_approval: ReviewerApproval | None = None
    owner_approval: OwnerApproval | None = None
    hold: ReadingHold | None = None
    note_for_reviewer: str = ""


class TransitInterpretationCorpus(BaseModel):
    model_config = ConfigDict(frozen=True)

    corpus_id: Literal["jyotish.transit.interpretation"] = CORPUS_ID
    version: str
    scope: str
    readings: tuple[TransitReading, ...]

    @property
    def release_id(self) -> str:
        return f"{self.corpus_id}@{self.version}"

    def approved(self) -> dict[tuple[str, int], TransitReading]:
        """The readings the expert reviewer approved item by item."""
        return {
            (reading.body, reading.house_from_moon): reading
            for reading in self.readings
            if reading.status == "REVIEWER_APPROVED" and reading.reviewer_approval is not None
        }

    def shown(self) -> dict[tuple[str, int], TransitReading]:
        """The readings that may be shown: those the expert reviewer approved, and those the
        owner approved while his review is pending (``knowledge.owner_approval``)."""
        return {
            (reading.body, reading.house_from_moon): reading
            for reading in self.readings
            if may_be_shown(reading.status, reading.reviewer_approval, reading.owner_approval)
        }


def active_transit_interpretation() -> TransitInterpretationCorpus:
    """The packaged corpus."""
    text = resources.files("astrologer.knowledge.data").joinpath(CORPUS_FILE).read_text("utf-8")
    return TransitInterpretationCorpus.model_validate(json.loads(text))
