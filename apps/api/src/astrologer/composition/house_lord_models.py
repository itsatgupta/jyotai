"""NEXT-V160: the response of "Your house lords" (the chart page and the PDF)."""

from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from astrologer.composition.texts_say_models import TextsSayItem
from astrologer.localization.models import Localization, localization_field

HOUSE_LORDS_VERSION: Final = "house-lords-v1"


class HouseLordShown(BaseModel):
    """One house's lord: the planet, the house it is in, and what the text says of it."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    house: int = Field(ge=1, le=12)
    planet: str
    placement_house: int = Field(ge=1, le=12)
    heading: str
    readings: tuple[TextsSayItem, ...] = ()
    # Shown in place of a reading where none is approved for the placement.
    note: str | None = Field(default=None, exclude_if=lambda value: value is None)


class HouseLordsResponse(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    response_version: Literal["house-lords-v1"] = HOUSE_LORDS_VERSION
    # The release of the record the readings come from.
    readings_release: str
    # NEXT-V180: "In short", two to four plain sentences above the section.
    in_short: tuple[str, ...] = Field(default=(), exclude_if=lambda value: not value)
    lead: str
    note: str
    lords: tuple[HouseLordShown, ...] = Field(min_length=12, max_length=12)
    # NEXT-HINDI-01: only a Hindi response carries it.
    localization: Localization | None = localization_field()
