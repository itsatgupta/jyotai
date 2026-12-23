"""NEXT-VARGAS-01: ``POST /api/v1/vargas``, the D2, D4, D7 and D24 for the chart page.

Stateless: the birth is calculated, the four divisional charts derived and the response returned;
nothing is stored and nothing is logged but the route and whether the walkthrough was included (no
birth detail, no name).  The "In plain words" walkthrough is included where the existing panel is
(``PLAIN_WORDS_ENABLED``, or the owner's preview token).  No language model and no provider are
involved.
"""

import logging

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict

from astrologer.api.explainer import PREVIEW_HEADER, PreviewToken, panel_for
from astrologer.application.vargas import VargaWordingError, build_vargas
from astrologer.astrology.chart import ChartEngine
from astrologer.astrology.swiss_ephemeris import (
    SwissEphemerisCalculationError,
    SwissEphemerisProvider,
)
from astrologer.birth.models import BirthInput
from astrologer.common.config import Settings
from astrologer.composition.varga_models import VargasResponse
from astrologer.localization.localize import localize_model
from astrologer.localization.models import Language, language_field

router = APIRouter(prefix="/api/v1", tags=["vargas"])
_LOGGER = logging.getLogger(__name__)


class VargasRequest(BaseModel):
    """The reader's birth."""

    model_config = ConfigDict(extra="forbid")

    birth_input: BirthInput
    # NEXT-HINDI-01: the reply's language; "en" (the default) is every response as before.
    language: Language = language_field()


@router.post("/vargas", response_model=VargasResponse, response_model_exclude_none=True)
async def divisional_charts(body: VargasRequest, request: Request) -> VargasResponse:
    settings: Settings = request.app.state.settings
    token: PreviewToken = request.app.state.explainer_preview_token
    panel = panel_for(settings, token, request.headers.get(PREVIEW_HEADER))
    try:
        chart = ChartEngine(SwissEphemerisProvider()).calculate(body.birth_input)
    except (SwissEphemerisCalculationError, RuntimeError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chart calculation is temporarily unavailable.",
        ) from error
    try:
        response = build_vargas(chart, include_panel=panel)
    except VargaWordingError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The divisional charts could not be shown.",
        ) from error
    _LOGGER.info("vargas_answered charts=%d panel=%s", len(response.charts), panel)
    return localize_model(response, body.language)
