"""Public API for fixed governed post-Kundli dashboard domains."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from astrologer.api.analyze import AnalysisServiceDependency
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
    analysis_service: AnalysisServiceDependency,
) -> DashboardInsightsService:
    """Use deterministic reviewed wording; this endpoint never requires a provider."""
    return DashboardInsightsService(
        analysis_service, InterpretationEvidenceBuilder(), DeterministicAnswerComposer()
    )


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
            detail="Governed dashboard insights are temporarily unavailable.",
        ) from None
    except (SwissEphemerisCalculationError, RuntimeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Deterministic dashboard insights are temporarily unavailable.",
        ) from None
