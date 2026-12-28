"""NEXT-V150: ``POST /api/v1/dasha/timeline``, the nine Mahadashas with their Antardashas.

Stateless: the birth is calculated and the periods returned; nothing is stored, and nothing is
logged but that a timeline was answered (no birth detail, no date).  No language model and no
provider are involved, and the response holds no prose, so it takes no ``language``.
"""

import logging
from datetime import datetime

from fastapi import APIRouter, HTTPException, status
from pydantic import AwareDatetime, BaseModel, ConfigDict

from astrologer.api.dependencies import DashaEngineDependency
from astrologer.application.dasha_timeline import (
    DashaTimelineResponse,
    TimelineInstantError,
    build_dasha_timeline,
)
from astrologer.astrology.chart import ChartEngine
from astrologer.astrology.swiss_ephemeris import (
    SwissEphemerisCalculationError,
    SwissEphemerisProvider,
)
from astrologer.birth.models import BirthInput

router = APIRouter(prefix="/api/v1/dasha", tags=["dasha"])
_LOGGER = logging.getLogger(__name__)


class DashaTimelineRequest(BaseModel):
    """The reader's birth and the instant that decides which periods are current."""

    model_config = ConfigDict(extra="forbid")

    birth_input: BirthInput
    as_of: AwareDatetime


@router.post("/timeline", response_model=DashaTimelineResponse)
async def dasha_timeline(
    body: DashaTimelineRequest, dasha_engine: DashaEngineDependency
) -> DashaTimelineResponse:
    as_of: datetime = body.as_of
    try:
        chart = ChartEngine(SwissEphemerisProvider()).calculate(body.birth_input)
        response = build_dasha_timeline(chart, dasha_engine, as_of)
    except TimelineInstantError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(error)
        ) from error
    except (SwissEphemerisCalculationError, RuntimeError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Dasha calculation is temporarily unavailable.",
        ) from error
    _LOGGER.info("dasha_timeline_answered")
    return response
