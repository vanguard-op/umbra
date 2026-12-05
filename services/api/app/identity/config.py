"""Configuration for the identity surface.

The gateway's validated ``Settings`` owns database and Redis connectivity. The
values this module alone consumes — WebAuthn relying-party identity, the
short-lived record lifetimes, the mail transport, and the object-store credential
for profile photos — live here so the identity module can be wired without a
second edit to the shared gateway settings.

Secrets have no default (NFR-017). A missing secret surfaces as an unavailable
dependency on the request that needs it, never as a silently empty credential.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class IdentitySettings(BaseSettings):
    """Process configuration for passkeys, one-time codes, mail, and photos."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # WebAuthn relying-party identity. The defaults describe a local development
    # origin; a provisioned environment sets the deployed host and origins.
    webauthn_rp_id: str = Field(default="localhost", min_length=1, max_length=253)
    webauthn_rp_name: str = Field(default="Umbra", min_length=1, max_length=64)
    webauthn_allowed_origins: str = "http://localhost:3000,http://localhost:8080"

    # Short-lived record lifetimes. The specification fixes the access and refresh
    # token lifetimes (NFR-019); these are the operational windows around them.
    challenge_ttl_seconds: int = Field(default=300, ge=30, le=900)
    attestation_ttl_seconds: int = Field(default=900, ge=60, le=3600)
    email_code_ttl_seconds: int = Field(default=600, ge=60, le=1800)
    email_code_max_attempts: int = Field(default=5, ge=1, le=10)

    # Shadows are created before the owner names them; the pinned model version they
    # carry until the first reply is deployment configuration, not a schema value.
    shadow_model_version: str = Field(default="unset", min_length=1, max_length=128)

    # Mail transport. ``smtp_url`` carries a credential, so it has no default.
    email_from: str = Field(default="no-reply@umbra.app", min_length=3, max_length=320)
    smtp_url: SecretStr | None = None

    # S3-compatible object store for profile photos (NFR-038). Credentials have no
    # default; the local Compose stack supplies development values through .env.
    s3_endpoint_url: str | None = None
    s3_region: str = "us-east-1"
    s3_bucket: str | None = None
    s3_access_key_id: SecretStr | None = None
    s3_secret_access_key: SecretStr | None = None
    s3_force_path_style: bool = True

    # Public auth routes are throttled per client address before any lookup.
    public_rate_limit: int = Field(default=20, ge=1, le=600)
    public_rate_window_seconds: int = Field(default=60, ge=1, le=3600)

    @field_validator("webauthn_allowed_origins")
    @classmethod
    def _split_origins(cls, value: str) -> str:
        origins = [item.strip() for item in value.split(",") if item.strip()]
        if not origins:
            raise ValueError("WEBAUTHN_ALLOWED_ORIGINS must name at least one origin")
        return ",".join(origins)

    @property
    def allowed_origins(self) -> tuple[str, ...]:
        return tuple(self.webauthn_allowed_origins.split(","))


@lru_cache(maxsize=1)
def get_identity_settings() -> IdentitySettings:
    """Return the identity configuration, validated once per process."""
    return IdentitySettings()
