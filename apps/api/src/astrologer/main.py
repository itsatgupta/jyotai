"""FastAPI application entry point."""

import json
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from astrologer.api.analyze import router as analyze_router
from astrologer.api.charts import router as charts_router
from astrologer.api.context import router as context_router
from astrologer.api.dasha import router as dasha_router
from astrologer.api.explainer import (
    PREVIEW_HEADER,
    PreviewToken,
    astro_view_available,
    build_astro_view,
)
from astrologer.api.explainer import router as explainer_health_router
from astrologer.api.explainer import view_router as astro_view_router
from astrologer.api.health import router as health_router
from astrologer.api.horoscope import router as horoscope_router
from astrologer.api.house_lords import router as house_lords_router
from astrologer.api.in_short import router as in_short_router
from astrologer.api.insights import router as insights_router
from astrologer.api.locations import router as locations_router
from astrologer.api.matching import router as matching_router
from astrologer.api.timing import router as timing_router
from astrologer.api.transits import router as transits_router
from astrologer.api.vargas import router as vargas_router
from astrologer.api.visits import router as visits_router
from astrologer.api.yogas import router as yogas_router
from astrologer.application.plain_words_panel import PlainWordsPanel
from astrologer.astrology.dasha import VimshottariDashaEngine
from astrologer.common.brand import BrandMiddleware
from astrologer.common.config import Settings
from astrologer.common.logging import configure_application_logging, content_free_traceback
from astrologer.composition.explainer_usage import ExplainerUsage
from astrologer.knowledge.commentary import CommentaryLibrary

_LOGGER = logging.getLogger("astrologer.main")


class ContentFreeErrorMiddleware:
    """NEXT-LAUNCH-02: an unhandled error becomes a plain 500 and is logged without its
    message (the message can repeat request values such as birth details or the question).

    Starlette's own error middleware would log the full exception text; this one sits
    inside it and never re-raises."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        started = False

        async def tracked_send(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
            await send(message)

        try:
            await self.app(scope, receive, tracked_send)
        except Exception as error:  # noqa: BLE001 - every unhandled error is reported safely
            _LOGGER.error(
                "unhandled_error method=%s path=%s\n%s",
                scope.get("method", ""),
                scope.get("path", ""),
                content_free_traceback(error),
            )
            if started:
                return
            body = json.dumps({"detail": "Internal server error."}).encode()
            await send(
                {
                    "type": "http.response.start",
                    "status": 500,
                    "headers": [
                        (b"content-type", b"application/json"),
                        (b"content-length", str(len(body)).encode()),
                    ],
                }
            )
            await send({"type": "http.response.body", "body": body})


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create the API application with explicit, environment-backed settings."""
    configure_application_logging()
    application_settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        yield
        # NEXT-ASTRO-VIEW-01: the Astrologer's view's counts for the day so far (no user data).
        application.state.explainer_usage.flush("shutdown")

    app = FastAPI(
        title=application_settings.app_name,
        version=application_settings.app_version,
        debug=application_settings.debug,
        lifespan=lifespan,
    )
    app.state.settings = application_settings
    # NEXT-EXPLAIN-PREVIEW: the owner's preview token (never logged); NEXT-ASTRO-VIEW-01: the
    # Astrologer's view's daily counts and call cap, one per process.
    app.state.explainer_preview_token = PreviewToken(application_settings.explainer_preview_token)
    app.state.explainer_usage = ExplainerUsage(
        daily_call_cap=application_settings.explainer_daily_call_cap,
    )
    # NEXT-PLAINWORDS-01: the deterministic panel (glossary and approved paraphrases loaded
    # once).  NEXT-ASTRO-VIEW-01: the Astrologer's view (writer and judge built once; None when
    # its provider cannot run).  The retired live explainer's EXPLAINER_ENABLED opens nothing.
    # NEXT-COMMENTARY-01: the commentaries the reviewer unlocked (loaded once), for the view and,
    # since NEXT-TIMING-FIX, for the panel.
    app.state.commentary_library = CommentaryLibrary()
    app.state.plain_words_panel = PlainWordsPanel(commentary=app.state.commentary_library)
    app.state.astro_view = build_astro_view(application_settings, app.state.explainer_usage)
    startup_logger = logging.getLogger(__name__)
    if application_settings.explainer_enabled:
        startup_logger.warning("explainer_enabled_ignored reason=live_explainer_retired")
    if application_settings.astro_view_enabled and not astro_view_available(application_settings):
        startup_logger.warning("astro_view_unavailable reason=provider_key_unset view=off")
    if application_settings.astro_view_enabled and not application_settings.plain_words_enabled:
        startup_logger.warning("astro_view_enabled_without_panel view=preview_only")
    # One Vimshottari engine for the whole app; see astrologer.api.dependencies.
    app.state.dasha_engine = VimshottariDashaEngine()
    # NEXT-V180: the app's name as readers see it, in every response.
    app.add_middleware(BrandMiddleware)
    app.add_middleware(ContentFreeErrorMiddleware)
    if application_settings.cors_allowed_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=application_settings.cors_allowed_origins,
            allow_credentials=False,
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type", PREVIEW_HEADER],
        )
    app.include_router(health_router)
    app.include_router(explainer_health_router)
    app.include_router(astro_view_router)
    app.include_router(charts_router)
    app.include_router(context_router)
    app.include_router(dasha_router)
    app.include_router(timing_router)
    app.include_router(analyze_router)
    app.include_router(horoscope_router)
    app.include_router(house_lords_router)
    app.include_router(in_short_router)
    app.include_router(insights_router)
    app.include_router(locations_router)
    app.include_router(matching_router)
    app.include_router(yogas_router)
    app.include_router(transits_router)
    app.include_router(vargas_router)
    app.include_router(visits_router)
    return app


app = create_app()
