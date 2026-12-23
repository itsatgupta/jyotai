"""NEXT-TRANSITS-01: ``POST /api/v1/transits``, "Transits now" for the chart page.

Stateless: the birth is calculated, the transits for the date found and the response returned;
nothing is stored and nothing is logged but the route, whether a date was given and whether the
walkthrough was included (no birth detail, no date).  With no ``date`` the transits are for the
moment of the request; with one, for 12:00 noon on that date in the birthplace's time zone.  The
"In plain words" walkthrough is included where the existing panel is (``PLAIN_WORDS_ENABLED``, or
the owner's preview token).  No language model and no provider are involved.
"""

import datetime as dt
import logging
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, Field

from astrologer.api.explainer import PREVIEW_HEADER, PreviewToken, panel_for
from astrologer.application.transits import TransitWordingError, build_transits, instant_for
from astrologer.astrology.chart import ChartEngine
from astrologer.astrology.gochara import GocharaEngine, GocharaRangeError
from astrologer.astrology.swiss_ephemeris import (
    SwissEphemerisCalculationError,
    SwissEphemerisProvider,
)
from astrologer.birth.models import BirthInput
from astrologer.common.config import Settings
from astrologer.composition.transit_models import TransitsResponse
from astrologer.localization.localize import localize_model
from astrologer.localization.models import Language, language_field

router = APIRouter(prefix="/api/v1", tags=["transits"])
_LOGGER = logging.getLogger(__name__)
EARLIEST_DATE = dt.date(1900, 1, 2)
LATEST_DATE = dt.date(2100, 12, 30)


class TransitsRequest(BaseModel):
    """The reader's birth, and the date to show (today when left out)."""

    model_config = ConfigDict(extra="forbid")

    birth_input: BirthInput
    date: dt.date | None = Field(default=None, ge=EARLIEST_DATE, le=LATEST_DATE)
    # NEXT-HINDI-01: the reply's language; "en" (the default) is every response as before.
    language: Language = language_field()


@router.post("/transits", response_model=TransitsResponse, response_model_exclude_none=True)
async def transits_now(body: TransitsRequest, request: Request) -> TransitsResponse:
    settings: Settings = request.app.state.settings
    token: PreviewToken = request.app.state.explainer_preview_token
    panel = panel_for(settings, token, request.headers.get(PREVIEW_HEADER))
    provider = SwissEphemerisProvider()
    try:
        chart = ChartEngine(provider).calculate(body.birth_input)
        response = build_transits(
            chart,
            GocharaEngine(provider),
            instant=instant_for(body.date, body.birth_input.timezone, datetime.now(UTC)),
            requested_date=body.date,
            include_panel=panel,
        )
    except TransitWordingError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The transits could not be shown.",
        ) from error
    except (SwissEphemerisCalculationError, GocharaRangeError, RuntimeError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Transit calculation is temporarily unavailable.",
        ) from error
    _LOGGER.info("transits_answered dated=%s panel=%s", body.date is not None, panel)
    return localize_model(response, body.language)
