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
    # NEXT-EXPLAIN-01: the "In plain words" explainer under each domain answer.  Separate
    # from LLM_ENABLED (the narrative composer); uses the same LLM_* transport settings.
    # Production: OFF (the real-model gate, open item 7, covers it too).
    explainer_enabled: bool = Field(default=False, validation_alias="EXPLAINER_ENABLED")
    # Overall deadline for one explainer call; past it the answer is shown without one.
    explainer_timeout_seconds: float = Field(
        default=12.0, gt=0, le=120, validation_alias="EXPLAINER_TIMEOUT_SECONDS"
    )
    # NEXT-EXPLAIN-02: the explainer's provider.  "llm" (the default) uses the LLM_* transport
    # above; "anthropic" uses the Anthropic Messages API (official SDK) with EXPLAINER_MODEL
    # and the key in EXPLAINER_API_KEY (never logged).  The narrative composer is unaffected.
    explainer_provider: Literal["llm", "anthropic"] = Field(
        default="llm", validation_alias="EXPLAINER_PROVIDER"
    )
    explainer_model: str = Field(default="claude-haiku-5-5", validation_alias="EXPLAINER_MODEL")
    explainer_api_key: SecretStr | None = Field(default=None, validation_alias="EXPLAINER_API_KEY")
    # NEXT-EXPLAIN-PREVIEW: with EXPLAINER_ENABLED off, a request whose X-JyotAI-Preview header
    # equals this token (constant-time compare) still gets the explainer, and the token opens
    # GET /health/explainer.  At least 32 URL-safe characters (A-Z a-z 0-9 . _ ~ -); otherwise
    # preview stays off (logged once, never the value).  Never logged or returned.
    explainer_preview_token: SecretStr | None = Field(
        default=None, validation_alias="EXPLAINER_PREVIEW_TOKEN"
    )
    # Real model calls per UTC day (cache hits do not count); at the cap the explainer makes no
    # model call until the next UTC day and answers come without an explanation.  Process-local.
    explainer_daily_call_cap: int = Field(
        default=500, ge=0, validation_alias="EXPLAINER_DAILY_CALL_CAP"
    )
    # NEXT-PLAINWORDS-01: the deterministic "In plain words" panel (fixed templates, approved
    # paraphrases, no language model) under every domain answer, for everyone.  Off by
    # default; with it off, only a request carrying the preview token gets the panel.
    plain_words_enabled: bool = Field(default=False, validation_alias="PLAIN_WORDS_ENABLED")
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
