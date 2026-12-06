"""Typed configuration for the connector service (C-006, NFR-016, NFR-017).

Every secret enters the process through the environment and has no default value.
Provider client secrets, the vault token, and the OAuth state signing key are held
as ``SecretStr`` so a repr, a log line, or a traceback cannot print them.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


@dataclass(frozen=True)
class ProviderCredentials:
    """The values one provider adapter needs to reach its API."""

    client_id: str
    client_secret: SecretStr
    redirect_uri: str


class Settings(BaseSettings):
    """Process configuration read from the environment."""

    model_config = SettingsConfigDict(
        env_prefix="CONNECTOR_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = Field(default="umbra-connectors", min_length=1, max_length=64)
    environment: Literal["development", "test", "staging", "production"] = "development"
    build_version: str = Field(default="0.0.0", min_length=1, max_length=128)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    # Connection strings carry credentials, so they have no default (NFR-017).
    database_url: SecretStr
    redis_url: SecretStr
    vault_url: str
    vault_token: SecretStr

    # The OAuth state is signed with a process-wide key so a forged or edited
    # state cannot name another owner, provider, or callback.
    oauth_state_secret: SecretStr
    oauth_state_ttl_seconds: int = Field(default=600, ge=60, le=1800)

    # Adapter calls run under bounded connect and read timeouts (NFR-004).
    provider_connect_timeout_seconds: float = Field(default=5.0, gt=0, le=30)
    provider_read_timeout_seconds: float = Field(default=10.0, gt=0, le=60)
    vault_timeout_seconds: float = Field(default=5.0, gt=0, le=30)

    # A callback URL is a return target the browser follows. It is allow-listed
    # per deployment so a forged request cannot turn the callback into an open
    # redirect. The development default names the local web and mobile origins.
    allowed_return_urls: str = (
        "http://localhost:3000,http://localhost:8080,umbra://connections"
    )

    # Provider credentials. A provider whose values are absent is reported as
    # unavailable on consent start rather than handed a fabricated URL.
    google_client_id: str | None = Field(default=None, max_length=255)
    google_client_secret: SecretStr | None = None
    google_redirect_uri: str | None = Field(default=None, max_length=2048)

    microsoft_client_id: str | None = Field(default=None, max_length=255)
    microsoft_client_secret: SecretStr | None = None
    microsoft_redirect_uri: str | None = Field(default=None, max_length=2048)

    # Stripe is the purchase rail (FEAT-006, NFR-039). Consent is a hosted
    # payment-method setup rather than an OAuth code exchange, so there is no
    # client identifier: the platform secret key creates the setup session and
    # later charges and refunds the saved payment method. The webhook signing
    # secret verifies Stripe-Signature over the raw body. Card data never enters
    # the process, so no card value is configured here.
    stripe_secret_key: SecretStr | None = None
    stripe_webhook_secret: SecretStr | None = None
    stripe_redirect_uri: str | None = Field(default=None, max_length=2048)

    # Google Pub/Sub authenticates a push request with an OIDC JWT signed by a
    # Google service account. The connector validates the token's issuer,
    # audience, expiry, and signature against Google's published keys. The
    # audience is the value configured on the push subscription.
    google_webhook_audience: str | None = Field(default=None, max_length=2048)
    google_webhook_issuer: str = Field(default="https://accounts.google.com", max_length=255)
    google_jwks_url: str = Field(
        default="https://www.googleapis.com/oauth2/v3/certs",
        max_length=2048,
    )
    google_jwks_cache_seconds: int = Field(default=3600, ge=60, le=86_400)

    # Microsoft Graph includes the subscription's clientState in every change
    # notification. Verifying it is Microsoft's documented lifecycle check; the
    # graph does not sign the body or send a signature header.
    microsoft_webhook_client_state: SecretStr | None = None

    # JWT expiry and not-before checks allow a small clock skew.
    webhook_clock_skew_seconds: int = Field(default=60, ge=0, le=300)

    # A provider lifecycle notification is applied once. The replay window is
    # longer than any provider retry policy, so a late duplicate is still a no-op.
    webhook_replay_ttl_seconds: int = Field(default=604_800, ge=3600)

    # A vault deletion that fails after a committed revocation is retried from
    # this Redis queue; the grant is unusable in the meantime (NFR-035).
    vault_deletion_queue: str = Field(default="connector:vault:deletions", min_length=1)

    @field_validator("database_url")
    @classmethod
    def _validate_database_url(cls, value: SecretStr) -> SecretStr:
        url = value.get_secret_value()
        try:
            parsed = make_url(url)
        except ArgumentError as exc:  # pragma: no cover - pydantic wraps the error
            raise ValueError("CONNECTOR_DATABASE_URL is not a valid connection URL") from exc
        if parsed.drivername != "postgresql+asyncpg":
            raise ValueError("CONNECTOR_DATABASE_URL must use the postgresql+asyncpg driver")
        if not parsed.host or not parsed.database:
            raise ValueError("CONNECTOR_DATABASE_URL must name a host and a database")
        return value

    @field_validator("redis_url")
    @classmethod
    def _validate_redis_url(cls, value: SecretStr) -> SecretStr:
        url = value.get_secret_value()
        try:
            parsed = make_url(url)
        except ArgumentError as exc:  # pragma: no cover - pydantic wraps the error
            raise ValueError("CONNECTOR_REDIS_URL is not a valid connection URL") from exc
        if parsed.drivername not in {"redis", "rediss"}:
            raise ValueError("CONNECTOR_REDIS_URL must use the redis or rediss scheme")
        if not parsed.host:
            raise ValueError("CONNECTOR_REDIS_URL must name a host")
        return value

    @field_validator("vault_url")
    @classmethod
    def _validate_vault_url(cls, value: str) -> str:
        return _https_or_local(value, "CONNECTOR_VAULT_URL")

    @field_validator("google_redirect_uri", "microsoft_redirect_uri", "stripe_redirect_uri")
    @classmethod
    def _validate_redirect_uri(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _https_or_local(value, "provider redirect URI")

    @field_validator("google_webhook_audience")
    @classmethod
    def _validate_webhook_audience(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _https_or_local(value, "CONNECTOR_GOOGLE_WEBHOOK_AUDIENCE")

    @field_validator("google_jwks_url")
    @classmethod
    def _validate_jwks_url(cls, value: str) -> str:
        return _https_or_local(value, "CONNECTOR_GOOGLE_JWKS_URL")

    @field_validator("oauth_state_secret")
    @classmethod
    def _validate_state_secret(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < 32:
            raise ValueError("CONNECTOR_OAUTH_STATE_SECRET must be at least 32 characters")
        return value

    @field_validator("allowed_return_urls")
    @classmethod
    def _validate_return_urls(cls, value: str) -> str:
        entries = [item.strip() for item in value.split(",") if item.strip()]
        if not entries:
            raise ValueError("CONNECTOR_ALLOWED_RETURN_URLS must name at least one URL")
        for entry in entries:
            _https_or_local(entry, "CONNECTOR_ALLOWED_RETURN_URLS")
        return ",".join(entries)

    @property
    def return_url_allowlist(self) -> tuple[str, ...]:
        return tuple(item for item in self.allowed_return_urls.split(",") if item)

    def provider_credentials(self, provider: str) -> ProviderCredentials | None:
        """Return one provider's credentials, or ``None`` when incomplete."""
        if provider == "google":
            if not self.google_client_id or not self.google_client_secret:
                return None
            if not self.google_redirect_uri:
                return None
            return ProviderCredentials(
                client_id=self.google_client_id,
                client_secret=self.google_client_secret,
                redirect_uri=self.google_redirect_uri,
            )
        if provider == "microsoft":
            if not self.microsoft_client_id or not self.microsoft_client_secret:
                return None
            if not self.microsoft_redirect_uri:
                return None
            return ProviderCredentials(
                client_id=self.microsoft_client_id,
                client_secret=self.microsoft_client_secret,
                redirect_uri=self.microsoft_redirect_uri,
            )
        if provider == "stripe":
            if self.stripe_secret_key is None or not self.stripe_redirect_uri:
                return None
            # Stripe has no OAuth client identifier; the field is unused by the
            # adapter and never sent to Stripe.
            return ProviderCredentials(
                client_id="stripe",
                client_secret=self.stripe_secret_key,
                redirect_uri=self.stripe_redirect_uri,
            )
        return None


def _https_or_local(value: str, label: str) -> str:
    parsed = urlsplit(value)
    if parsed.scheme == "https":
        return value
    if parsed.scheme == "umbra":
        return value
    if parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1", "::1"}:
        return value
    raise ValueError(f"{label} must use HTTPS or a local development origin")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process settings, validated once."""
    return Settings()
