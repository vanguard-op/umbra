"""User and Shadow tables (``docs/Umbra/schema.md``; C-001).

Identity owns the account holder, the one shadow each owner has, and the profile
photo reference. The photo bytes live in the object store; the row stores only the
authenticated reference (NFR-038).
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.persistence.base import Base
from app.persistence.models._common import enum_type, new_identifier, utcnow
from app.persistence.models.enums import (
    ShadowStatus,
    ShadowTone,
    UserLocale,
    UserRole,
    UserStatus,
)


class User(Base):
    """One human account holder, either an owner or a staff member."""

    __tablename__ = "users"
    __table_args__ = (Index("ix_users_status", "status"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    display_name: Mapped[str] = mapped_column(String(80), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True)
    photo_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    locale: Mapped[UserLocale] = mapped_column(enum_type(UserLocale, "user_locale"), nullable=False)
    role: Mapped[UserRole] = mapped_column(enum_type(UserRole, "user_role"), nullable=False)
    age_attested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[UserStatus] = mapped_column(enum_type(UserStatus, "user_status"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    shadow: Mapped[Shadow | None] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Shadow(Base):
    """The persistent agent that represents one owner."""

    __tablename__ = "shadows"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    name: Mapped[str] = mapped_column(String(40), nullable=False)
    tone: Mapped[ShadowTone] = mapped_column(enum_type(ShadowTone, "shadow_tone"), nullable=False)
    status: Mapped[ShadowStatus] = mapped_column(
        enum_type(ShadowStatus, "shadow_status"), nullable=False
    )
    model_version: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    user: Mapped[User] = relationship(back_populates="shadow")
