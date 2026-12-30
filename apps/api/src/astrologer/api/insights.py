"""Public API for fixed governed post-Kundli dashboard domains."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from astrologer.api.analyze import AnalysisServiceDependency
from astrologer.api.dependencies import DashaEngineDependency
from astrologer.api.timing import get_career_timing_analysis_service
from astrologer.application.answer import AskJyotAIService
from astrologer.application.context import DeterministicContextInputError
from astrologer.application.dashboard_insights import (
    DashboardInsightsRequest,
    DashboardInsightsResult,
    DashboardInsightsService,
)
from astrologer.astrology.swiss_ephemeris import SwissEphemerisCalculationError
from astrologer.composition import AnswerCompositionError, DeterministicAnswerComposer
from astrologer.evidence import InterpretationEvidenceBuilder, InterpretationEvidenceBuildError
from astrologer.localization.localize import localize_model

router = APIRouter(prefix="/api/v1/insights", tags=["insights"])


def get_dashboard_insights_service(
    request: Request,
    analysis_service: AnalysisServiceDependency,
    dasha_engine: DashaEngineDependency,
) -> DashboardInsightsService:
    """Use deterministic reviewed wording; this endpoint never requires a provider."""
    evidence_builder, composer = InterpretationEvidenceBuilder(), DeterministicAnswerComposer()
    # NEXT-POLISH: for the approved readings of an area with no matching rule; built with the
    # deterministic composer and without the Astrologer's view, so no model can be called.
    ask_service = AskJyotAIService(
        analysis_service,
        evidence_builder,
        composer,
        get_career_timing_analysis_service(dasha_engine),
        plain_words_panel=request.app.state.plain_words_panel,
    )
    return DashboardInsightsService(analysis_service, evidence_builder, composer, ask_service)


@router.post("/dashboard", response_model=DashboardInsightsResult)
async def dashboard_insights(
    request: DashboardInsightsRequest,
    service: Annotated[DashboardInsightsService, Depends(get_dashboard_insights_service)],
) -> DashboardInsightsResult:
    """Return fixed exact-domain insights without invoking question routing."""
    try:
        return localize_model(service.retrieve(request), request.language)
    except DeterministicContextInputError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(error)
        ) from error
    except (AnswerCompositionError, InterpretationEvidenceBuildError):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The approved readings are temporarily unavailable.",
        ) from None
    except (SwissEphemerisCalculationError, RuntimeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Deterministic dashboard insights are temporarily unavailable.",
        ) from None
