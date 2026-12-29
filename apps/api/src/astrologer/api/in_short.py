"""NEXT-V180: ``POST /api/v1/in-short``, the "In short" of the chart page's birth chart and Dasha
timeline, whose own endpoints hold no prose (every other section carries its summary).

Stateless: nothing is stored, and nothing is logged but that it was answered.  No language model."""

import logging

from fastapi import APIRouter, HTTPException, status
from pydantic import AwareDatetime, BaseModel, ConfigDict

from astrologer.api.dependencies import DashaEngineDependency
from astrologer.application.dasha_timeline import TimelineInstantError, build_dasha_timeline
from astrologer.application.in_short import chart_in_short, dasha_in_short
from astrologer.astrology.chart import ChartEngine
from astrologer.astrology.swiss_ephemeris import (
    SwissEphemerisCalculationError,
    SwissEphemerisProvider,
)
from astrologer.birth.models import BirthInput
from astrologer.localization.localize import localize_model
from astrologer.localization.models import (
    Language,
    Localization,
    language_field,
    localization_field,
)

router = APIRouter(prefix="/api/v1", tags=["in-short"])
_LOGGER = logging.getLogger(__name__)


class InShortRequest(BaseModel):
    """The reader's birth and the instant that decides which periods are current."""

    model_config = ConfigDict(extra="forbid")

    birth_input: BirthInput
    as_of: AwareDatetime
    language: Language = language_field()


class InShortResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    chart: tuple[str, ...]
    dasha: tuple[str, ...]
    localization: Localization | None = localization_field()


@router.post("/in-short", response_model=InShortResponse, response_model_exclude_none=True)
async def in_short(body: InShortRequest, dasha_engine: DashaEngineDependency) -> InShortResponse:
    try:
        chart = ChartEngine(SwissEphemerisProvider()).calculate(body.birth_input)
        timeline = build_dasha_timeline(chart, dasha_engine, body.as_of)
    except TimelineInstantError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(error)
        ) from error
    except (SwissEphemerisCalculationError, RuntimeError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chart calculation is temporarily unavailable.",
        ) from error
    _LOGGER.info("in_short_answered")
    response = InShortResponse(chart=chart_in_short(chart), dasha=dasha_in_short(timeline))
    return localize_model(response, body.language)
