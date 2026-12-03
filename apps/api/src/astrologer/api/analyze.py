"""Stateless deterministic analysis endpoint for the first browser vertical slice."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from astrologer.api.dependencies import DashaEngineDependency
from astrologer.api.explainer import (
    PREVIEW_EXPLAINER_HEADER,
    PREVIEW_HEADER,
    PreviewToken,
    plain_words_source,
)
from astrologer.api.timing import get_career_timing_analysis_service
from astrologer.application.analyze import (
    DeterministicAnalysisRequest,
    DeterministicAnalysisService,
)
from astrologer.application.answer import AskJyotAIResult, AskJyotAIService
from astrologer.application.consultation import (
    ConsultationError,
    ConsultationForgetRequest,
    ConsultationForgetResponse,
    ConsultationRequest,
    ConsultationResponse,
    ConsultationService,
    ConsultationStore,
    fingerprint_key,
)
from astrologer.application.context import (
    DeterministicAstrologyContextService,
    DeterministicContextInputError,
)
from astrologer.application.fallback import with_answer_fallback, with_consultation_fallback
from astrologer.astrology.swiss_ephemeris import (
    SwissEphemerisCalculationError,
    SwissEphemerisProvider,
)
from astrologer.common.config import Settings
from astrologer.composition import (
    AnswerComposer,
    AnswerCompositionError,
    DeterministicAnswerComposer,
    LanguageModelTransportError,
    OpenAICompatibleTransport,
    SeniorAstrologerComposer,
)
from astrologer.composition.anthropic_messages import AnthropicMessagesTransport
from astrologer.composition.explainer_usage import ExplainerUsage
from astrologer.composition.models import LanguageModelTransport
from astrologer.composition.plain_words import PlainWordsExplainer
from astrologer.evidence import InterpretationEvidenceBuilder, InterpretationEvidenceBuildError

router = APIRouter(prefix="/api/v1", tags=["analysis"])
logger = logging.getLogger(__name__)
# NEXT-EXPLAIN-01: birth details are fingerprinted with HMAC-SHA256 under a server secret.
consultation_store = ConsultationStore(fingerprint_key(Settings().consultation_fingerprint_key))


def get_analysis_service(dasha_engine: DashaEngineDependency) -> DeterministicAnalysisService:
    """Construct the approved service graph on the app's injected Dasha engine."""
    provider = SwissEphemerisProvider()
    return DeterministicAnalysisService(
        DeterministicAstrologyContextService(provider, dasha_engine=dasha_engine)
    )


AnalysisServiceDependency = Annotated[DeterministicAnalysisService, Depends(get_analysis_service)]


def get_ask_jyotai_service(
    request: Request,
    analysis_service: AnalysisServiceDependency,
    dasha_engine: DashaEngineDependency,
) -> AskJyotAIService:
    """Build the public composition graph using app-owned configuration."""
    settings: Settings = request.app.state.settings
    composer: AnswerComposer | DeterministicAnswerComposer | SeniorAstrologerComposer = (
        DeterministicAnswerComposer()
    )
    if settings.llm_enabled:
        composer = SeniorAstrologerComposer(_transport(settings))
    # NEXT-PLAINWORDS-01: "In plain words" is the deterministic panel for everyone with
    # PLAIN_WORDS_ENABLED (off in production), else only for the owner's preview token; the
    # live language-model explainer (NEXT-EXPLAIN-01) only for the token with the explicit
    # LLM choice.  Every other request is served exactly as before.
    token: PreviewToken = request.app.state.explainer_preview_token
    source = plain_words_source(
        settings,
        token,
        request.headers.get(PREVIEW_HEADER),
        request.headers.get(PREVIEW_EXPLAINER_HEADER),
    )
    explainer = (
        _explainer(settings, usage=request.app.state.explainer_usage) if source == "llm" else None
    )
    return AskJyotAIService(
        analysis_service,
        InterpretationEvidenceBuilder(),
        composer,
        get_career_timing_analysis_service(dasha_engine),
        explainer=explainer,
        plain_words_panel=request.app.state.plain_words_panel if source == "panel" else None,
    )


def _explainer(
    settings: Settings, usage: ExplainerUsage | None = None
) -> PlainWordsExplainer | None:
    """NEXT-EXPLAIN-02: the explainer on its configured provider (EXPLAINER_PROVIDER), or
    None (no explanation, the deterministic answer alone) when its key is missing.
    NEXT-EXPLAIN-PREVIEW: ``usage`` counts its model calls against the daily call cap."""
    if settings.explainer_provider == "anthropic":
        if settings.explainer_api_key is None:
            logger.warning("explainer_api_key_unset provider=anthropic explainer=off")
            return None
        transport: LanguageModelTransport = AnthropicMessagesTransport(
            api_key=settings.explainer_api_key,
            model=settings.explainer_model,
            timeout_seconds=settings.explainer_timeout_seconds,
        )
        namespace = f"anthropic:{settings.explainer_model}"
    else:
        transport = _transport(settings)
        namespace = f"{settings.llm_provider}:{settings.llm_model}"
    return PlainWordsExplainer(
        transport,
        deadline_seconds=settings.explainer_timeout_seconds,
        cache_namespace=namespace,
        usage=usage,
    )


def _transport(settings: Settings) -> OpenAICompatibleTransport:
    return OpenAICompatibleTransport(
        base_url=settings.llm_base_url,
        model=settings.llm_model,
        provider_id=settings.llm_provider,
        api_key=settings.llm_api_key,
        timeout_seconds=settings.llm_timeout_seconds,
    )


@router.post("/analyze", response_model=AskJyotAIResult)
def analyze(
    request: DeterministicAnalysisRequest,
    service: Annotated[AskJyotAIService, Depends(get_ask_jyotai_service)],
) -> AskJyotAIResult:
    """Return deterministic analysis plus only validated governed compositions.

    NEXT-EXPLAIN-01: a plain ``def`` (FastAPI runs it in its threadpool), so a slow
    language-model call never blocks the event loop and with it every other request."""
    try:
        # NEXT-LAUNCH-01: an answer the guards left empty gets the fixed fallback line.
        return with_answer_fallback(service.answer(request), "analyze")
    except DeterministicContextInputError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error
    except (LanguageModelTransportError, AnswerCompositionError) as error:
        logger.warning(
            "governed_answer_composition_failure exception_type=%s category=%s "
            "reason_code=%s provider_id=%s model_id=%s http_status_code=%s "
            "returned_fields=%s missing_fields=%s unexpected_fields=%s "
            "field_types=%s validation_errors=%s",
            type(error).__name__,
            error.category,
            error.reason_code if isinstance(error, AnswerCompositionError) else "not_applicable",
            error.provider_id or "unknown",
            error.model_id or "unknown",
            error.http_status_code if isinstance(error, LanguageModelTransportError) else "none",
            error.returned_fields if isinstance(error, AnswerCompositionError) else "none",
            error.missing_fields if isinstance(error, AnswerCompositionError) else "none",
            error.unexpected_fields if isinstance(error, AnswerCompositionError) else "none",
            error.field_types if isinstance(error, AnswerCompositionError) else "none",
            error.validation_errors if isinstance(error, AnswerCompositionError) else "none",
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Governed answer composition is temporarily unavailable.",
        ) from error
    except InterpretationEvidenceBuildError as error:
        logger.warning(
            "governed_answer_composition_failure "
            "exception_type=InterpretationEvidenceBuildError "
            "category=interpretation_evidence_build reason_code=not_applicable provider_id=unknown "
            "model_id=unknown http_status_code=none"
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Governed answer composition is temporarily unavailable.",
        ) from error
    except (SwissEphemerisCalculationError, RuntimeError, ValueError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Deterministic analysis is temporarily unavailable.",
        ) from error


@router.post("/consultation", response_model=ConsultationResponse)
def consultation(
    request: ConsultationRequest,
    service: Annotated[AskJyotAIService, Depends(get_ask_jyotai_service)],
) -> ConsultationResponse:
    """Start or continue a process-local, evidence-linked consultation (threadpool, as
    ``analyze``)."""
    try:
        # NEXT-LAUNCH-01: an answer or reply the guards left empty gets the fallback line.
        return with_consultation_fallback(
            ConsultationService(service, consultation_store).respond(request)
        )
    except ConsultationError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Previous consultation is no longer available. Start a new consultation.",
        ) from error
    except DeterministicContextInputError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(error)
        ) from error
    except (LanguageModelTransportError, AnswerCompositionError) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Governed answer composition is temporarily unavailable.",
        ) from error
    except (
        SwissEphemerisCalculationError,
        InterpretationEvidenceBuildError,
        RuntimeError,
        ValueError,
    ) as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Deterministic analysis is temporarily unavailable.",
        ) from error


@router.post("/consultation/forget", response_model=ConsultationForgetResponse)
async def forget_consultations(request: ConsultationForgetRequest) -> ConsultationForgetResponse:
    """NEXT-LAUNCH-02 ("Delete my data"): delete this browser's consultation state now.

    The server holds nothing else for a user: no birth input, chart or question is stored,
    and logs carry neither.  Idempotent; unknown or expired ids are ignored."""
    removed = consultation_store.forget(request.consultation_ids)
    logger.info(
        "consultation_forget requested=%d removed=%d", len(request.consultation_ids), removed
    )
    return ConsultationForgetResponse()
