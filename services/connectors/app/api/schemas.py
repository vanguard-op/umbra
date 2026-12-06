"""Request and response models for C-006.

Entity properties use the names ``.contracts/schemas/Connection.json`` declares.
``GrantView`` deliberately omits ``tokenRef``: the vault reference never crosses
the boundary. Unknown request fields are rejected before domain logic runs.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator, model_validator
from pydantic.alias_generators import to_camel

from app.db.repository import ConnectionRecord
from app.providers.base import ProviderEvent


class _Model(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
        extra="forbid",
    )


class ConnectionAuthorizationRequest(_Model):
    """Body of ``createConnectionAuthorization``."""

    owner_user_id: str
    provider: Literal["google", "microsoft", "stripe"]
    callback_url: str

    @field_validator("callback_url")
    @classmethod
    def _callback_url(cls, value: str) -> str:
        if len(value) > 2048:
            raise ValueError("callbackUrl is too long")
        return value


class AuthorizationHandoffModel(_Model):
    """The provider consent URL and its expiry."""

    authorization_url: str
    expires_at: datetime


class OAuthCallbackRequest(_Model):
    """The provider callback relayed by the API Gateway."""

    state: str
    code: str | None = None
    error: str | None = None
    error_description: str | None = None

    @model_validator(mode="after")
    def _code_or_error(self) -> OAuthCallbackRequest:
        if not self.code and not self.error:
            raise ValueError("a callback carries either a code or a provider error")
        return self


class GrantView(_Model):
    """Connection grant metadata; the vault reference is deliberately absent."""

    id: str
    user_id: str
    provider: Literal["google", "microsoft", "stripe"]
    scopes: str
    status: Literal["active", "revoked", "error"]
    connected_at: datetime
    revoked_at: datetime | None = None

    @field_validator("connected_at", "revoked_at")
    @classmethod
    def _as_utc(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)

    @classmethod
    def from_record(cls, record: ConnectionRecord) -> GrantView:
        return cls(
            id=record.id,
            userId=record.user_id,
            provider=record.provider,
            scopes=record.scopes,
            status=record.status,
            connectedAt=record.connected_at,
            revokedAt=record.revoked_at,
        )


class GrantList(_Model):
    """The owner's grants, including revoked grants retained for the log."""

    items: list[GrantView]


class OAuthCallbackResult(_Model):
    """The callback outcome and the browser return URL."""

    outcome: Literal["connected", "denied", "failed"]
    connection: GrantView | None = None
    redirect_url: str
    detail: str | None = None

    @model_validator(mode="after")
    def _connection_when_connected(self) -> OAuthCallbackResult:
        if self.outcome == "connected" and self.connection is None:
            raise ValueError("a connected outcome carries its connection")
        return self


class ProviderWebhook(_Model):
    """The provider webhook relayed by the API Gateway."""

    raw_body: str
    signature: str | None = None
    content_type: str | None = None
    received_at: datetime

    @field_validator("raw_body")
    @classmethod
    def _raw_body(cls, value: str) -> str:
        if not value:
            raise ValueError("rawBody is required")
        return value

    @field_validator("received_at")
    @classmethod
    def _received_at(cls, value: datetime) -> datetime:
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


class ProviderEventModel(_Model):
    """The normalized lifecycle event returned to the gateway."""

    provider: Literal["google", "microsoft", "stripe"]
    kind: Literal[
        "authorization_granted",
        "grant_revoked",
        "payment_method_expired",
        "payment_succeeded",
        "payment_failed",
        "authentication_completed",
        "authentication_abandoned",
        "authentication_expired",
        "refund_succeeded",
        "refund_failed",
        "dispute_opened",
    ]
    connection_id: str | None = None
    external_reference: str | None = None
    occurred_at: datetime
    reason: str | None = None

    @classmethod
    def from_event(cls, event: ProviderEvent) -> ProviderEventModel:
        return cls(
            provider=event.provider,
            kind=event.kind,
            connectionId=event.connection_id,
            externalReference=event.external_reference,
            occurredAt=event.occurred_at,
            reason=event.reason,
        )


class ProviderWebhookAck(_Model):
    """The acknowledgement returned to the gateway."""

    accepted: bool
    duplicate: bool
    event: ProviderEventModel | None = None


__all__ = [
    "AuthorizationHandoffModel",
    "ConnectionAuthorizationRequest",
    "GrantList",
    "GrantView",
    "OAuthCallbackRequest",
    "OAuthCallbackResult",
    "ProviderEventModel",
    "ProviderWebhook",
    "ProviderWebhookAck",
]
