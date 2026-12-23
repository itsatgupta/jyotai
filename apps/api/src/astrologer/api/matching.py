"""NEXT-MATCHING-01: ``POST /api/v1/matching``, "Match two charts" (Ashtakoot Guna Milan).

Stateless: the two births are calculated, the kootas read and the response returned; nothing is
stored and nothing is logged but the route and status (no birth detail, no name, no question).  The
"In plain words" walkthrough is included where the existing panel is (``PLAIN_WORDS_ENABLED``, or
the owner's preview token).  No language model and no provider are involved.
"""

import logging

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, Field, field_validator

from astrologer.api.explainer import PREVIEW_HEADER, PreviewToken, panel_for
from astrologer.application.matching import MatchingResponse, MatchingWordingError, build_matching
from astrologer.astrology.ashtakoot import MatchSide
from astrologer.astrology.chart import ChartEngine
from astrologer.astrology.swiss_ephemeris import (
    SwissEphemerisCalculationError,
    SwissEphemerisProvider,
)
from astrologer.birth.models import BirthInput
from astrologer.common.config import Settings
from astrologer.localization.localize import localize_model
from astrologer.localization.models import Language, language_field
from astrologer.questions.devanagari import normalize_question

router = APIRouter(prefix="/api/v1", tags=["matching"])
_LOGGER = logging.getLogger(__name__)


class MatchingRequest(BaseModel):
    """The reader's own chart (``first``), the second person's (``second``), the side of the
    traditional tables ``first`` is read on, and an optional question asked beside the match."""

    model_config = ConfigDict(extra="forbid")

    first: BirthInput
    second: BirthInput
    first_side: MatchSide
    question: str | None = Field(default=None, max_length=500)
    # NEXT-HINDI-01: the reply's language; "en" (the default) is every response as before.
    language: Language = language_field()

    @field_validator("question")
    @classmethod
    def question_in_one_spelling(cls, value: str | None) -> str | None:
        """NEXT-HINDI-02: the question in one spelling (``questions.devanagari``)."""
        return normalize_question(value) if value is not None else None


@router.post("/matching", response_model=MatchingResponse, response_model_exclude_none=True)
async def match_two_charts(body: MatchingRequest, request: Request) -> MatchingResponse:
    settings: Settings = request.app.state.settings
    token: PreviewToken = request.app.state.explainer_preview_token
    panel = panel_for(settings, token, request.headers.get(PREVIEW_HEADER))
    engine = ChartEngine(SwissEphemerisProvider())
    try:
        first = engine.calculate(body.first)
        second = engine.calculate(body.second)
    except (SwissEphemerisCalculationError, RuntimeError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chart calculation is temporarily unavailable.",
        ) from error
    try:
        response = build_matching(
            first,
            second,
            first_side=body.first_side,
            question=body.question,
            include_panel=panel,
        )
    except MatchingWordingError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The match could not be shown.",
        ) from error
    _LOGGER.info(
        "matching_answered kootas=%d question=%s panel=%s",
        len(response.kootas),
        response.reply.kind.value if response.reply else "none",
        panel,
    )
    return localize_model(response, body.language)
