"""ORM mapping for connector-owned connection metadata (Connection, C-006).

The table carries no access token, refresh token, authorization code, or
ciphertext column. ``token_ref`` is an opaque vault reference and is cleared on
revocation. The table is named ``connector_connections`` so the connector can
share the development PostgreSQL instance with the API gateway, which owns the
canonical ``connections`` projection of the same schema entity.
"""

from __future__ import annotations

import enum
import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime, Enum, MetaData, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class ConnectionProvider(enum.StrEnum):
    """External account provider."""

    GOOGLE = "google"
    MICROSOFT = "microsoft"
    STRIPE = "stripe"


class ConnectionStatus(enum.StrEnum):
    """Grant state."""

    ACTIVE = "active"
    REVOKED = "revoked"
    ERROR = "error"


def utcnow() -> datetime:
    return datetime.now(UTC)


class Connection(Base):
    """One connected-account grant the connector owns."""

    __tablename__ = "connector_connections"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    provider: Mapped[ConnectionProvider] = mapped_column(
        Enum(
            ConnectionProvider,
            name="connector_connection_provider",
            native_enum=False,
            create_constraint=True,
            values_callable=lambda members: [member.value for member in members],
        ),
        nullable=False,
    )
    scopes: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[ConnectionStatus] = mapped_column(
        Enum(
            ConnectionStatus,
            name="connector_connection_status",
            native_enum=False,
            create_constraint=True,
            values_callable=lambda members: [member.value for member in members],
        ),
        nullable=False,
    )
    token_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)
    connected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


__all__ = [
    "Base",
    "Connection",
    "ConnectionProvider",
    "ConnectionStatus",
    "utcnow",
]
