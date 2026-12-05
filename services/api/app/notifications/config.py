"""Configuration for the notification surface.

The gateway owns database and Redis connectivity. The values this module alone
consumes — the transactional email transport, the public invite-link template, and
the delivery budgets — live here so notifications can be wired without a second
edit to the shared gateway settings.

The SMTP URL carries a credential and has no default (NFR-017); a missing secret
leaves the email channel unconfigured rather than silently empty.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class NotificationSettings(BaseSettings):
    """Process configuration for notification delivery."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    email_from: str = Field(default="no-reply@umbra.app", min_length=3, max_length=320)
    smtp_url: SecretStr | None = None

    # The invite link the recipient's client opens. A deployed environment sets
    # its public origin; the placeholder must survive formatting with the token.
    invite_link_template: str = Field(default="http://localhost:3000/invite/{token}")

    # NFR-004 allows one second for a push prompt; email may take longer without
    # missing a prompt budget, because it is the fallback channel.
    push_timeout_seconds: float = Field(default=1.0, ge=0.1, le=5.0)
    email_timeout_seconds: float = Field(default=5.0, ge=0.1, le=30.0)

    @field_validator("invite_link_template")
    @classmethod
    def _validate_link_template(cls, value: str) -> str:
        try:
            rendered = value.format(token="probe")
        except (KeyError, IndexError, ValueError) as exc:
            raise ValueError("INVITE_LINK_TEMPLATE must accept a {token} placeholder") from exc
        if "probe" not in rendered:
            raise ValueError("INVITE_LINK_TEMPLATE must contain {token}")
        return value


@lru_cache(maxsize=1)
def get_notification_settings() -> NotificationSettings:
    """Return the notification configuration, validated once per process."""
    return NotificationSettings()


__all__ = ["NotificationSettings", "get_notification_settings"]
