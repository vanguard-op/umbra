"""Async SQLAlchemy access for conversations (C-001, C-005; FEAT-004).

Every query that returns an owner-scoped thread filters by the caller's
identifier in SQL. Thread rows are only read through this repository, which is the
single place the conversation tables are queried. The build has no identity,
friendship, or action read service yet, so the projections a conversation view
needs (participant display names, the running shadow, the friendship consent
record, blocks) are read here and cannot write their tables; a boundary follow-up
will route those reads through the owning modules.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import and_, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.conversations.models import Message, Thread, ThreadParticipant
from app.conversations.pagination import decode_cursor
from app.persistence.models.enums import (
    DisclosureState,
    FriendshipStatus,
    MessageStatus,
    ParticipantRole,
    SenderType,
    ShadowConsent,
    ThreadKind,
    ThreadStatus,
)
from app.persistence.models.identity import Shadow, User
from app.persistence.models.social import Block, FriendGroup, FriendGroupMember, Friendship

# A takeover has no column on Thread (C-001 says so explicitly), so the owner's
# takeover is recorded as a system message both participants can read. The label
# is the stable marker this module uses to stop the shadow replying afterwards.
TAKEOVER_LABEL = "Human takeover"

_OPEN_STATUSES = (ThreadStatus.ACTIVE, ThreadStatus.PAUSED)


def _apply_cursor(
    statement: object,
    *,
    timestamp_column: object,
    identifier_column: object,
    cursor: str | None,
) -> object:
    if cursor is None:
        return statement
    timestamp, identifier = decode_cursor(cursor)
    return statement.where(
        or_(
            timestamp_column < timestamp,
            and_(timestamp_column == timestamp, identifier_column < identifier),
        )
    )


def _like_pattern(query: str) -> str:
    """Escape LIKE metacharacters so a search term matches literally."""
    escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


async def get_thread(session: AsyncSession, thread_id: str) -> Thread | None:
    return await session.get(Thread, thread_id)


async def get_thread_for_participant(
    session: AsyncSession, *, thread_id: str, user_id: str
) -> Thread | None:
    """Return a thread only when the caller participates in it."""
    return await session.scalar(
        select(Thread)
        .join(ThreadParticipant, ThreadParticipant.thread_id == Thread.id)
        .where(Thread.id == thread_id, ThreadParticipant.user_id == user_id)
    )


async def get_thread_for_update(
    session: AsyncSession, *, thread_id: str, user_id: str
) -> Thread | None:
    """Lock a thread row for a state-changing write."""
    return await session.scalar(
        select(Thread)
        .join(ThreadParticipant, ThreadParticipant.thread_id == Thread.id)
        .where(Thread.id == thread_id, ThreadParticipant.user_id == user_id)
        .with_for_update()
    )


async def list_threads(
    session: AsyncSession,
    *,
    user_id: str,
    status: ThreadStatus | None,
    kind: ThreadKind | None,
    query: str | None,
    cursor: str | None,
    limit: int,
) -> list[Thread]:
    statement = (
        select(Thread)
        .join(ThreadParticipant, ThreadParticipant.thread_id == Thread.id)
        .where(ThreadParticipant.user_id == user_id)
        .order_by(Thread.last_message_at.desc(), Thread.id.desc())
        .limit(limit + 1)
    )
    if status is not None:
        statement = statement.where(Thread.status == status)
    if kind is not None:
        statement = statement.where(Thread.kind == kind)
    if query:
        pattern = _like_pattern(query)
        friend_match = exists(
            select(ThreadParticipant.id)
            .join(User, User.id == ThreadParticipant.user_id)
            .where(
                ThreadParticipant.thread_id == Thread.id,
                ThreadParticipant.user_id != user_id,
                User.display_name.ilike(pattern, escape="\\"),
            )
        )
        message_match = exists(
            select(Message.id).where(
                Message.thread_id == Thread.id,
                Message.body.ilike(pattern, escape="\\"),
            )
        )
        statement = statement.where(or_(friend_match, message_match))
    statement = _apply_cursor(
        statement,
        timestamp_column=Thread.last_message_at,
        identifier_column=Thread.id,
        cursor=cursor,
    )
    return list((await session.scalars(statement)).all())


async def list_participants(
    session: AsyncSession, thread_id: str
) -> list[ThreadParticipant]:
    statement = (
        select(ThreadParticipant)
        .where(ThreadParticipant.thread_id == thread_id)
        .order_by(ThreadParticipant.joined_at.asc(), ThreadParticipant.id.asc())
    )
    return list((await session.scalars(statement)).all())


async def get_participant(
    session: AsyncSession, *, thread_id: str, user_id: str
) -> ThreadParticipant | None:
    return await session.scalar(
        select(ThreadParticipant).where(
            ThreadParticipant.thread_id == thread_id,
            ThreadParticipant.user_id == user_id,
        )
    )


async def get_users(session: AsyncSession, user_ids: set[str]) -> dict[str, User]:
    if not user_ids:
        return {}
    rows = (await session.scalars(select(User).where(User.id.in_(user_ids)))).all()
    return {user.id: user for user in rows}


async def get_user(session: AsyncSession, user_id: str) -> User | None:
    return await session.get(User, user_id)


async def get_shadows_for_users(
    session: AsyncSession, user_ids: set[str]
) -> dict[str, Shadow]:
    if not user_ids:
        return {}
    rows = (await session.scalars(select(Shadow).where(Shadow.user_id.in_(user_ids)))).all()
    return {shadow.user_id: shadow for shadow in rows}


async def get_shadow_for_user(session: AsyncSession, user_id: str) -> Shadow | None:
    return await session.scalar(select(Shadow).where(Shadow.user_id == user_id).limit(1))


async def find_friendship_between(
    session: AsyncSession, first_user_id: str, second_user_id: str
) -> Friendship | None:
    """Return the newest friendship the pair shares, in either direction."""
    return await session.scalar(
        select(Friendship)
        .where(
            or_(
                and_(
                    Friendship.requester_id == first_user_id,
                    Friendship.addressee_id == second_user_id,
                ),
                and_(
                    Friendship.requester_id == second_user_id,
                    Friendship.addressee_id == first_user_id,
                ),
            )
        )
        .order_by(Friendship.created_at.desc(), Friendship.id.desc())
        .limit(1)
    )


async def get_friendship_for_participant(
    session: AsyncSession, *, friendship_id: str, user_id: str
) -> Friendship | None:
    return await session.scalar(
        select(Friendship).where(
            Friendship.id == friendship_id,
            or_(
                Friendship.requester_id == user_id,
                Friendship.addressee_id == user_id,
            ),
        )
    )


async def list_group_ids_for_pair(
    session: AsyncSession, *, owner_id: str, other_user_id: str
) -> list[str]:
    """Return the owner's groups that contain the other participant (C-005 rev 2)."""
    statement = (
        select(FriendGroup.id)
        .join(FriendGroupMember, FriendGroupMember.group_id == FriendGroup.id)
        .where(
            FriendGroup.owner_id == owner_id,
            FriendGroupMember.user_id == other_user_id,
        )
        .order_by(FriendGroup.created_at.asc(), FriendGroup.id.asc())
    )
    return list((await session.scalars(statement)).all())


async def blocks_between(
    session: AsyncSession, first_user_id: str, second_user_id: str
) -> bool:
    statement = (
        select(Block.id)
        .where(
            or_(
                and_(
                    Block.user_id == first_user_id,
                    Block.blocked_user_id == second_user_id,
                ),
                and_(
                    Block.user_id == second_user_id,
                    Block.blocked_user_id == first_user_id,
                ),
            )
        )
        .limit(1)
    )
    return await session.scalar(statement) is not None


async def find_open_thread_for_pair(
    session: AsyncSession, *, first_user_id: str, second_user_id: str
) -> Thread | None:
    first = exists(
        select(ThreadParticipant.id).where(
            ThreadParticipant.thread_id == Thread.id,
            ThreadParticipant.user_id == first_user_id,
        )
    )
    second = exists(
        select(ThreadParticipant.id).where(
            ThreadParticipant.thread_id == Thread.id,
            ThreadParticipant.user_id == second_user_id,
        )
    )
    return await session.scalar(
        select(Thread)
        .where(
            Thread.kind == ThreadKind.SHADOW_SHADOW,
            Thread.status.in_(_OPEN_STATUSES),
            first,
            second,
        )
        .limit(1)
    )


async def find_open_owner_thread(
    session: AsyncSession, *, user_id: str
) -> Thread | None:
    participant = exists(
        select(ThreadParticipant.id).where(
            ThreadParticipant.thread_id == Thread.id,
            ThreadParticipant.user_id == user_id,
        )
    )
    return await session.scalar(
        select(Thread)
        .where(
            Thread.kind == ThreadKind.OWNER_SHADOW,
            Thread.status.in_(_OPEN_STATUSES),
            participant,
        )
        .limit(1)
    )


async def add_thread(
    session: AsyncSession,
    *,
    kind: ThreadKind,
    status: ThreadStatus,
    created_at: datetime,
) -> Thread:
    thread = Thread(
        kind=kind,
        status=status,
        disclosure_state=DisclosureState.LABELED,
        created_at=created_at,
        last_message_at=created_at,
    )
    session.add(thread)
    await session.flush()
    return thread


async def add_participant(
    session: AsyncSession,
    *,
    thread_id: str,
    user_id: str,
    role: ParticipantRole,
    joined_at: datetime,
) -> ThreadParticipant:
    participant = ThreadParticipant(
        thread_id=thread_id,
        user_id=user_id,
        role=role,
        joined_at=joined_at,
    )
    session.add(participant)
    await session.flush()
    return participant


async def add_message(
    session: AsyncSession,
    *,
    thread_id: str,
    sender_type: SenderType,
    body: str,
    disclosure_label: str,
    status: MessageStatus,
    created_at: datetime,
    sender_user_id: str | None = None,
    sender_shadow_id: str | None = None,
) -> Message:
    message = Message(
        thread_id=thread_id,
        sender_type=sender_type,
        sender_user_id=sender_user_id,
        sender_shadow_id=sender_shadow_id,
        body=body,
        disclosure_label=disclosure_label,
        status=status,
        created_at=created_at,
    )
    session.add(message)
    await session.flush()
    return message


async def touch_thread(session: AsyncSession, thread: Thread, at: datetime) -> None:
    existing = thread.last_message_at
    if existing.tzinfo is None:
        existing = existing.replace(tzinfo=UTC)
    comparable = at if at.tzinfo is not None else at.replace(tzinfo=UTC)
    if comparable > existing:
        thread.last_message_at = comparable


async def list_messages(
    session: AsyncSession,
    *,
    thread_id: str,
    cursor: str | None,
    limit: int,
) -> list[Message]:
    statement = (
        select(Message)
        .where(Message.thread_id == thread_id)
        .order_by(Message.created_at.desc(), Message.id.desc())
        .limit(limit + 1)
    )
    statement = _apply_cursor(
        statement,
        timestamp_column=Message.created_at,
        identifier_column=Message.id,
        cursor=cursor,
    )
    return list((await session.scalars(statement)).all())


async def get_message(
    session: AsyncSession, *, thread_id: str, message_id: str
) -> Message | None:
    return await session.scalar(
        select(Message).where(Message.thread_id == thread_id, Message.id == message_id)
    )


async def list_recent_messages(
    session: AsyncSession,
    *,
    thread_id: str,
    limit: int,
    before_message: Message | None,
) -> list[Message]:
    """Return the newest ``limit`` messages, oldest first."""
    statement = (
        select(Message)
        .where(Message.thread_id == thread_id)
        .order_by(Message.created_at.desc(), Message.id.desc())
        .limit(limit)
    )
    if before_message is not None:
        statement = statement.where(
            or_(
                Message.created_at < before_message.created_at,
                and_(
                    Message.created_at == before_message.created_at,
                    Message.id < before_message.id,
                ),
            )
        )
    rows = list((await session.scalars(statement)).all())
    rows.reverse()
    return rows


async def latest_messages_for_threads(
    session: AsyncSession, thread_ids: Sequence[str]
) -> dict[str, Message]:
    """Return the newest message per thread with one window query."""
    if not thread_ids:
        return {}
    ranked = (
        select(
            Message.id.label("message_id"),
            func.row_number()
            .over(
                partition_by=Message.thread_id,
                order_by=(Message.created_at.desc(), Message.id.desc()),
            )
            .label("position"),
        )
        .where(Message.thread_id.in_(list(thread_ids)))
        .subquery()
    )
    statement = select(Message).where(
        Message.id.in_(select(ranked.c.message_id).where(ranked.c.position == 1))
    )
    rows = (await session.scalars(statement)).all()
    return {message.thread_id: message for message in rows}


async def has_shadow_message(session: AsyncSession, thread_id: str) -> bool:
    statement = (
        select(Message.id)
        .where(Message.thread_id == thread_id, Message.sender_type == SenderType.SHADOW)
        .limit(1)
    )
    return await session.scalar(statement) is not None


async def has_takeover(session: AsyncSession, thread_id: str) -> bool:
    statement = (
        select(Message.id)
        .where(
            Message.thread_id == thread_id,
            Message.sender_type == SenderType.SYSTEM,
            Message.disclosure_label == TAKEOVER_LABEL,
        )
        .limit(1)
    )
    return await session.scalar(statement) is not None


async def list_shadow_bodies(
    session: AsyncSession, thread_id: str, *, limit: int = 100
) -> list[str]:
    statement = (
        select(Message.body)
        .where(Message.thread_id == thread_id, Message.sender_type == SenderType.SHADOW)
        .order_by(Message.created_at.desc(), Message.id.desc())
        .limit(limit)
    )
    return list((await session.scalars(statement)).all())


def accepted_with_consent(friendship: Friendship) -> bool:
    """Return whether a friendship still permits shadow contact (C-001)."""
    return (
        friendship.status == FriendshipStatus.ACCEPTED
        and friendship.shadow_consent != ShadowConsent.NONE
    )
