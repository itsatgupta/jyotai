"""NEXT-YOGAS-01: the response models of "Yogas in your chart" (chart page and answers).

Kept apart from ``application.yogas`` (which builds them) so a domain answer
(``composition.models.DetailedComposedAnswer``) can carry them without an import cycle.
"""

from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from astrologer.astrology.yogas import YOGAS_VERSION, YogaFamily, YogaKind
from astrologer.knowledge.yoga_interpretation import YogaSource
from astrologer.localization.models import Localization, localization_field

YOGAS_RESPONSE_VERSION: Final = "yogas-response-v1"
YOGAS_PANEL_VERSION: Final = "yogas-panel-v1"
PANEL_LABEL: Final = (
    "Prepared by JyotAI from the yogas above with fixed texts, without AI; the calculated facts "
    "are the source of truth."
)


class YogaShown(BaseModel):
    """One yoga whose condition is met: the calculated fact, worded."""

    model_config = ConfigDict(frozen=True)

    yoga_id: str
    kind: YogaKind
    family: YogaFamily
    name: str
    family_name: str
    condition: str
    met: str
    planets: tuple[str, ...]
    houses: tuple[int, ...]
    source_ids: tuple[str, ...]
    source_note: str = ""


class YogaParagraph(BaseModel):
    model_config = ConfigDict(frozen=True)

    topic: Literal["lagna", "aspects", "yoga", "reading", "pending"]
    text: str
    yoga_id: str | None = None
    # The yoga's name and planets, shown as the paragraph's heading (e.g. "Raja yoga: Mars and
    # Saturn"); the text itself holds only whole sentences, each said once in the panel.
    heading: str | None = None
    # A reading's label (topic "reading"); left out of every other paragraph.
    label: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # NEXT-V11-REVIEWED: the date of the expert's review, shown with the label ("23 Dec 2026").
    reviewed_on: str | None = Field(default=None, exclude_if=lambda value: value is None)


class YogasPanel(BaseModel):
    """The "In plain words" walkthrough of why each condition is met (fixed texts)."""

    model_config = ConfigDict(frozen=True)

    template_version: Literal["yogas-panel-v1"] = YOGAS_PANEL_VERSION
    label: str = PANEL_LABEL
    model_id: Literal["none"] = "none"
    paragraphs: tuple[YogaParagraph, ...]


class ShownYogaReading(BaseModel):
    """A reading that may be shown (``knowledge.owner_approval``), word for word with its label."""

    model_config = ConfigDict(frozen=True)

    reading_id: str
    kind: YogaKind
    text: str
    label: str
    # NEXT-V11-REVIEWED: the date of the expert's review, shown with the label ("23 Dec 2026").
    reviewed_on: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # NEXT-GENTLE-LIVE: the release of a gentler wording shown in place of a held one.
    wording_release: str | None = Field(default=None, exclude_if=lambda value: value is None)
    source_ids: tuple[str, ...]


class YogasResponse(BaseModel):
    """What the chart page shows, and (with ``domain``) what a Career or Wealth answer shows."""

    model_config = ConfigDict(frozen=True)

    # NEXT-HINDI-01: only a Hindi response carries it (every English one is unchanged).
    localization: Localization | None = localization_field()
    response_version: Literal["yogas-response-v1"] = YOGAS_RESPONSE_VERSION
    calculation_version: Literal["yogas-v2"] = YOGAS_VERSION
    domain: Literal["career", "wealth"] | None = None
    # NEXT-V180: "In short", two to four plain sentences above the section.
    in_short: tuple[str, ...] = Field(default=(), exclude_if=lambda value: not value)
    lead: str
    yogas: tuple[YogaShown, ...]
    notes: tuple[str, ...]
    sources: tuple[YogaSource, ...]
    # Only with the "In plain words" switch (or the preview token); left out otherwise.
    plain_words: YogasPanel | None = Field(default=None, exclude_if=lambda value: value is None)
    interpretation_release: str
    readings: tuple[ShownYogaReading, ...] = ()
