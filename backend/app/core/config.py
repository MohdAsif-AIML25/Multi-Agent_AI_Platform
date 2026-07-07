"""Application configuration.

Centralised, typed settings loaded from environment variables (12-factor).
A single `get_settings()` accessor with `lru_cache` gives us a lazy
singleton that is trivially overridable in tests via dependency injection.
"""

from enum import StrEnum
from functools import lru_cache

from pydantic import Field, PostgresDsn, RedisDsn, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(StrEnum):
    """Deployment environment the app is running in."""

    LOCAL = "local"
    TEST = "test"
    STAGING = "staging"
    PRODUCTION = "production"


class Settings(BaseSettings):
    """Typed application settings.

    Every value can be overridden with an environment variable of the
    same (upper-cased) name, e.g. ``DATABASE_URL``, ``LOG_LEVEL``.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Application -------------------------------------------------
    app_name: str = "AI Agent Platform"
    environment: Environment = Environment.LOCAL
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    # --- Database ----------------------------------------------------
    database_url: PostgresDsn = Field(
        default="postgresql+asyncpg://agent:agent@localhost:5432/agent_platform",
        description="Async SQLAlchemy connection string (asyncpg driver).",
    )
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_timeout_seconds: int = 30

    # --- Redis ---------------------------------------------------------
    redis_url: RedisDsn = Field(
        default="redis://localhost:6379/0",
        description="Redis connection string used for cache and short-term memory.",
    )

    # --- Security / JWT -------------------------------------------------
    jwt_secret_key: str = Field(
        default="dev-only-secret-change-me-0123456789abcdef",
        description="HS256 signing key. MUST be overridden outside local/test.",
    )
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7

    # --- LLM providers -------------------------------------------------
    # Groq is the primary provider (free tier, fast inference).
    groq_api_key: str = Field(default="", description="Groq API key (primary LLM).")
    openai_api_key: str = Field(default="", description="Optional OpenAI key.")
    anthropic_api_key: str = Field(default="", description="Optional Anthropic key.")
    default_llm_provider: str = "groq"
    default_llm_model: str = "llama-3.3-70b-versatile"

    # --- Logging -------------------------------------------------------
    log_level: str = "INFO"
    log_json: bool = True  # human-readable console logs when False

    @field_validator("log_level")
    @classmethod
    def _validate_log_level(cls, value: str) -> str:
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        upper = value.upper()
        if upper not in allowed:
            raise ValueError(f"log_level must be one of {sorted(allowed)}")
        return upper

    @model_validator(mode="after")
    def _forbid_default_secret_in_production(self) -> "Settings":
        """Fail fast at boot rather than run production with a known key."""
        if (
            self.environment == Environment.PRODUCTION
            and self.jwt_secret_key == "dev-only-secret-change-me-0123456789abcdef"
        ):
            raise ValueError("JWT_SECRET_KEY must be set in production")
        return self

    @property
    def is_production(self) -> bool:
        return self.environment == Environment.PRODUCTION


@lru_cache
def get_settings() -> Settings:
    """Return the cached settings singleton.

    Using ``lru_cache`` (instead of a module-level instance) means the
    environment is read once, lazily, and tests can call
    ``get_settings.cache_clear()`` to re-read patched env vars.
    """
    return Settings()
