"""Configuration for connected-account authorization (FEAT-006, C-001).

Only the values the consent request needs live here: each provider's public
client identifier, registered redirect URI, and requested scopes. Provider
client secrets and token material belong to ``services/connectors`` and its
vault; they are never read by this service and never have a default (NFR-017).

A provider with any of those three values missing is reported as unavailable on
``createConnectionAuthorization`` rather than handed a fabricated consent URL.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.persistence.models.enums import ConnectionProvider


@dataclass(frozen=True)
class ProviderAuthorizationConfig:
    """Everything the system-browser consent URL needs for one provider."""

    client_id: str
    authorization_endpoint: str
    redirect_uri: str
    scopes: str
    extra_parameters: dict[str, str]


class ConnectionSettings(BaseSettings):
    """Process configuration for provider consent requests."""

    model_config = SettingsConfigDict(
        env_prefix="CONNECTIONS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Client identifiers are public values; the matching secrets stay in the
    # connectors service's managed secret store.
    google_client_id: str | None = None
    google_redirect_uri: str | None = None
    google_scopes: str | None = None
    google_authorization_endpoint: str = "https://accounts.google.com/o/oauth2/v2/auth"

    microsoft_client_id: str | None = None
    microsoft_redirect_uri: str | None = None
    microsoft_scopes: str | None = None
    microsoft_authorization_endpoint: str = (
        "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
    )

    # The envelope's lifetime for an outstanding consent request. The callback
    # that consumes it belongs to the connectors service.
    authorization_ttl_seconds: int = Field(default=600, ge=60, le=3600)

    @field_validator(
        "google_authorization_endpoint",
        "microsoft_authorization_endpoint",
    )
    @classmethod
    def _validate_endpoint(cls, value: str) -> str:
        if not value.startswith(("https://", "http://localhost")):
            raise ValueError("provider authorization endpoints must use HTTPS")
        return value

    @field_validator("google_redirect_uri", "microsoft_redirect_uri")
    @classmethod
    def _validate_redirect_uri(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not value.startswith(("https://", "http://localhost")):
            raise ValueError("provider redirect URIs must use HTTPS")
        return value

    def provider_config(self, provider: ConnectionProvider) -> ProviderAuthorizationConfig | None:
        """Return the consent configuration, or ``None`` when it is incomplete."""
        if provider is ConnectionProvider.GOOGLE:
            client_id = self.google_client_id
            redirect_uri = self.google_redirect_uri
            scopes = self.google_scopes
            endpoint = self.google_authorization_endpoint
            # Offline access is what returns a refresh token to the callback.
            extra = {"access_type": "offline", "prompt": "consent"}
        elif provider is ConnectionProvider.MICROSOFT:
            client_id = self.microsoft_client_id
            redirect_uri = self.microsoft_redirect_uri
            scopes = self.microsoft_scopes
            endpoint = self.microsoft_authorization_endpoint
            extra = {"response_mode": "query"}
        else:  # pragma: no cover - ConnectionProvider is closed
            return None

        if not client_id or not redirect_uri or not scopes or not scopes.strip():
            return None
        return ProviderAuthorizationConfig(
            client_id=client_id,
            authorization_endpoint=endpoint,
            redirect_uri=redirect_uri,
            scopes=scopes.strip(),
            extra_parameters=extra,
        )


@lru_cache(maxsize=1)
def get_connection_settings() -> ConnectionSettings:
    """Return the connection configuration, validated once per process."""
    return ConnectionSettings()


__all__ = [
    "ConnectionSettings",
    "ProviderAuthorizationConfig",
    "get_connection_settings",
]
