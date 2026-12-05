"""NotificationPreference table (FEAT-012, C-001).

One preference row per owner: digest hour, allowed channels, and quiet hours.
"""

from __future__ import annotations

from sqlalchemy import CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.persistence.base import Base
from app.persistence.models._common import enum_type, new_identifier
from app.persistence.models.enums import NotificationChannel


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
