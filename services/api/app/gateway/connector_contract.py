"""Wire models for the C-006 connector-service boundary (FEAT-006, NFR-040).

These models mirror the frozen connector contract exactly; entity properties keep
the names `.contracts/schemas/Action.json` and `Connection.json` declare. They
are the only shape this service sends to, or accepts from, `services/connectors`;
the connector's own models are never imported here. Provider tokens, card data,
and vault references never appear in any of them.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic.alias_generators import to_camel

from app.persistence.models.enums import ActionClass, TargetService

ExecutionStatus = Literal["executed", "authenticating", "failed"]
UndoStatus = Literal["undone", "failed"]
ProviderEventKind = Literal[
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
ConnectorProvider = Literal["google", "microsoft", "stripe"]
ConnectionStatusLiteral = Literal["active", "revoked", "error"]


class _Model(BaseModel):
    """A C-006 payload with the contract's camelCase properties."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )


class AuthenticationHandoffModel(_Model):
    """The provider-hosted step C-006 returns for a challenged purchase."""

    authentication_url: str = Field(min_length=1, max_length=2048)
    expires_at: datetime


class ConnectionAuthorizationRequestModel(_Model):
    """The owner and provider whose consent flow the connector starts."""

    owner_user_id: str = Field(min_length=1, max_length=36)
    provider: ConnectorProvider
    callback_url: str = Field(min_length=1, max_length=2048)


class ConnectionAuthorizationHandoffModel(_Model):
    """The signed provider consent URL C-006 returns with its expiry."""

    authorization_url: str = Field(min_length=1, max_length=2048)
    expires_at: datetime


class GrantViewModel(_Model):
    """One connector grant without the vault reference (C-006 GrantView)."""

    id: str = Field(min_length=1, max_length=36)
    user_id: str = Field(min_length=1, max_length=36)
    provider: ConnectorProvider
    scopes: str = Field(max_length=500)
    status: ConnectionStatusLiteral
    connected_at: datetime
    revoked_at: datetime | None = None

    @field_validator("connected_at", "revoked_at")
    @classmethod
    def _as_utc(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


class GrantListModel(_Model):
    """The owner's connector grants, including revoked grants."""

    items: list[GrantViewModel]


class ExecutionRequestModel(_Model):
    """One approved action sent for execution at its provider."""

    action_id: str = Field(min_length=1, max_length=36)
    owner_user_id: str = Field(min_length=1, max_length=36)
    connection_id: str = Field(min_length=1, max_length=36)
    category: ActionClass
    target_service: TargetService
    parameters: dict[str, Any]
    idempotency_key: str = Field(min_length=1, max_length=255)


class ExecutionResultModel(_Model):
    """The typed outcome of one provider call (C-006 ExecutionResult)."""

    status: ExecutionStatus
    external_reference: str | None = Field(default=None, max_length=512)
    reversible: bool
    failure_code: str | None = Field(default=None, max_length=64)
    failure_reason: str | None = Field(default=None, max_length=300)
    authentication: AuthenticationHandoffModel | None = None


class AuthenticationRequestModel(_Model):
    """The payment reference the connector resumes authentication for."""

    connection_id: str = Field(min_length=1, max_length=36)
    external_reference: str = Field(min_length=1, max_length=512)


class UndoRequestModel(_Model):
    """One executed action to reverse at its provider."""

    connection_id: str = Field(min_length=1, max_length=36)
    category: ActionClass
    target_service: TargetService
    external_reference: str = Field(min_length=1, max_length=512)
    idempotency_key: str = Field(min_length=1, max_length=255)


class UndoResultModel(_Model):
    """The typed outcome of one reversal (C-006 UndoResult)."""

    status: UndoStatus
    undo_reference: str | None = Field(default=None, max_length=255)
    failure_code: str | None = Field(default=None, max_length=64)
    failure_reason: str | None = Field(default=None, max_length=300)


class ProviderWebhookModel(_Model):
    """The provider request the gateway relays verbatim to the connector."""

    raw_body: str
    signature: str | None = Field(default=None, max_length=8192)
    content_type: str | None = Field(default=None, max_length=120)
    received_at: datetime

    @field_validator("received_at")
    @classmethod
    def _as_utc(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


class ProviderEventModel(_Model):
    """The normalized lifecycle event the connector returns for routing."""

    provider: ConnectorProvider
    kind: ProviderEventKind
    connection_id: str | None = Field(default=None, max_length=36)
    external_reference: str | None = Field(default=None, max_length=512)
    occurred_at: datetime
    reason: str | None = Field(default=None, max_length=300)

    @field_validator("occurred_at")
    @classmethod
    def _as_utc(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


class ProviderWebhookAckModel(_Model):
    """The connector's acknowledgement of one relayed provider event."""

    accepted: bool
    duplicate: bool
    event: ProviderEventModel | None = None


__all__ = [
    "AuthenticationHandoffModel",
    "AuthenticationRequestModel",
    "ConnectionAuthorizationHandoffModel",
    "ConnectionAuthorizationRequestModel",
    "ConnectionStatusLiteral",
    "ConnectorProvider",
    "ExecutionRequestModel",
    "ExecutionResultModel",
    "ExecutionStatus",
    "GrantListModel",
    "GrantViewModel",
    "ProviderEventKind",
    "ProviderEventModel",
    "ProviderWebhookAckModel",
    "ProviderWebhookModel",
    "UndoRequestModel",
    "UndoResultModel",
    "UndoStatus",
]
