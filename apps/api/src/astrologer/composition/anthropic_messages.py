"""NEXT-EXPLAIN-02: the Anthropic Messages API transport (official ``anthropic`` SDK).

A second implementation of the provider seam (:class:`LanguageModelTransport`) beside the
OpenAI-compatible one: domain code never imports this module, it only receives a transport.
It sends exactly the :class:`CompositionProviderRequest` (system instructions, the JSON
packet and, when given, the output JSON schema enforced through structured outputs) and
returns the model's JSON text with its token usage.

NEXT-ASTRO-VIEW-01: used by the "Astrologer's view" (writer and judge, Claude Sonnet 5.5 by
default) and by the offline paraphrase drafting script.  The system instructions can be marked
for prompt caching (they are the same fixed text on every call); thinking is turned off in the
way each model accepts (Claude Sonnet 5.5 rejects ``disabled`` and takes ``between_tools``).

The API key is held as a :class:`~pydantic.SecretStr`, read from the environment by the
settings (``EXPLAINER_API_KEY``), passed only to the SDK client and never logged, returned or
put in an error.  Errors become :class:`LanguageModelTransportError` with a category and
status code only (never the provider's message text, which may echo request content).
"""

from typing import Final, Literal

import anthropic
from anthropic.types import OutputConfigParam, TextBlockParam, ThinkingConfigParam
from pydantic import SecretStr

from astrologer.composition.models import (
    CompositionProviderRequest,
    CompositionProviderResponse,
)
from astrologer.composition.openai_compatible import LanguageModelTransportError

ANTHROPIC_PROVIDER_ID: Final = "anthropic"
DEFAULT_EXPLAINER_MODEL: Final = "claude-sonnet-5-5"
# USD per million tokens, Anthropic first-party list price as published 2026-11: (input,
# output, cache write (5-minute), cache read).  Used only to report cost; Claude Haiku 5.5 for
# prompts up to 100K tokens.
PRICE_PER_MILLION_TOKENS: Final[dict[str, tuple[float, float, float, float]]] = {
    "claude-haiku-5-5": (0.10, 0.50, 0.125, 0.01),
    "claude-sonnet-5-5": (2.00, 10.00, 2.50, 0.10),
}
# Models that reject ``thinking: disabled``; ``between_tools`` (no thinking without tools) is
# accepted at effort high or below.
_BETWEEN_TOOLS_MODELS: Final = frozenset({"claude-sonnet-5-5"})

Effort = Literal["low", "medium", "high"]


def cost_usd(
    model: str,
    input_tokens: int | None,
    output_tokens: int | None,
    cache_creation_input_tokens: int | None = 0,
    cache_read_input_tokens: int | None = 0,
) -> float | None:
    """The list-price cost of one call, or None when the model or the usage is unknown."""
    price = PRICE_PER_MILLION_TOKENS.get(model)
    if price is None or input_tokens is None or output_tokens is None:
        return None
    return (
        input_tokens * price[0]
        + output_tokens * price[1]
        + (cache_creation_input_tokens or 0) * price[2]
        + (cache_read_input_tokens or 0) * price[3]
    ) / 1_000_000


def thinking_off(model: str) -> ThinkingConfigParam:
    """The setting that turns thinking off for ``model``."""
    if model in _BETWEEN_TOOLS_MODELS:
        return {"type": "between_tools"}
    return {"type": "disabled"}


class AnthropicMessagesTransport:
    """One JSON-only completion per request; no retries (the caller's deadline governs)."""

    def __init__(
        self,
        *,
        api_key: SecretStr,
        model: str = DEFAULT_EXPLAINER_MODEL,
        timeout_seconds: float,
        max_output_tokens: int = 2000,
        effort: Effort = "low",
        cache_system: bool = False,
        thinking: bool = False,
        client: anthropic.Anthropic | None = None,
    ) -> None:
        self._model = model
        self._max_output_tokens = max_output_tokens
        self._effort: Effort = effort
        self._cache_system = cache_system
        self._thinking = thinking
        self._client = client or anthropic.Anthropic(
            api_key=api_key.get_secret_value(), timeout=timeout_seconds, max_retries=0
        )

    @property
    def model(self) -> str:
        return self._model

    def complete(self, request: CompositionProviderRequest) -> CompositionProviderResponse:
        """Request one completion; the output follows ``request.output_json_schema`` if set."""
        output_config: OutputConfigParam = {"effort": self._effort}
        if request.output_json_schema is not None:
            output_config["format"] = {
                "type": "json_schema",
                "schema": request.output_json_schema,
            }
        system: str | list[TextBlockParam] = request.system_instructions
        if self._cache_system:
            # The same fixed instructions on every call: cached for five minutes.
            system = [
                {
                    "type": "text",
                    "text": request.system_instructions,
                    "cache_control": {"type": "ephemeral"},
                }
            ]
        try:
            message = self._client.messages.create(
                model=self._model,
                max_tokens=self._max_output_tokens,
                system=system,
                messages=[{"role": "user", "content": request.user_payload_json}],
                # Latency-bound: no thinking unless asked for (then adaptive, at this effort).
                thinking={"type": "adaptive"} if self._thinking else thinking_off(self._model),
                output_config=output_config,
            )
        except anthropic.APITimeoutError as error:
            raise self._error("timeout") from error
        except anthropic.APIStatusError as error:
            raise self._error("provider_http", error.status_code) from error
        except anthropic.APIConnectionError as error:
            raise self._error("network") from error
        if message.stop_reason == "refusal":
            raise self._error("provider_refusal")
        if message.stop_reason == "max_tokens":
            raise self._error("provider_response_truncated")
        text = next((block.text for block in message.content if block.type == "text"), "")
        if not text.strip():
            raise self._error("provider_response_shape")
        usage = message.usage
        return CompositionProviderResponse(
            output_json=text,
            provider_id=ANTHROPIC_PROVIDER_ID,
            model_id=message.model or self._model,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            cache_creation_input_tokens=getattr(usage, "cache_creation_input_tokens", None),
            cache_read_input_tokens=getattr(usage, "cache_read_input_tokens", None),
        )

    def _error(self, category: str, status: int | None = None) -> LanguageModelTransportError:
        return LanguageModelTransportError(
            category,
            provider_id=ANTHROPIC_PROVIDER_ID,
            model_id=self._model,
            http_status_code=status,
        )
