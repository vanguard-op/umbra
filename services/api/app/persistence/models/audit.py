"""AuditEvent table (NFR-021, FEAT-011 AC5).

Rows are append-only; the audit module owns the single write path and never
issues an update, delete, or merge. ``actor_id`` is a plain string because the
system role has no user row.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.persistence.base import Base
from app.persistence.models._common import enum_type, new_identifier, utcnow
from app.persistence.models.enums import ActorRole, AuditTargetType


class AuditEvent(Base):
    """One append-only record of a privileged or agent action."""

    __tablename__ = "audit_events"
    __table_args__ = (
        CheckConstraint("length(reason) > 0", name="reason_not_empty"),
        Index("ix_audit_events_created_at", "created_at"),
        Index("ix_audit_events_actor_id", "actor_id"),
        Index("ix_audit_events_target", "target_type", "target_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    actor_id: Mapped[str] = mapped_column(String(36), nullable=False)
    actor_role: Mapped[ActorRole] = mapped_column(
        enum_type(ActorRole, "actor_role"), nullable=False
    )
    action: Mapped[str] = mapped_column(String(120), nullable=False)
    target_type: Mapped[AuditTargetType] = mapped_column(
        enum_type(AuditTargetType, "audit_target_type"), nullable=False
    )
    target_id: Mapped[str] = mapped_column(String(36), nullable=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
