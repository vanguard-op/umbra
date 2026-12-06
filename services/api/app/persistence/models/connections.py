"""Connection table (FEAT-006, C-001, Screen 14).

One row per linked external account grant. ``token_ref`` is the opaque vault
reference the connectors service resolves; this service never stores token
material (architecture: token vault boundary). NFR-035 requires immediate token
deletion on revoke, so the column is nullable and is cleared in the same
transaction that records ``revoked_at``.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.persistence.base import Base
from app.persistence.models._common import enum_type, new_identifier, utcnow
from app.persistence.models.enums import ConnectionProvider, ConnectionStatus


class Connection(Base):
    """One external account grant an owner has linked."""

    __tablename__ = "connections"
    # The list query filters by owner and pages by ``connected_at`` descending
    # with the identifier as the tie-break, so one composite index serves it.
    __table_args__ = (
        Index("ix_connections_user_connected_at", "user_id", "connected_at", "id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    provider: Mapped[ConnectionProvider] = mapped_column(
        enum_type(ConnectionProvider, "connection_provider"), nullable=False
    )
    scopes: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[ConnectionStatus] = mapped_column(
        enum_type(ConnectionStatus, "connection_status"), nullable=False
    )
    # Opaque vault reference, never the token itself (C-001 sensitiveFields).
    token_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)
    connected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


__all__ = ["Connection"]
