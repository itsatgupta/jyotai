"""NEXT-EXPLAIN-PREVIEW: who gets the "In plain words" explainer, and its health endpoint.

* ``EXPLAINER_ENABLED=true``: the explainer runs for every request ("on").
* ``EXPLAINER_ENABLED=false`` with ``EXPLAINER_PREVIEW_TOKEN`` set: it runs only for a request
  whose ``X-JyotAI-Preview`` header equals the token ("preview", the owner's preview).  Every
  other request is served exactly as with the explainer off.
* ``EXPLAINER_ENABLED=false`` and no token: fully off.

The token is compared in constant time (``hmac.compare_digest``) and is never logged,
returned or put in an error.  ``GET /health/explainer`` answers only a request carrying the
token (anything else gets the same 404 as an unknown path) with today's counts and the mode:
off, preview, on, or capped (the daily call cap is reached).
"""

import hmac
import logging
import re
from typing import Annotated, Final, Literal

from fastapi import APIRouter, Header, HTTPException, Request, Response, status
from pydantic import BaseModel, SecretStr

from astrologer.common.config import Settings
from astrologer.composition.explainer_usage import ExplainerUsage
from astrologer.composition.plain_words import PACKET_VERSION, PROMPT_VERSION, VALIDATOR_VERSION

PREVIEW_HEADER: Final = "X-JyotAI-Preview"
MIN_PREVIEW_TOKEN_LENGTH: Final = 32
# URL-safe ("unreserved") characters only: the web app is opened with ?preview=<token>.
_TOKEN_SHAPE: Final = re.compile(r"[A-Za-z0-9._~-]{32,256}")
_LOGGER = logging.getLogger(__name__)

ExplainerAccess = Literal["on", "preview"]
ExplainerMode = Literal["off", "preview", "on", "capped"]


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


def explainer_access(
    settings: Settings, token: PreviewToken, presented: str | None
) -> ExplainerAccess | None:
    """Whether this request gets the explainer: "on" for everyone, "preview" for a request
    carrying the preview token, else None (the deterministic answer alone)."""
    if settings.explainer_enabled:
        return "on"
    if token.matches(presented):
        return "preview"
    return None


def explainer_available(settings: Settings) -> bool:
    """False when the configured provider cannot run (Anthropic without its key)."""
    return settings.explainer_provider != "anthropic" or settings.explainer_api_key is not None


def explainer_mode(settings: Settings, token: PreviewToken, usage: ExplainerUsage) -> ExplainerMode:
    if not explainer_available(settings):
        return "off"
    if settings.explainer_enabled:
        mode: ExplainerMode = "on"
    elif token.configured:
        mode = "preview"
    else:
        return "off"
    return "capped" if usage.capped() else mode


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
        }
    )
