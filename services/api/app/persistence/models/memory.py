"""ShadowMemory table (FEAT-002, C-001).

The row holds the remembered statement and its lifecycle. The source links are
``SET NULL``: deleting the source message or thread clears only the link the
schema names and leaves the statement in place (FEAT-002). The embedding is not a
column: it lives in the memory vector index keyed by memory id, so deleting a
memory excludes it from retrieval immediately (NFR-032).
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Float, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.persistence.base import Base
from app.persistence.models._common import enum_type, new_identifier, utcnow
from app.persistence.models.enums import MemoryKind, MemoryStatus


class ShadowMemory(Base):
    """One fact, preference, boundary, or relationship note the shadow may use."""

    __tablename__ = "shadow_memories"
    __table_args__ = (
        CheckConstraint(
            "confidence >= 0 AND confidence <= 1", name="confidence_between_zero_and_one"
        ),
        Index("ix_shadow_memories_shadow_status", "shadow_id", "status"),
        Index("ix_shadow_memories_source_thread_id", "source_thread_id"),
        Index("ix_shadow_memories_source_message_id", "source_message_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    shadow_id: Mapped[str] = mapped_column(
        ForeignKey("shadows.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[MemoryKind] = mapped_column(enum_type(MemoryKind, "memory_kind"), nullable=False)
    content: Mapped[str] = mapped_column(String(500), nullable=False)
    source_thread_id: Mapped[str | None] = mapped_column(
        ForeignKey("threads.id", ondelete="SET NULL"), nullable=True
    )
    source_message_id: Mapped[str | None] = mapped_column(
        ForeignKey("messages.id", ondelete="SET NULL"), nullable=True
    )
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[MemoryStatus] = mapped_column(
        enum_type(MemoryStatus, "memory_status"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )
