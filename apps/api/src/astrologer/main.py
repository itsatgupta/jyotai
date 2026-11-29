"""FastAPI application entry point."""

import json
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from astrologer.api.analyze import router as analyze_router
from astrologer.api.charts import router as charts_router
from astrologer.api.context import router as context_router
from astrologer.api.health import router as health_router
from astrologer.api.insights import router as insights_router
from astrologer.api.locations import router as locations_router
from astrologer.api.timing import router as timing_router
from astrologer.astrology.dasha import VimshottariDashaEngine
from astrologer.common.config import Settings
from astrologer.common.logging import configure_application_logging, content_free_traceback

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
    app = FastAPI(
        title=application_settings.app_name,
        version=application_settings.app_version,
        debug=application_settings.debug,
    )
    app.state.settings = application_settings
    # One Vimshottari engine for the whole app; see astrologer.api.dependencies.
    app.state.dasha_engine = VimshottariDashaEngine()
    app.add_middleware(ContentFreeErrorMiddleware)
    if application_settings.cors_allowed_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=application_settings.cors_allowed_origins,
            allow_credentials=False,
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type"],
        )
    app.include_router(health_router)
    app.include_router(charts_router)
    app.include_router(context_router)
    app.include_router(timing_router)
    app.include_router(analyze_router)
    app.include_router(insights_router)
    app.include_router(locations_router)
    return app


app = create_app()
