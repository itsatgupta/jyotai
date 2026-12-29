"""NEXT-VARGAS-01: the response models of the divisional charts D2, D4, D7 and D24.

Kept apart from ``application.vargas`` (which builds them) so a domain answer
(``composition.models.DetailedComposedAnswer``) can carry its walkthrough without an import cycle.
"""

from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from astrologer.astrology.chart import ZodiacSign
from astrologer.knowledge.varga_interpretation import VargaSource
from astrologer.localization.models import Localization, localization_field

VARGAS_RESPONSE_VERSION: Final = "vargas-response-v1"
VARGAS_PANEL_VERSION: Final = "vargas-panel-v1"
VARGA_ANSWER_VERSION: Final = "varga-answer-v1"
VARGAS_CALCULATION_VERSION: Final = "vargas-v2"
PANEL_LABEL: Final = (
    "Prepared by JyotAI from the positions above with fixed texts, without AI; the calculated "
    "positions are the source of truth."
)
VargaKey = Literal["d2", "d4", "d7", "d24"]
VargaDomain = Literal["wealth", "property", "children", "education"]


class VargaPoint(BaseModel):
    """Where one point (the Lagna or a planet) falls in a divisional chart, and why."""

    model_config = ConfigDict(frozen=True)

    body: str
    d1_sign: ZodiacSign
    # The D1 degree within the sign, as the walkthrough shows it (DD°MM′; DD°MM′SS″ for the D7).
    d1_degree: str
    parts: int
    part_number: int
    sign: ZodiacSign
    # Counted from the divisional chart's own Lagna (1 for the Lagna).
    house_number: int = Field(ge=1, le=12)
    # D2 only: whose hora the part is.
    hora: Literal["sun", "moon"] | None = Field(
        default=None, exclude_if=lambda value: value is None
    )
    # The same sign in the D1 and this divisional chart (vargottama in it).
    same_sign: bool = False


class VargaHouse(BaseModel):
    model_config = ConfigDict(frozen=True)

    number: int = Field(ge=1, le=12)
    sign: ZodiacSign


class VargaParagraph(BaseModel):
    model_config = ConfigDict(frozen=True)

    topic: Literal["method", "point", "reading", "pending"]
    text: str
    body: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # A reading's label (topic "reading"); left out of every other paragraph.
    label: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # NEXT-V11-REVIEWED: the date of the expert's review, shown with the label ("23 Dec 2026").
    reviewed_on: str | None = Field(default=None, exclude_if=lambda value: value is None)


class VargaPanel(BaseModel):
    """The "In plain words" walkthrough of how each divisional sign is worked out (fixed texts)."""

    model_config = ConfigDict(frozen=True)

    template_version: Literal["vargas-panel-v1"] = VARGAS_PANEL_VERSION
    label: str = PANEL_LABEL
    model_id: Literal["none"] = "none"
    chart_type: VargaKey
    paragraphs: tuple[VargaParagraph, ...]


class ShownVargaReading(BaseModel):
    """A reading that may be shown (``knowledge.owner_approval``), word for word with its label."""

    model_config = ConfigDict(frozen=True)

    reading_id: str
    chart_type: VargaKey
    text: str
    label: str
    # NEXT-V11-REVIEWED: the date of the expert's review, shown with the label ("23 Dec 2026").
    reviewed_on: str | None = Field(default=None, exclude_if=lambda value: value is None)
    source_ids: tuple[str, ...]


class VargaChartShown(BaseModel):
    """One divisional chart on the chart page: its method, source, Lagna, planets and houses."""

    model_config = ConfigDict(frozen=True)

    chart_type: VargaKey
    name: str
    method: str
    source_ids: tuple[str, ...]
    lagna: VargaPoint
    planets: tuple[VargaPoint, ...]
    houses: tuple[VargaHouse, ...]
    # Only with the "In plain words" switch (or the preview token); left out otherwise.
    plain_words: VargaPanel | None = Field(default=None, exclude_if=lambda value: value is None)
    readings: tuple[ShownVargaReading, ...] = ()


class VargasResponse(BaseModel):
    """What the chart page's divisional-chart tabs show (``POST /api/v1/vargas``)."""

    model_config = ConfigDict(frozen=True)

    # NEXT-HINDI-01: only a Hindi response carries it (every English one is unchanged).
    localization: Localization | None = localization_field()
    response_version: Literal["vargas-response-v1"] = VARGAS_RESPONSE_VERSION
    calculation_version: Literal["vargas-v2"] = VARGAS_CALCULATION_VERSION
    # NEXT-V180: "In short", two to four plain sentences above the section.
    in_short: tuple[str, ...] = Field(default=(), exclude_if=lambda value: not value)
    lead: str
    charts: tuple[VargaChartShown, ...]
    notes: tuple[str, ...]
    sources: tuple[VargaSource, ...]
    interpretation_release: str


class VargaInAnswer(BaseModel):
    """Beside a Wealth (D2), Property (D4), Children (D7) or Education (D24) answer: the "In
    plain words" walkthrough of the divisional facts the answer states, and the chart's
    reading.  The facts themselves are the answer's ``varga_factors`` section."""

    model_config = ConfigDict(frozen=True)

    response_version: Literal["varga-answer-v1"] = VARGA_ANSWER_VERSION
    calculation_version: Literal["vargas-v2"] = VARGAS_CALCULATION_VERSION
    domain: VargaDomain
    chart_type: VargaKey
    name: str
    plain_words: VargaPanel | None = Field(default=None, exclude_if=lambda value: value is None)
    readings: tuple[ShownVargaReading, ...] = ()
    interpretation_release: str
