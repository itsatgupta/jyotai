"""NEXT-V150: the response models of "What the texts say for your chart" (top of a domain answer).

Kept apart from ``application.texts_say`` (which builds them) so a domain answer
(``composition.models.DetailedComposedAnswer``) can carry them without an import cycle.
"""

from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

TEXTS_SAY_VERSION: Final = "texts-say-v1"
TextsSayKind = Literal[
    "rule",
    "timing_rule",
    "reading",
    "signification",
    "timing_reading",
    "commentary",
    "varga",
    "yoga",
    "transit",
    "house_lord",
]


class TextsSayItem(BaseModel):
    """One approved reading that applies, in plain words, with its label."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    kind: TextsSayKind
    # The reading's own id (a rule, term, commentary or pack reading): the web leaves it out of
    # the blocks below the section, so that no reading is said twice.
    reading_id: str
    # The calculated fact it applies because of ("Your 10th lord, Venus, is in the 11th house.").
    heading: str | None = Field(default=None, exclude_if=lambda value: value is None)
    text: str = Field(min_length=1)
    label: str
    # The date of the expert's review, shown with the label ("23 Dec 2026").
    reviewed_on: str | None = Field(default=None, exclude_if=lambda value: value is None)
    # A timing item's calculated Dasha periods, with their dates.
    periods: tuple[str, ...] = Field(default=(), exclude_if=lambda value: not value)


class TextsSayGroup(BaseModel):
    """The readings about the answer's area, or about the chart as a whole."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    scope: Literal["area", "chart"]
    title: str
    # Why these are listed; or, with no item, that none applies.  Absent where an earlier part of
    # the same reply said it.
    note: str | None = Field(default=None, exclude_if=lambda value: value is None)
    items: tuple[TextsSayItem, ...] = ()


class TextsSay(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    response_version: Literal["texts-say-v1"] = TEXTS_SAY_VERSION
    # Absent in a later part of the same reply (it is said once).
    lead: str | None = Field(default=None, exclude_if=lambda value: value is None)
    groups: tuple[TextsSayGroup, ...]
