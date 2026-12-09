"""NotificationPreference, Digest, and DigestItem tables (FEAT-012, C-001).

One preference row per owner: digest hour, allowed channels, and quiet hours. A
digest records one period's activity build and delivery state; its items name the
threads, actions, and waiting approvals the digest lists by identifier so the
owner client reads the live text from the target instead of a stored copy
(C-001 revision 17, Screen 27). A digest and its items stay readable for 90 days
under NFR-042.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.persistence.base import Base
from app.persistence.models._common import enum_type, new_identifier, utcnow
from app.persistence.models.enums import (
    DigestItemCategory,
    DigestState,
    DigestTargetType,
    NotificationChannel,
)


class NotificationPreference(Base):
    """One owner's digest and quiet-hours settings."""

    __tablename__ = "notification_preferences"
    __table_args__ = (
        CheckConstraint("digest_hour >= 0 AND digest_hour <= 23", name="digest_hour_in_range"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    digest_hour: Mapped[int] = mapped_column(Integer, nullable=False)
    channels: Mapped[NotificationChannel] = mapped_column(
        enum_type(NotificationChannel, "notification_channel"), nullable=False
    )
    quiet_start: Mapped[str | None] = mapped_column(String(8), nullable=True)
    quiet_end: Mapped[str | None] = mapped_column(String(8), nullable=True)


class Digest(Base):
    """One activity summary built for an owner's digest period."""

    __tablename__ = "digests"
    __table_args__ = (
        # The list and the retry both read the owner's newest digest, so the
        # owner and period are indexed together (FEAT-012, Screen 27).
        Index("ix_digests_user_id_period_end", "user_id", "period_end"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    state: Mapped[DigestState] = mapped_column(
        enum_type(DigestState, "digest_state"), nullable=False
    )
    # Null while held or failed, or when no allowed channel accepted the digest.
    delivered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class DigestItem(Base):
    """One thread, action, or waiting approval a digest lists by identifier."""

    __tablename__ = "digest_items"
    __table_args__ = (
        UniqueConstraint(
            "digest_id",
            "category",
            "target_type",
            "target_id",
            name="uq_digest_items_digest_target",
        ),
        Index("ix_digest_items_digest_id", "digest_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    digest_id: Mapped[str] = mapped_column(
        ForeignKey("digests.id", ondelete="CASCADE"), nullable=False
    )
    category: Mapped[DigestItemCategory] = mapped_column(
        enum_type(DigestItemCategory, "digest_item_category"), nullable=False
    )
    target_type: Mapped[DigestTargetType] = mapped_column(
        enum_type(DigestTargetType, "digest_target_type"), nullable=False
    )
    target_id: Mapped[str] = mapped_column(String(36), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
