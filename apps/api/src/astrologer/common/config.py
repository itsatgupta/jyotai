"""Application configuration loaded from environment variables."""

from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the API foundation.

    Values are intentionally limited to application concerns at this stage;
    astrology methodology and calculation settings are introduced with the
    deterministic astrology modules in later tasks.
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = Field(default="AI Astrologer API", validation_alias="APP_NAME")
    app_version: str = Field(default="0.1.0", validation_alias="APP_VERSION")
    environment: str = Field(default="development", validation_alias="APP_ENVIRONMENT")
    debug: bool = Field(default=False, validation_alias="APP_DEBUG")
    cors_allowed_origins: list[str] = Field(
        default_factory=list, validation_alias="CORS_ALLOWED_ORIGINS"
    )
    # NEXT-EXPLAIN-01: key for the consultation store's birth-details fingerprint
    # (HMAC-SHA256); at least 32 characters; never logged.  Unset: a per-process random key.
    consultation_fingerprint_key: SecretStr | None = Field(
        default=None, validation_alias="CONSULTATION_FINGERPRINT_KEY"
    )
    geoapify_api_key: str | None = Field(default=None, validation_alias="GEOAPIFY_API_KEY")
    llm_enabled: bool = Field(default=False, validation_alias="LLM_ENABLED")
    llm_provider: Literal["local", "openai_compatible"] = Field(
        default="local", validation_alias="LLM_PROVIDER"
    )
    # NEXT-EXPLAIN-01: the retired live "In plain words" explainer's switch.  Ignored since
    # NEXT-PLAINWORDS-01 (a true value is logged once at start-up); its code was retired in
    # NEXT-ASTRO-VIEW-01.  Leave it unset.
    explainer_enabled: bool = Field(default=False, validation_alias="EXPLAINER_ENABLED")
    # NEXT-ASTRO-VIEW-01: the "Astrologer's view" (a language model writes a short explanation
    # from the deterministic panel; a second call judges it; any failure drops it).  Off by
    # default; with it off, only a request carrying the preview token gets it.  It sits under
    # the panel, so it is built only where the panel is shown (PLAIN_WORDS_ENABLED or the token).
    astro_view_enabled: bool = Field(default=False, validation_alias="ASTRO_VIEW_ENABLED")
    # The provider of the Astrologer's view: "anthropic" (the default since NEXT-ASTRO-VIEW-01;
    # Anthropic Messages API, official SDK, key in EXPLAINER_API_KEY, never logged; without the
    # key nothing is called) or "llm" (the LLM_* OpenAI-compatible transport, one model for
    # writer and judge, only when set explicitly).  The narrative composer is unaffected.
    explainer_provider: Literal["llm", "anthropic"] = Field(
        default="anthropic", validation_alias="EXPLAINER_PROVIDER"
    )
    # The writer's and the judge's models (owner's choice, NEXT-ASTRO-VIEW-01: Claude Sonnet
    # 5.5 for both; NEXT-EXPLAIN-02 to -PREVIEW-02 used Claude Haiku 5.5 for the old explainer).
    explainer_model: str = Field(default="claude-sonnet-5-5", validation_alias="EXPLAINER_MODEL")
    explainer_judge_model: str = Field(
        default="claude-sonnet-5-5", validation_alias="EXPLAINER_JUDGE_MODEL"
    )
    explainer_api_key: SecretStr | None = Field(default=None, validation_alias="EXPLAINER_API_KEY")
    # Overall deadline for one view (writer and judge together); past it the answer is shown
    # with the panel and without the view.
    astro_view_timeout_seconds: float = Field(
        default=45.0, gt=0, le=120, validation_alias="ASTRO_VIEW_TIMEOUT_SECONDS"
    )
    # NEXT-EXPLAIN-PREVIEW: a request whose X-JyotAI-Preview header equals this token
    # (constant-time compare) gets the deterministic panel and the Astrologer's view with both
    # flags off, and the token opens GET /health/explainer.  At least 32 URL-safe characters
    # (A-Z a-z 0-9 . _ ~ -); otherwise preview stays off (logged once, never the value).
    explainer_preview_token: SecretStr | None = Field(
        default=None, validation_alias="EXPLAINER_PREVIEW_TOKEN"
    )
    # Real model calls per UTC day (writer and judge calls each count; cache hits do not); at
    # the cap no model call is made until the next UTC day and answers come without the view.
    # Process-local.
    explainer_daily_call_cap: int = Field(
        default=500, ge=0, validation_alias="EXPLAINER_DAILY_CALL_CAP"
    )
    # NEXT-PLAINWORDS-01: the deterministic "In plain words" panel (fixed templates, approved
    # paraphrases, no language model) under every domain answer, for everyone.  Off by
    # default; with it off, only a request carrying the preview token gets the panel.
    plain_words_enabled: bool = Field(default=False, validation_alias="PLAIN_WORDS_ENABLED")
    # NEXT-V180: the contacts on the horoscope PDF's last page, the same as the web build's; a
    # missing or malformed one is left out (``application.personal_consultation``).
    consult_whatsapp: str = Field(default="", validation_alias="CONSULT_WHATSAPP")
    consult_email: str = Field(default="", validation_alias="CONSULT_EMAIL")
    # NEXT-VISITS: the database that keeps the footer's visit count (``api.visits``), under the
    # names Upstash gives them.  Unset: nothing is counted or shown.  The token is never logged.
    upstash_redis_rest_url: str = Field(default="", validation_alias="UPSTASH_REDIS_REST_URL")
    upstash_redis_rest_token: SecretStr | None = Field(
        default=None, validation_alias="UPSTASH_REDIS_REST_TOKEN"
    )
    llm_base_url: str = Field(default="http://localhost:1234/v1", validation_alias="LLM_BASE_URL")
    llm_model: str = Field(default="qwen", validation_alias="LLM_MODEL")
    llm_api_key: str | None = Field(default=None, validation_alias="LLM_API_KEY")
    llm_timeout_seconds: float = Field(
        default=20.0, gt=0, le=120, validation_alias="LLM_TIMEOUT_SECONDS"
    )

    @field_validator("cors_allowed_origins")
    @classmethod
    def cors_origins_must_be_exact(cls, value: list[str]) -> list[str]:
        if "*" in value:
            raise ValueError("CORS_ALLOWED_ORIGINS must not include wildcard origins")
        return value
