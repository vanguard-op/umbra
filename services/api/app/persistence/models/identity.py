"""User, PasskeyCredential, and Shadow tables (``docs/Umbra/schema.md``; C-001).

Identity owns the account holder, the WebAuthn passkeys registered to it, the one
shadow each owner has, and the profile photo reference. A passkey that has never
completed a sign-in carries its registration time as ``last_used_at``
(FEAT-001, NFR-013). The photo bytes live in the object store; the row stores only
the authenticated reference (NFR-038).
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
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.persistence.base import Base
from app.persistence.models._common import enum_type, new_identifier, utcnow
from app.persistence.models.enums import (
    EmojiUse,
    ReplyLength,
    ShadowFormality,
    ShadowStatus,
    ShadowTone,
    UserLocale,
    UserRole,
    UserStatus,
)

# C-001 revision 3: a new account starts at Etc/UTC until Profile Setup or
# Settings records the device zone.
DEFAULT_TIME_ZONE = "Etc/UTC"


class User(Base):
    """One human account holder, either an owner or a staff member."""

    __tablename__ = "users"
    __table_args__ = (Index("ix_users_status", "status"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    display_name: Mapped[str] = mapped_column(String(80), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True)
    photo_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    locale: Mapped[UserLocale] = mapped_column(enum_type(UserLocale, "user_locale"), nullable=False)
    # FEAT-001, FEAT-005, FEAT-012: the IANA zone digest and quiet hours use.
    time_zone: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default=DEFAULT_TIME_ZONE,
        server_default=DEFAULT_TIME_ZONE,
    )
    role: Mapped[UserRole] = mapped_column(enum_type(UserRole, "user_role"), nullable=False)
    # Null until the adult attestation is recorded; a pending account has no time.
    age_attested_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    status: Mapped[UserStatus] = mapped_column(enum_type(UserStatus, "user_status"), nullable=False)
    # FEAT-001, FEAT-015, NFR-031: the request time plus the 30-day removal
    # window; null when no deletion is pending. Owner-visible only.
    deletion_scheduled_for: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    shadow: Mapped[Shadow | None] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    passkeys: Mapped[list[PasskeyCredential]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class PasskeyCredential(Base):
    """One WebAuthn passkey an owner has registered for sign-in."""

    __tablename__ = "passkey_credentials"
    __table_args__ = (
        UniqueConstraint("credential_id", name="uq_passkey_credentials_credential_id"),
        CheckConstraint(
            "signature_counter >= 0",
            name="counter_non_negative",
        ),
        Index("ix_passkey_credentials_user_id", "user_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    credential_id: Mapped[str] = mapped_column(String(2048), nullable=False)
    public_key: Mapped[str] = mapped_column(String(2048), nullable=False)
    signature_counter: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    transports: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    last_used_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    user: Mapped[User] = relationship(back_populates="passkeys")


class Shadow(Base):
    """The persistent agent that represents one owner."""

    __tablename__ = "shadows"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    name: Mapped[str] = mapped_column(String(40), nullable=False)
    tone: Mapped[ShadowTone] = mapped_column(enum_type(ShadowTone, "shadow_tone"), nullable=False)
    formality: Mapped[ShadowFormality] = mapped_column(
        enum_type(ShadowFormality, "shadow_formality"),
        nullable=False,
        default=ShadowFormality.NEUTRAL,
    )
    reply_length: Mapped[ReplyLength] = mapped_column(
        enum_type(ReplyLength, "reply_length"),
        nullable=False,
        default=ReplyLength.BALANCED,
    )
    emoji_use: Mapped[EmojiUse] = mapped_column(
        enum_type(EmojiUse, "emoji_use"),
        nullable=False,
        default=EmojiUse.SPARING,
    )
    status: Mapped[ShadowStatus] = mapped_column(
        enum_type(ShadowStatus, "shadow_status"), nullable=False
    )
    model_version: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )

    user: Mapped[User] = relationship(back_populates="shadow")
