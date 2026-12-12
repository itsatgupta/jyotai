"""Who gets "In plain words" and the Astrologer's view, and their health endpoint.

* The **deterministic panel** (NEXT-PLAINWORDS-01; fixed templates and owner-approved
  paraphrases, no language model): for every request with ``PLAIN_WORDS_ENABLED=true``; with it
  off, only for a request whose ``X-JyotAI-Preview`` header equals ``EXPLAINER_PREVIEW_TOKEN``.
* The **Astrologer's view** (NEXT-ASTRO-VIEW-01; a writer and a judge model call, see
  ``composition.astro_view``): under the panel, for every request that gets the panel when
  ``ASTRO_VIEW_ENABLED=true``; with it off, only for the preview token.  It needs a provider that
  can run (``EXPLAINER_PROVIDER=anthropic`` with ``EXPLAINER_API_KEY``, or the ``LLM_*``
  transport).  The retired live explainer's switches (``EXPLAINER_ENABLED`` and the
  ``X-JyotAI-Preview-Explainer: llm`` choice) open nothing.  The answer never waits for the view
  (owner decision, 2026-12-05): it carries ``astro_view_ticket``, and ``POST /api/v1/astro-view``
  with that ticket (and the same eligibility: the flag, or the token) returns the view when it is
  ready, or ``{"status": "unavailable"}`` (rejected, failed, timed out, used or unknown).

Every other request is served exactly as before, with no ``plain_words`` or
``astro_view_ticket`` field.

The token is compared in constant time (``hmac.compare_digest``) and is never logged, returned
or put in an error.  ``GET /health/explainer`` answers only a request carrying the token
(anything else gets the same 404 as an unknown path) with the view's mode, models, versions and
today's counts, and the panel's mode, template version and number of approved paraphrases.
"""

import hmac
import logging
import re
from typing import Annotated, Final, Literal

from fastapi import APIRouter, Header, HTTPException, Request, Response, status
from pydantic import BaseModel, ConfigDict, Field, SecretStr

from astrologer.application.plain_words_panel import PlainWordsPanel
from astrologer.common.config import Settings
from astrologer.composition.anthropic_messages import (
    ANTHROPIC_PROVIDER_ID,
    AnthropicMessagesTransport,
)
from astrologer.composition.astro_view import (
    INPUT_VERSION,
    INPUT_VERSION_V8,
    VERSIONS,
    AstroViewWriter,
)
from astrologer.composition.explainer_usage import ExplainerUsage
from astrologer.composition.models import (
    DETERMINISTIC_TEMPLATE_VERSION,
    AstrologersView,
    LanguageModelTransport,
)
from astrologer.composition.openai_compatible import OpenAICompatibleTransport

PREVIEW_HEADER: Final = "X-JyotAI-Preview"
MIN_PREVIEW_TOKEN_LENGTH: Final = 32
# URL-safe ("unreserved") characters only: the web app is opened with ?preview=<token>.
_TOKEN_SHAPE: Final = re.compile(r"[A-Za-z0-9._~-]{32,256}")
# The writer's and the judge's output limits (a view is three to six short paragraphs; the
# judge lists one short verdict per sentence).
WRITER_MAX_OUTPUT_TOKENS: Final = 8000
JUDGE_MAX_OUTPUT_TOKENS: Final = 3000
_LOGGER = logging.getLogger(__name__)

AstroViewMode = Literal["off", "preview", "on", "capped"]
PlainWordsMode = Literal["off", "preview", "on"]


class PreviewToken:
    """The configured preview token, or none.  A token of the wrong shape (shorter than 32
    characters, longer than 256, or with characters outside A-Z a-z 0-9 . _ ~ -) leaves preview
    off; that is logged once, without the value."""

    def __init__(self, secret: SecretStr | None) -> None:
        self._value: bytes | None = None
        if secret is None:
            return
        value = secret.get_secret_value()
        if _TOKEN_SHAPE.fullmatch(value) is None:
            _LOGGER.warning(
                "explainer_preview_token_invalid preview=off rule=32-256_url_safe_characters"
            )
            return
        self._value = value.encode("ascii")

    @property
    def configured(self) -> bool:
        return self._value is not None

    def matches(self, presented: str | None) -> bool:
        """True only when a token is configured and ``presented`` equals it (constant time)."""
        if self._value is None or not presented:
            return False
        try:
            candidate = presented.encode("latin-1")
        except UnicodeEncodeError:
            return False
        return hmac.compare_digest(candidate, self._value)

    def __repr__(self) -> str:
        return f"PreviewToken(configured={self.configured})"


def panel_for(settings: Settings, token: PreviewToken, presented: str | None) -> bool:
    """Whether this request gets the deterministic panel."""
    return settings.plain_words_enabled or token.matches(presented)


def astro_view_for(settings: Settings, token: PreviewToken, presented: str | None) -> bool:
    """Whether this request gets the Astrologer's view (where it also gets the panel)."""
    return panel_for(settings, token, presented) and (
        settings.astro_view_enabled or token.matches(presented)
    )


def astro_view_available(settings: Settings) -> bool:
    """False when the configured provider cannot run (Anthropic without its key)."""
    return settings.explainer_provider != "anthropic" or settings.explainer_api_key is not None


def _models(settings: Settings) -> tuple[str, str, str]:
    """(provider id, writer model, judge model)."""
    if settings.explainer_provider == "anthropic":
        return ANTHROPIC_PROVIDER_ID, settings.explainer_model, settings.explainer_judge_model
    return settings.llm_provider, settings.llm_model, settings.llm_model


def build_astro_view(settings: Settings, usage: ExplainerUsage) -> AstroViewWriter | None:
    """The app's Astrologer's view on its configured provider, or None when it cannot run.
    Built once at start-up; the key is passed only to the SDK client."""
    if not astro_view_available(settings):
        return None
    provider_id, writer_model, judge_model = _models(settings)
    writer: LanguageModelTransport
    judge: LanguageModelTransport
    if settings.explainer_provider == "anthropic" and settings.explainer_api_key is not None:
        timeout = settings.astro_view_timeout_seconds
        writer = AnthropicMessagesTransport(
            api_key=settings.explainer_api_key,
            model=writer_model,
            timeout_seconds=timeout,
            max_output_tokens=WRITER_MAX_OUTPUT_TOKENS,
            cache_system=True,
            # Owner-briefed writer, NEXT-ASTRO-VIEW-01: brief adaptive thinking (effort low)
            # made more first drafts pass the checks in the smoke runs.
            thinking=True,
        )
        judge = AnthropicMessagesTransport(
            api_key=settings.explainer_api_key,
            model=judge_model,
            timeout_seconds=timeout,
            max_output_tokens=JUDGE_MAX_OUTPUT_TOKENS,
            cache_system=True,
        )
    else:
        writer = judge = OpenAICompatibleTransport(
            base_url=settings.llm_base_url,
            model=settings.llm_model,
            provider_id=settings.llm_provider,
            api_key=settings.llm_api_key,
            timeout_seconds=settings.astro_view_timeout_seconds,
        )
    return AstroViewWriter(
        writer,
        judge,
        provider_id=provider_id,
        writer_model=writer_model,
        judge_model=judge_model,
        deadline_seconds=settings.astro_view_timeout_seconds,
        usage=usage,
    )


def astro_view_mode(
    settings: Settings, token: PreviewToken, usage: ExplainerUsage
) -> AstroViewMode:
    """ "on" (everyone who gets the panel), "preview" (token holders), "capped" (the daily call
    cap leaves no room for a view) or "off" (no provider, or neither the flag nor a token)."""
    if not astro_view_available(settings):
        return "off"
    if not (settings.astro_view_enabled or token.configured):
        return "off"
    if usage.capped():
        return "capped"
    return "on" if settings.astro_view_enabled else "preview"


def plain_words_mode(settings: Settings, token: PreviewToken) -> PlainWordsMode:
    """The deterministic panel's mode: "on" (everyone), "preview" (token holders) or "off"."""
    if settings.plain_words_enabled:
        return "on"
    return "preview" if token.configured else "off"


class ExplainerHealth(BaseModel):
    """The Astrologer's view's and the panel's state today (no user data)."""

    # NEXT-ASTRO-VIEW-01: the Astrologer's view.
    mode: AstroViewMode
    astro_view_enabled: bool
    provider: str
    writer_model: str
    judge_model: str
    input_version: str
    writer_prompt_version: str
    judge_prompt_version: str
    checks_version: str
    # NEXT-COMMENTARY-02: the commentary corpus and how many commentaries the reviewer unlocked
    # (his approval of each, or his general approval of the set); with one or more the view runs
    # input v7, else v5.
    commentary_release: str | None = None
    commentaries_unlocked: int = 0
    date_utc: str
    counted_since_utc: str
    daily_call_cap: int
    views_attempted: int
    views_accepted: int
    views_rejected: int
    acceptance_rate: float | None
    timeouts: int
    provider_failures: int
    skipped_at_cap: int
    cache_hits: int
    writer_calls: int
    rewrite_calls: int
    judge_calls: int
    model_calls: int
    input_tokens: int
    output_tokens: int
    cache_creation_input_tokens: int
    cache_read_input_tokens: int
    estimated_cost_usd: float
    cost_per_attempted_view_usd: float | None
    unpriced_calls: int
    rejection_reasons: dict[str, int]
    latency_ms: dict[str, dict[str, int] | None]
    # NEXT-PLAINWORDS-01: the deterministic panel.
    panel_enabled: bool
    panel_mode: PlainWordsMode
    panel_template_version: str
    paraphrase_corpus: str
    paraphrases_approved: int


router = APIRouter(tags=["health"])


@router.get("/health/explainer", response_model=ExplainerHealth, include_in_schema=False)
def explainer_health(
    request: Request,
    response: Response,
    preview: Annotated[str | None, Header(alias=PREVIEW_HEADER)] = None,
) -> ExplainerHealth:
    """Today's state of the view and the panel, for the holder of the preview token only."""
    settings: Settings = request.app.state.settings
    token: PreviewToken = request.app.state.explainer_preview_token
    if not token.matches(preview):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")
    usage: ExplainerUsage = request.app.state.explainer_usage
    response.headers["Cache-Control"] = "no-store"
    panel: PlainWordsPanel = request.app.state.plain_words_panel
    provider, writer_model, judge_model = _models(settings)
    library = getattr(request.app.state, "commentary_library", None)
    unlocked = library.approved_count if library is not None else 0
    # NEXT-PANEL-FIX-2: v8 (v7 with readings under general approval labelled) once a commentary is
    # unlocked; an answer showing such a reading gets v8 too.
    input_version = INPUT_VERSION_V8 if unlocked else INPUT_VERSION
    writer_prompt_version, judge_prompt_version, checks_version = VERSIONS[input_version]
    return ExplainerHealth.model_validate(
        {
            **usage.snapshot(),
            "mode": astro_view_mode(settings, token, usage),
            "astro_view_enabled": settings.astro_view_enabled,
            "provider": provider,
            "writer_model": writer_model,
            "judge_model": judge_model,
            "input_version": input_version,
            "writer_prompt_version": writer_prompt_version,
            "judge_prompt_version": judge_prompt_version,
            "checks_version": checks_version,
            "commentary_release": library.release_id if library is not None else None,
            "commentaries_unlocked": unlocked,
            "panel_enabled": settings.plain_words_enabled,
            "panel_mode": plain_words_mode(settings, token),
            "panel_template_version": DETERMINISTIC_TEMPLATE_VERSION,
            "paraphrase_corpus": panel.corpus.release_id,
            "paraphrases_approved": panel.approved_count,
        }
    )


class AstroViewRequest(BaseModel):
    """The ticket an answer carried (``astro_view_ticket``)."""

    model_config = ConfigDict(extra="forbid")

    ticket: str = Field(max_length=64)


class AstroViewResponse(BaseModel):
    """The view when it is ready and accepted; otherwise "unavailable" (no reason is given)."""

    status: Literal["ready", "unavailable"]
    view: AstrologersView | None = Field(default=None, exclude_if=lambda value: value is None)


view_router = APIRouter(prefix="/api/v1", tags=["analysis"])


@view_router.post("/astro-view", response_model=AstroViewResponse)
async def astro_view(
    body: AstroViewRequest,
    request: Request,
    response: Response,
    preview: Annotated[str | None, Header(alias=PREVIEW_HEADER)] = None,
) -> AstroViewResponse:
    """NEXT-ASTRO-VIEW-01: the Astrologer's view for an answer's ticket, fetched by the web after
    the answer is shown.  Waits (without holding a thread) until the view is ready or its
    deadline passes.  A ticket is single-use; a request that may not get the view (neither
    ``ASTRO_VIEW_ENABLED`` nor the preview token) gets the same 404 as an unknown path."""
    settings: Settings = request.app.state.settings
    token: PreviewToken = request.app.state.explainer_preview_token
    if not astro_view_for(settings, token, preview):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")
    response.headers["Cache-Control"] = "no-store"
    writer: AstroViewWriter | None = request.app.state.astro_view
    pending = writer.take(body.ticket) if writer is not None else None
    view = await pending.wait() if pending is not None else None
    if view is None:
        return AstroViewResponse(status="unavailable")
    return AstroViewResponse(status="ready", view=view)
