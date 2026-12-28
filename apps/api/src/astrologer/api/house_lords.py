"""NEXT-V160: ``POST /api/v1/house-lords``, "Your house lords" for the chart page.

Stateless, like the yogas' route: the birth is calculated and the response returned; nothing is
stored, and nothing is logged but the route and the number of readings (no birth detail, no name).
No language model and no provider are involved.
"""

import logging

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict

from astrologer.application.house_lords import build_house_lords
from astrologer.application.plain_words_panel import PlainWordsPanel
from astrologer.astrology.chart import ChartEngine
from astrologer.astrology.swiss_ephemeris import (
    SwissEphemerisCalculationError,
    SwissEphemerisProvider,
)
from astrologer.birth.models import BirthInput
from astrologer.composition.house_lord_models import HouseLordsResponse
from astrologer.localization.localize import localize_model
from astrologer.localization.models import Language, language_field

router = APIRouter(prefix="/api/v1", tags=["house-lords"])
_LOGGER = logging.getLogger(__name__)


class HouseLordsRequest(BaseModel):
    """The reader's birth."""

    model_config = ConfigDict(extra="forbid")

    birth_input: BirthInput
    # NEXT-HINDI-01: the reply's language; "en" (the default) is every response as before.
    language: Language = language_field()


@router.post("/house-lords", response_model=HouseLordsResponse, response_model_exclude_none=True)
async def your_house_lords(body: HouseLordsRequest, request: Request) -> HouseLordsResponse:
    panel: PlainWordsPanel = request.app.state.plain_words_panel
    try:
        chart = ChartEngine(SwissEphemerisProvider()).calculate(body.birth_input)
    except (SwissEphemerisCalculationError, RuntimeError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chart calculation is temporarily unavailable.",
        ) from error
    response = build_house_lords(chart, panel)
    _LOGGER.info("house_lords_answered readings=%d", sum(len(x.readings) for x in response.lords))
    return localize_model(response, body.language)
