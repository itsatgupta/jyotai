"""Who gets "In plain words", and its health endpoint.

NEXT-PLAINWORDS-01: two sources of the panel.

* The **deterministic panel** (fixed templates and owner-approved paraphrases, no language
  model): for every request with ``PLAIN_WORDS_ENABLED=true``; with it off, only for a request
  whose ``X-JyotAI-Preview`` header equals ``EXPLAINER_PREVIEW_TOKEN`` (the owner's preview).
* The **live language-model explainer** (NEXT-EXPLAIN-01 to NEXT-EXPLAIN-PREVIEW-02): only for
  a request carrying the preview token **and** ``X-JyotAI-Preview-Explainer: llm``.  It is never
  served to anyone else: ``EXPLAINER_ENABLED`` no longer opens it to everyone (a ``true`` value
  is ignored and logged once at start-up).  Retiring it: docs/HANDOVER.md, "Explainer switches".

Every other request is served exactly as before, with no ``plain_words`` field.

The token is compared in constant time (``hmac.compare_digest``) and is never logged,
returned or put in an error.  ``GET /health/explainer`` answers only a request carrying the
token (anything else gets the same 404 as an unknown path) with today's live-model counts and
mode (off, preview, or capped: the daily call cap is reached) and the deterministic panel's
mode (off, preview or on), template version and number of approved paraphrases.
"""

import hmac
import logging
import re
from typing import Annotated, Final, Literal

from fastapi import APIRouter, Header, HTTPException, Request, Response, status
from pydantic import BaseModel, SecretStr

from astrologer.application.plain_words_panel import PlainWordsPanel
from astrologer.common.config import Settings
from astrologer.composition.explainer_usage import ExplainerUsage
from astrologer.composition.models import DETERMINISTIC_TEMPLATE_VERSION
from astrologer.composition.plain_words import PACKET_VERSION, PROMPT_VERSION, VALIDATOR_VERSION

PREVIEW_HEADER: Final = "X-JyotAI-Preview"
# NEXT-PLAINWORDS-01: with the preview token, "llm" asks for the live model instead of the
# deterministic panel (any other value, or none, gets the deterministic panel).
PREVIEW_EXPLAINER_HEADER: Final = "X-JyotAI-Preview-Explainer"
LLM_CHOICE: Final = "llm"
MIN_PREVIEW_TOKEN_LENGTH: Final = 32
# URL-safe ("unreserved") characters only: the web app is opened with ?preview=<token>.
_TOKEN_SHAPE: Final = re.compile(r"[A-Za-z0-9._~-]{32,256}")
_LOGGER = logging.getLogger(__name__)

PlainWordsSource = Literal["panel", "llm"]
ExplainerMode = Literal["off", "preview", "capped"]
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


def plain_words_source(
    settings: Settings, token: PreviewToken, presented: str | None, choice: str | None = None
) -> PlainWordsSource | None:
    """Which "In plain words" this request gets: "llm" (the live model) only with the preview
    token and the explicit LLM choice; "panel" (deterministic) for everyone when
    PLAIN_WORDS_ENABLED is on, else only with the preview token; None otherwise."""
    previewing = token.matches(presented)
    if previewing and choice == LLM_CHOICE:
        return "llm"
    if settings.plain_words_enabled or previewing:
        return "panel"
    return None


def explainer_available(settings: Settings) -> bool:
    """False when the configured provider cannot run (Anthropic without its key)."""
    return settings.explainer_provider != "anthropic" or settings.explainer_api_key is not None


def explainer_mode(settings: Settings, token: PreviewToken, usage: ExplainerUsage) -> ExplainerMode:
    """The live model's mode: "preview" (token holders who ask for it), "capped" (the daily
    call cap is reached) or "off" (no token, or the provider cannot run)."""
    if not explainer_available(settings) or not token.configured:
        return "off"
    return "capped" if usage.capped() else "preview"


def plain_words_mode(settings: Settings, token: PreviewToken) -> PlainWordsMode:
    """The deterministic panel's mode: "on" (everyone), "preview" (token holders) or "off"."""
    if settings.plain_words_enabled:
        return "on"
    return "preview" if token.configured else "off"


def price_model(settings: Settings) -> str:
    """The model whose list price estimates the explainer's cost."""
    return settings.explainer_model if settings.explainer_provider == "anthropic" else ""


class ExplainerHealth(BaseModel):
    """Today's explainer counts and mode (no user data)."""

    mode: ExplainerMode
    explainer_enabled: bool
    provider: str
    model: str
    prompt_version: str
    validator_version: str
    packet_version: str
    date_utc: str
    counted_since_utc: str
    daily_call_cap: int
    model_calls: int
    cache_hits: int
    accepted: int
    rejected: int
    timeouts: int
    provider_failures: int
    skipped_at_cap: int
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float
    unpriced_calls: int
    price_model: str
    # NEXT-EXPLAIN-PREVIEW-02: today's rejection reason codes and model-call latency.
    rejection_reasons: dict[str, int]
    model_latency_ms: dict[str, int] | None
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
    """Today's explainer counts and mode, for the holder of the preview token only."""
    settings: Settings = request.app.state.settings
    token: PreviewToken = request.app.state.explainer_preview_token
    if not token.matches(preview):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not Found")
    usage: ExplainerUsage = request.app.state.explainer_usage
    response.headers["Cache-Control"] = "no-store"
    counts = usage.snapshot()
    panel: PlainWordsPanel = request.app.state.plain_words_panel
    model = (
        settings.explainer_model
        if settings.explainer_provider == "anthropic"
        else settings.llm_model
    )
    return ExplainerHealth.model_validate(
        {
            **counts,
            "mode": explainer_mode(settings, token, usage),
            "explainer_enabled": settings.explainer_enabled,
            "provider": settings.explainer_provider,
            "model": model,
            "prompt_version": PROMPT_VERSION,
            "validator_version": VALIDATOR_VERSION,
            "packet_version": PACKET_VERSION,
            "panel_enabled": settings.plain_words_enabled,
            "panel_mode": plain_words_mode(settings, token),
            "panel_template_version": DETERMINISTIC_TEMPLATE_VERSION,
            "paraphrase_corpus": panel.corpus.release_id,
            "paraphrases_approved": panel.approved_count,
        }
    )
