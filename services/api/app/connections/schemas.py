"""Request and response schemas for connected accounts (C-001; FEAT-006, Screen 14).

The projections use the property names ``.contracts/schemas/Connection.json``
declares. ``ConnectionView`` deliberately omits ``tokenRef``: the vault reference
never leaves the server (C-001 sensitiveFields). Optional entity properties are
omitted from a response rather than sent as ``null``; unknown request fields are
rejected before domain logic runs.
"""

from __future__ import annotations

from datetime import UTC, datetime

from pydantic import (
    AnyHttpUrl,
    BaseModel,
    ConfigDict,
    field_validator,
    model_serializer,
)
from pydantic.alias_generators import to_camel

from app.persistence.models.enums import ConnectionProvider, ConnectionStatus


class _ResponseModel(BaseModel):
    """A response projection that drops unset optional entity properties."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        from_attributes=True,
        extra="forbid",
    )

    @model_serializer(mode="wrap")
    def _drop_unset(self, handler):
        data = handler(self)
        if isinstance(data, dict):
            return {key: value for key, value in data.items() if value is not None}
        return data


class ConnectionView(_ResponseModel):
    """One connection projection returned to clients, without ``tokenRef``."""

    id: str
    user_id: str
    provider: ConnectionProvider
    scopes: str
    status: ConnectionStatus
    connected_at: datetime
    revoked_at: datetime | None = None

    @field_validator("connected_at", "revoked_at")
    @classmethod
    def _as_utc(cls, value: datetime | None) -> datetime | None:
        """Normalize database timestamps; SQLite returns naive values."""
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)


class ConnectionPage(BaseModel):
    """A cursor page of the owner's connection projections."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )

    items: list[ConnectionView]
    next_cursor: str | None = None


class CreateConnectionAuthorizationRequest(BaseModel):
    """Body of ``createConnectionAuthorization``."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )

    provider: ConnectionProvider


class ConnectionAuthorization(_ResponseModel):
    """The provider consent URL the client opens in the system browser."""

    authorization_url: AnyHttpUrl
    expires_at: datetime


__all__ = [
    "ConnectionAuthorization",
    "ConnectionPage",
    "ConnectionView",
    "CreateConnectionAuthorizationRequest",
]
