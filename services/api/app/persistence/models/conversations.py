"""Conversation tables: Thread, ThreadParticipant, Message (FEAT-004, C-001).

``Thread.lastMessageAt`` is deliberately denormalized so the conversation list
reads without scanning messages. A shadow message always carries its disclosure
label; the database refuses a malformed sender shape (C-001).
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.persistence.base import Base
from app.persistence.models._common import enum_type, new_identifier, utcnow
from app.persistence.models.enums import (
    DisclosureState,
    MessageHoldCategory,
    MessageHoldStatus,
    MessageStatus,
    ParticipantRole,
    SenderType,
    ThreadKind,
    ThreadProposalStatus,
    ThreadStatus,
)


class Thread(Base):
    """One conversation between two shadows or between an owner and a shadow."""

    __tablename__ = "threads"
    __table_args__ = (
        Index("ix_threads_status", "status"),
        Index("ix_threads_last_message_at", "last_message_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    kind: Mapped[ThreadKind] = mapped_column(enum_type(ThreadKind, "thread_kind"), nullable=False)
    status: Mapped[ThreadStatus] = mapped_column(
        enum_type(ThreadStatus, "thread_status"), nullable=False
    )
    # Every cause holding delivery: an owner's pause, a safety review, or an
    # unavailable model provider. status is paused while the list is non-empty
    # (FEAT-004, C-001 revision 14).
    pause_causes: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    paused_by_user_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    paused_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    disclosure_state: Mapped[DisclosureState] = mapped_column(
        enum_type(DisclosureState, "disclosure_state"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    last_message_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    # The moment the thread entered closed, written once by whichever transition
    # ended it and never moved; null while the thread is active or paused
    # (C-001 revision 19, FEAT-004).
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class ThreadParticipant(Base):
    """One person's membership in one thread."""

    __tablename__ = "thread_participants"
    __table_args__ = (
        UniqueConstraint("thread_id", "user_id", name="uq_thread_participants_thread_user"),
        Index("ix_thread_participants_user_id", "user_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    thread_id: Mapped[str] = mapped_column(
        ForeignKey("threads.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    role: Mapped[ParticipantRole] = mapped_column(
        enum_type(ParticipantRole, "participant_role"), nullable=False
    )
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )


class Message(Base):
    """One message in a thread, sent by a human, a shadow, or the system."""

    __tablename__ = "messages"
    __table_args__ = (
        CheckConstraint(
            "(sender_type = 'human' AND sender_user_id IS NOT NULL "
            "AND sender_shadow_id IS NULL) "
            "OR (sender_type = 'shadow' AND sender_shadow_id IS NOT NULL "
            "AND sender_user_id IS NULL) "
            "OR (sender_type = 'system' AND sender_user_id IS NULL "
            "AND sender_shadow_id IS NULL)",
            name="sender_matches_type",
        ),
        Index("ix_messages_thread_created_at", "thread_id", "created_at"),
        Index("ix_messages_sender_user_id", "sender_user_id"),
        Index("ix_messages_sender_shadow_id", "sender_shadow_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    thread_id: Mapped[str] = mapped_column(
        ForeignKey("threads.id", ondelete="CASCADE"), nullable=False
    )
    sender_type: Mapped[SenderType] = mapped_column(
        enum_type(SenderType, "sender_type"), nullable=False
    )
    sender_user_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    sender_shadow_id: Mapped[str | None] = mapped_column(
        ForeignKey("shadows.id", ondelete="SET NULL"), nullable=True
    )
    body: Mapped[str] = mapped_column(String(4000), nullable=False)
    disclosure_label: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[MessageStatus] = mapped_column(
        enum_type(MessageStatus, "message_status"), nullable=False
    )
    # What extraction did with the owner statement this reply answers:
    # proposed, nothing_extracted, or limited; null when no extraction ran or
    # the reply predates the outcome (FEAT-002, C-001 revision 17).
    memory_outcome: Mapped[str | None] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )


class ThreadProposal(Base):
    """One thread the owner's shadow proposes to open with a friend (FEAT-004).

    The owner decides before anything leaves the owner's side; a confirmed
    proposal names the thread it opened, while a cancelled one opened nothing
    (C-001 revision 21, Screen 8).
    """

    __tablename__ = "thread_proposals"
    __table_args__ = (
        Index("ix_thread_proposals_owner_created", "owner_user_id", "created_at"),
        Index("ix_thread_proposals_friendship_id", "friendship_id"),
        Index("ix_thread_proposals_status", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    owner_user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    friendship_id: Mapped[str] = mapped_column(
        ForeignKey("friendships.id", ondelete="CASCADE"), nullable=False
    )
    recipient_user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    draft_body: Mapped[str] = mapped_column(String(4000), nullable=False)
    status: Mapped[ThreadProposalStatus] = mapped_column(
        enum_type(ThreadProposalStatus, "thread_proposal_status"), nullable=False
    )
    thread_id: Mapped[str | None] = mapped_column(
        ForeignKey("threads.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
    decided_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class MessageHold(Base):
    """One safety hold on a message the delivery gate withheld (FEAT-011).

    The hold is the review record a Trust and Safety reviewer clears or blocks
    by identifier; the message it names stays visible to its sender with the
    category, score, and reason the hold carries.
    """

    __tablename__ = "message_holds"
    __table_args__ = (
        CheckConstraint(
            "severity IS NULL OR (severity >= 0 AND severity <= 1)",
            name="severity_in_range",
        ),
        UniqueConstraint("message_id", name="uq_message_holds_message_id"),
        Index("ix_message_holds_status", "status"),
        Index("ix_message_holds_reviewed_by_user_id", "reviewed_by_user_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_identifier)
    message_id: Mapped[str] = mapped_column(
        ForeignKey("messages.id", ondelete="CASCADE"), nullable=False
    )
    category: Mapped[MessageHoldCategory] = mapped_column(
        enum_type(MessageHoldCategory, "message_hold_category"), nullable=False
    )
    severity: Mapped[float | None] = mapped_column(Float(), nullable=True)
    reason: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[MessageHoldStatus] = mapped_column(
        enum_type(MessageHoldStatus, "message_hold_status"), nullable=False
    )
    reviewed_by_user_id: Mapped[str | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utcnow
    )
