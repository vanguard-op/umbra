"""Friend graph tables: Friendship, Invite, FriendGroup, FriendGroupMember, Block.

The graph stores consent per direction (NFR-019, C-001): a Friendship row is the
consent record, an Invite is a single-use resolution into one, and a Block
supersedes consent without deleting the social history.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.persistence.base import Base
from app.persistence.models._common import enum_type, new_identifier, utcnow
from app.persistence.models.enums import (
    EmojiUse,
    FriendshipStatus,
    InviteStatus,
    ReplyLength,
    ShadowConsent,
    ShadowFormality,
    ShadowTone,
)


class Friendship(Base):
    """A consented connection between two owners that controls shadow contact."""

    __tablename__ = "friendships"
    __table_args__ = (
        UniqueConstraint(
            "requester_id", "addressee_id", name="uq_friendships_requester_addressee"
        ),
        CheckConstraint("requester_id <> addressee_id", name="distinct_parties"),
        Index("ix_friendships_addressee_id", "addressee_id"),
        Index("ix_friendships_status", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    requester_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    addressee_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    status: Mapped[FriendshipStatus] = mapped_column(
        enum_type(FriendshipStatus, "friendship_status"), nullable=False
    )
    shadow_consent: Mapped[ShadowConsent] = mapped_column(
        enum_type(ShadowConsent, "shadow_consent"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class FriendshipVoice(Base):
    """One owner's voice override for one friendship (FEAT-013; Screen 9).

    The override belongs to the owner whose shadow speaks, not to the friendship
    as a shared setting: the other participant can never read or change this row,
    and the unique pair keeps at most one override per owner and friendship.
    """

    __tablename__ = "friendship_voices"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "friendship_id", name="uq_friendship_voices_user_friendship"
        ),
        Index("ix_friendship_voices_friendship_id", "friendship_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    friendship_id: Mapped[str] = mapped_column(
        ForeignKey("friendships.id", ondelete="CASCADE"), nullable=False
    )
    tone: Mapped[ShadowTone] = mapped_column(enum_type(ShadowTone, "shadow_tone"), nullable=False)
    formality: Mapped[ShadowFormality] = mapped_column(
        enum_type(ShadowFormality, "shadow_formality"), nullable=False
    )
    reply_length: Mapped[ReplyLength] = mapped_column(
        enum_type(ReplyLength, "reply_length"), nullable=False
    )
    emoji_use: Mapped[EmojiUse] = mapped_column(
        enum_type(EmojiUse, "emoji_use"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )


class Invite(Base):
    """One single-use, expiring link that resolves into a pending Friendship."""

    __tablename__ = "invites"
    __table_args__ = (
        Index("ix_invites_owner_id", "owner_id"),
        Index("ix_invites_status_expires_at", "status", "expires_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    owner_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    token_hash: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    invited_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    status: Mapped[InviteStatus] = mapped_column(
        enum_type(InviteStatus, "invite_status"), nullable=False
    )
    friendship_id: Mapped[str | None] = mapped_column(
        ForeignKey("friendships.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class FriendGroup(Base):
    """A named set of friends that shares one policy scope."""

    __tablename__ = "friend_groups"
    __table_args__ = (Index("ix_friend_groups_owner_id", "owner_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    owner_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(60), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )


class FriendGroupMember(Base):
    """One friend's membership in one group."""

    __tablename__ = "friend_group_members"
    __table_args__ = (
        UniqueConstraint("group_id", "user_id", name="uq_friend_group_members_group_user"),
        Index("ix_friend_group_members_user_id", "user_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    group_id: Mapped[str] = mapped_column(
        ForeignKey("friend_groups.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    added_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )


class Block(Base):
    """One person's block against another person."""

    __tablename__ = "blocks"
    __table_args__ = (
        UniqueConstraint("user_id", "blocked_user_id", name="uq_blocks_user_blocked_user"),
        CheckConstraint("user_id <> blocked_user_id", name="distinct_parties"),
        Index("ix_blocks_blocked_user_id", "blocked_user_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    blocked_user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
