"""NEXT-TRANSITS-01: the response models of "Transits now" (``POST /api/v1/transits``)."""

from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from astrologer.astrology.gochara import GOCHARA_VERSION
from astrologer.localization.models import Localization, localization_field

TRANSITS_RESPONSE_VERSION: Final = "transits-response-v1"
TRANSITS_PANEL_VERSION: Final = "transits-panel-v1"
TRANSITS_PANEL_LABEL: Final = (
    "Prepared by JyotAI from the transits above with fixed texts, without AI; the calculated "
    "facts are the source of truth."
)


class TransitShown(BaseModel):
    """One planet's transit, worded as calculated facts."""

    model_config = ConfigDict(frozen=True)

    body: str
    name: str
    sign: str
    degree_in_sign_dms: str
    nakshatra: str
    pada: int
    retrograde: bool
    house_from_lagna: int
    house_from_moon: int
    entered_on: str
    entered_from: str
    entered_at_utc: str
    leaves_on: str
    leaves_for: str
    leaves_at_utc: str
    line: str
    # Saturn and Jupiter only: "Saturn is moving through the 12th sign from your Moon, ..."
    moon_line: str | None = Field(default=None, exclude_if=lambda value: value is None)


class TransitParagraph(BaseModel):
    model_config = ConfigDict(frozen=True)

    topic: Literal["basis", "sign", "reading", "dates", "nodes", "pending"]
    text: str
    heading: str | None = None
    # A reading's label (topic "reading"); left out of every other paragraph.
    label: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # NEXT-V11-REVIEWED: the date of the expert's review, shown with the label ("23 Dec 2026").
    reviewed_on: str | None = Field(default=None, exclude_if=lambda value: value is None)


class TransitsPanel(BaseModel):
    """The "In plain words" walkthrough: how each transit house is counted (fixed texts)."""

    model_config = ConfigDict(frozen=True)

    template_version: Literal["transits-panel-v1"] = TRANSITS_PANEL_VERSION
    label: str = TRANSITS_PANEL_LABEL
    model_id: Literal["none"] = "none"
    paragraphs: tuple[TransitParagraph, ...]


class ShownTransitReading(BaseModel):
    """A reading that may be shown (``knowledge.owner_approval``), word for word with its label."""

    model_config = ConfigDict(frozen=True)

    reading_id: str
    body: str
    house_from_moon: int
    text: str
    label: str
    # NEXT-V11-REVIEWED: the date of the expert's review, shown with the label ("23 Dec 2026").
    reviewed_on: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # NEXT-GENTLE-LIVE: the release of a gentler wording shown in place of a held one.
    wording_release: str | None = Field(default=None, exclude_if=lambda value: value is None)
    source_ids: tuple[str, ...]


class TransitsResponse(BaseModel):
    """What "Transits now" shows for one date."""

    model_config = ConfigDict(frozen=True)

    # NEXT-HINDI-01: only a Hindi response carries it (every English one is unchanged).
    localization: Localization | None = localization_field()
    response_version: Literal["transits-response-v1"] = TRANSITS_RESPONSE_VERSION
    calculation_version: Literal["gochara-v1"] = GOCHARA_VERSION
    instant_utc: str
    date_label: str
    requested_date: str | None = None
    timezone: str
    natal_lagna_sign: str
    natal_moon_sign: str
    # NEXT-V180: "In short", two to four plain sentences above the section.
    in_short: tuple[str, ...] = Field(default=(), exclude_if=lambda value: not value)
    lead: str
    highlighted: tuple[TransitShown, ...]
    planets: tuple[TransitShown, ...]
    notes: tuple[str, ...]
    plain_words: TransitsPanel | None = Field(default=None, exclude_if=lambda value: value is None)
    interpretation_release: str
    readings: tuple[ShownTransitReading, ...] = ()
