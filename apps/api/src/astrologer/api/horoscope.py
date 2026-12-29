"""NEXT-V150: ``POST /api/v1/horoscope/pdf``, "Download my horoscope (PDF)".

The birth is calculated, the PDF made in memory and sent in the reply to the reader's own browser;
nothing is stored (no file, no cache; ``Cache-Control: no-store``) and nothing is logged but the
language and the number of readings: no birth detail, name or date.  No language model and no
provider are involved, whatever the app's switches: the composer here is the deterministic one.
"""

import logging
from datetime import UTC

from fastapi import APIRouter, HTTPException, Request, Response, status
from pydantic import AwareDatetime, BaseModel, ConfigDict

from astrologer.api.dependencies import DashaEngineDependency
from astrologer.api.timing import get_career_timing_analysis_service
from astrologer.application.analyze import (
    DeterministicAnalysisRequest,
    DeterministicAnalysisService,
)
from astrologer.application.answer import AskJyotAIService
from astrologer.application.context import (
    DeterministicAstrologyContextService,
    DeterministicContextInputError,
    DeterministicContextRequest,
)
from astrologer.application.dasha_timeline import TimelineInstantError, build_dasha_timeline
from astrologer.application.horoscope import QUESTIONS, HoroscopeWordingError, build_horoscope
from astrologer.application.horoscope_render import can_show, render_horoscope
from astrologer.application.house_lords import build_house_lords
from astrologer.application.personal_consultation import consultation_page
from astrologer.application.transits import TransitWordingError, build_transits
from astrologer.application.vargas import VargaWordingError, build_vargas
from astrologer.application.yogas import YogaWordingError, build_yogas
from astrologer.astrology.dasha import VimshottariDashaEngine
from astrologer.astrology.gochara import GocharaEngine
from astrologer.astrology.swiss_ephemeris import SwissEphemerisProvider
from astrologer.birth.models import BirthInput
from astrologer.common.config import Settings
from astrologer.composition import AnswerCompositionError, DeterministicAnswerComposer
from astrologer.composition.horoscope_models import HoroscopeDocument
from astrologer.evidence import InterpretationEvidenceBuilder, InterpretationEvidenceBuildError
from astrologer.localization.models import Language, language_field

router = APIRouter(prefix="/api/v1/horoscope", tags=["horoscope"])
_LOGGER = logging.getLogger(__name__)


class HoroscopeRequest(BaseModel):
    """The reader's birth, the instant of the periods and transits, and the PDF's language."""

    model_config = ConfigDict(extra="forbid")

    birth_input: BirthInput
    as_of: AwareDatetime
    language: Language = language_field()


def horoscope_document(
    body: HoroscopeRequest, request: Request, engine: VimshottariDashaEngine
) -> HoroscopeDocument:
    """Everything the PDF says, from the services the app's own pages use."""
    settings: Settings = request.app.state.settings
    provider = SwissEphemerisProvider()
    contexts = DeterministicAstrologyContextService(provider, dasha_engine=engine)
    context = contexts.build(
        DeterministicContextRequest(birth_input=body.birth_input, as_of=body.as_of)
    )
    gochara = GocharaEngine(provider)
    service = AskJyotAIService(
        DeterministicAnalysisService(contexts),
        InterpretationEvidenceBuilder(),
        DeterministicAnswerComposer(),
        get_career_timing_analysis_service(engine),
        plain_words_panel=request.app.state.plain_words_panel,
        gochara_engine=gochara,
    )
    answers = [
        (
            area,
            service.answer(
                DeterministicAnalysisRequest(
                    birth_input=body.birth_input, as_of=body.as_of, question=question
                )
            ),
        )
        for area, question in QUESTIONS
    ]
    instant = body.as_of.astimezone(UTC)
    return build_horoscope(
        body.language,
        chart=context.d1,
        d9=context.d9,
        d10=context.d10,
        combustion=context.d1_combustion,
        vargas=build_vargas(context.d1, include_panel=False),
        timeline=build_dasha_timeline(context.d1, engine, instant),
        yogas=build_yogas(context.d1, include_panel=False),
        transits=build_transits(context.d1, gochara, instant=instant, include_panel=False),
        answers=answers,
        house_lords=build_house_lords(context.d1, request.app.state.plain_words_panel),
        as_of=instant,
        can_show=can_show,
        consultation=consultation_page(settings.consult_whatsapp, settings.consult_email),
    )


@router.post("/pdf", response_class=Response, responses={200: {"content": {"application/pdf": {}}}})
def horoscope_pdf(
    body: HoroscopeRequest, request: Request, dasha_engine: DashaEngineDependency
) -> Response:
    """A plain ``def`` (FastAPI's threadpool): making the PDF never blocks another request."""
    try:
        document = horoscope_document(body, request, dasha_engine)
        content = render_horoscope(document)
    except (DeterministicContextInputError, TimelineInstantError) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(error)
        ) from error
    except (
        HoroscopeWordingError,
        TransitWordingError,
        VargaWordingError,
        YogaWordingError,
        AnswerCompositionError,
        InterpretationEvidenceBuildError,
        RuntimeError,
        ValueError,
    ) as error:
        _LOGGER.error("horoscope_failed exception_type=%s", type(error).__name__)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The horoscope PDF is temporarily unavailable.",
        ) from error
    _LOGGER.info(
        "horoscope_made language=%s readings=%d", document.language, len(document.readings())
    )
    suffix = "-hindi" if document.language == "hi" else ""
    return Response(
        content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="astroatul-horoscope{suffix}.pdf"',
            "Cache-Control": "no-store",
        },
    )
