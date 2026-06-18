from functools import lru_cache
from typing import Literal

from pydantic import Field, PostgresDsn, RedisDsn, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ────────────────────────────────────────────────────────────
    APP_NAME: str = "EdTech Backend"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"
    DEBUG: bool = False
    SECRET_KEY: str = Field(..., min_length=32)

    # ── Database ───────────────────────────────────────────────────────────────
    DATABASE_URL: PostgresDsn = Field(
        ...,
        description="asyncpg DSN e.g. postgresql+asyncpg://user:pass@host:5432/db",
    )
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: int = 30
    DB_ECHO: bool = False

    # ── Redis ──────────────────────────────────────────────────────────────────
    REDIS_URL: RedisDsn = Field(
        ...,
        description="redis://host:6379/0",
    )
    REDIS_CACHE_TTL: int = 300          # seconds, default 5 min
    IDEMPOTENCY_TTL: int = 86_400       # seconds, 24 h
    RATE_LIMIT_WINDOW: int = 60         # sliding window in seconds
    RATE_LIMIT_MAX_REQUESTS: int = 100  # per window

    # ── JWT ────────────────────────────────────────────────────────────────────
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ── ARQ Worker ────────────────────────────────────────────────────────────
    ARQ_DIFFICULTY_FLUSH_INTERVAL: int = 5   # seconds
    ARQ_DIFFICULTY_FLUSH_BATCH: int = 10     # items per flush

    # ── CORS ───────────────────────────────────────────────────────────────────
    # Stored as comma-separated string in .env; parsed into list at runtime.
    CORS_ORIGINS_STR: str = ""

    @property
    def CORS_ORIGINS(self) -> list[str]:  # noqa: N802
        return [o.strip() for o in self.CORS_ORIGINS_STR.split(",") if o.strip()]

    # ── Logging ────────────────────────────────────────────────────────────────
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    LOG_FORMAT: Literal["json", "console"] = "json"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]


settings: Settings = get_settings()
