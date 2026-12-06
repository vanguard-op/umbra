"""Typed application settings.

Every secret enters the process through the environment and has no default value
(NFR-017). Secrets are held as ``SecretStr`` so a repr, a log line, or a traceback
cannot print them.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


class Settings(BaseSettings):
    """Process configuration read from the environment."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = Field(default="umbra-api", min_length=1, max_length=64)
    environment: Literal["development", "test", "staging", "production"] = "development"
    build_version: str = Field(default="0.0.0", min_length=1, max_length=128)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    # Connection strings can carry credentials, so neither field has a default.
    database_url: SecretStr
    redis_url: SecretStr

    # Bearer session lifetimes are fixed by NFR-019 and C-001: 30 minutes for
    # access, 30 days for refresh. The idempotency replay window is an
    # implementation choice; the contract requires the first result to replay but
    # does not name a duration.
    access_token_ttl_seconds: int = Field(default=1800, ge=60, le=1800)
    refresh_token_ttl_days: int = Field(default=30, ge=1, le=30)
    idempotency_ttl_seconds: int = Field(default=86_400, ge=60)

    # Android passkey association. The API serves the Digital Asset Links file
    # at the WebAuthn RP ID domain; without it Play Services refuses to create
    # a passkey for a native app. Both values are optional so a web-only
    # deployment does not need them.
    android_assetlink_package: str | None = Field(default=None, min_length=1, max_length=255)
    android_assetlink_sha256: str | None = Field(default=None, min_length=1, max_length=255)

    @field_validator("database_url")
    @classmethod
    def _validate_database_url(cls, value: SecretStr) -> SecretStr:
        url = value.get_secret_value()
        try:
            parsed = make_url(url)
        except ArgumentError as exc:  # pragma: no cover - defensive, pydantic wraps it
            raise ValueError("DATABASE_URL is not a valid connection URL") from exc
        if parsed.drivername != "postgresql+asyncpg":
            raise ValueError("DATABASE_URL must use the postgresql+asyncpg driver")
        if not parsed.host or not parsed.database:
            raise ValueError("DATABASE_URL must name a host and a database")
        return value

    @field_validator("redis_url")
    @classmethod
    def _validate_redis_url(cls, value: SecretStr) -> SecretStr:
        url = value.get_secret_value()
        try:
            parsed = make_url(url)
        except ArgumentError as exc:  # pragma: no cover - defensive, pydantic wraps it
            raise ValueError("REDIS_URL is not a valid connection URL") from exc
        if parsed.drivername not in {"redis", "rediss"}:
            raise ValueError("REDIS_URL must use the redis or rediss scheme")
        if not parsed.host:
            raise ValueError("REDIS_URL must name a host")
        return value


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process settings, validated once."""
    return Settings()
