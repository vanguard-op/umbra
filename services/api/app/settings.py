"""Typed application settings.

Every secret enters the process through the environment and has no default value
(NFR-017). Secrets are held as ``SecretStr`` so a repr, a log line, or a traceback
cannot print them.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal
from urllib.parse import urlsplit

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

    # The async engine pool is per process. A request's service layer keeps its
    # unit of work open while it calls another module's service, which opens its
    # own session, so one in-flight turn can hold several pooled connections at
    # once. The SQLAlchemy default (5 + 10 overflow) exhausts under the NFR-001
    # concurrency and every nested read then waits out the pool timeout. Size the
    # pool for the requests a process serves. A 2x NFR-001 window carries about
    # 28 new turns a second, and a turn's C-005 read holds three sessions at
    # once (conversation, identity, shadow); the defaults below give a process
    # 100 connections, enough for the turns an eight-process API serves without
    # a turn waiting on another turn's connection. Raise them for a deployment
    # that serves more concurrent turns from one process.
    database_pool_size: int = Field(default=50, ge=1, le=1000)
    database_max_overflow: int = Field(default=50, ge=0, le=1000)
    database_pool_timeout_seconds: float = Field(default=30.0, gt=0, le=300)
    database_pool_recycle_seconds: int = Field(default=1800, ge=0)

    # The gateway's Redis client carries sessions, rate-limit counters, and
    # idempotency records. redis-py defaults a pool to 100 connections; one
    # process serving a 2x NFR-001 burst can need more, and an exhausted pool
    # fails a request inside the gateway. Size it for the process's share of the
    # declared concurrency.
    redis_max_connections: int = Field(default=400, ge=1, le=10_000)

    # Bearer session lifetimes are fixed by NFR-019 and C-001: 30 minutes for
    # access, 30 days for refresh. The idempotency replay window is an
    # implementation choice; the contract requires the first result to replay but
    # does not name a duration.
    access_token_ttl_seconds: int = Field(default=1800, ge=60, le=1800)
    refresh_token_ttl_days: int = Field(default=30, ge=1, le=30)
    idempotency_ttl_seconds: int = Field(default=86_400, ge=60)

    # The connector service boundary (C-006). The base URL names the private
    # service network and the timeout bounds one execution, undo, or webhook
    # relay. Neither value is a credential: provider tokens stay in the
    # connector's vault (NFR-017, NFR-039).
    connector_service_url: str = Field(
        default="https://connector-service.internal", min_length=1, max_length=2048
    )
    connector_service_timeout_seconds: float = Field(default=15.0, gt=0, le=60)

    # Where a provider returns the owner's browser after consent (C-001, C-006).
    # The connector embeds this value in its signed state and allow-lists it per
    # deployment. It is the client's Connections route, never a token or a
    # provider callback the gateway serves itself.
    connections_callback_url: str = Field(
        default="http://localhost:3000/settings/connections",
        min_length=1,
        max_length=2048,
    )

    # Android passkey association. The API serves the Digital Asset Links file
    # at the WebAuthn RP ID domain; without it Play Services refuses to create
    # a passkey for a native app. Both values are optional so a web-only
    # deployment does not need them.
    android_assetlink_package: str | None = Field(default=None, min_length=1, max_length=255)
    android_assetlink_sha256: str | None = Field(default=None, min_length=1, max_length=255)

    # iOS passkey association (FEAT-001, NFR-013). The API serves the Apple App
    # Site Association document at the WebAuthn RP ID origin and the app's
    # entitlement names the same host. The team id is deployment configuration
    # because it belongs to the signing account, not the repository; the bundle
    # id mirrors the Xcode target. Absent team id leaves the route not found.
    apple_team_id: str | None = Field(
        default=None, min_length=10, max_length=10, pattern=r"^[A-Z0-9]+$"
    )
    apple_bundle_id: str = Field(
        default="app.umbra.umbra",
        min_length=1,
        max_length=255,
        pattern=r"^[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+$",
    )

    @property
    def apple_app_identifier(self) -> str | None:
        """The ``TeamID.BundleID`` value the association document lists."""
        if self.apple_team_id is None:
            return None
        return f"{self.apple_team_id}.{self.apple_bundle_id}"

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

    @field_validator("connector_service_url")
    @classmethod
    def _validate_connector_service_url(cls, value: str) -> str:
        parsed = urlsplit(value)
        if parsed.scheme == "https" and parsed.hostname:
            return value
        if parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1", "::1"}:
            return value
        raise ValueError(
            "CONNECTOR_SERVICE_URL must use HTTPS or a local development origin"
        )

    @field_validator("connections_callback_url")
    @classmethod
    def _validate_connections_callback_url(cls, value: str) -> str:
        parsed = urlsplit(value)
        if parsed.scheme in {"https", "umbra"} and parsed.netloc:
            return value
        if parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1", "::1"}:
            return value
        raise ValueError(
            "CONNECTIONS_CALLBACK_URL must use HTTPS, a local development origin, "
            "or the umbra app scheme"
        )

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
