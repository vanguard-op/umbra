"""Async SQLAlchemy access for conversations (C-001, C-005; FEAT-004).

Every query that returns an owner-scoped thread filters by the caller's
identifier in SQL. Thread rows are only read through this repository, which is the
single place the conversation tables are queried. Account, shadow, friendship,
group, and block projections come from their owning services; this module never
reads a table it does not own.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime

from sqlalchemy import and_, delete, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.conversations.models import (
    Message,
    MessageHold,
    Thread,
    ThreadParticipant,
    ThreadProposal,
)
from app.conversations.pagination import decode_cursor
from app.persistence.models.enums import (
    DisclosureState,
    MessageStatus,
    ParticipantRole,
    SenderType,
    ThreadKind,
    ThreadProposalStatus,
    ThreadStatus,
)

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
    counterpart_user_ids: set[str] | None,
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
        message_match = exists(
            select(Message.id).where(
                Message.thread_id == Thread.id,
                Message.body.ilike(pattern, escape="\\"),
            )
        )
        matches: list[object] = [message_match]
        if counterpart_user_ids:
            matches.append(
                exists(
                    select(ThreadParticipant.id)
                    .correlate(Thread)
                    .where(
                        ThreadParticipant.thread_id == Thread.id,
                        ThreadParticipant.user_id.in_(counterpart_user_ids),
                    )
                )
            )
        statement = statement.where(or_(*matches))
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


async def delete_messages_sent_by(
    session: AsyncSession, *, user_id: str, shadow_id: str | None
) -> None:
    """Remove messages an account or its shadow sent inside the caller's unit of work.

    FEAT-015 removes the account's messages within the 30-day window, and the
    stored sender must keep matching its declared type, so the rows go instead of
    leaving a human message without its sender. Messages the counterpart sent stay.
    """
    senders = Message.sender_user_id == user_id
    if shadow_id is not None:
        senders = or_(senders, Message.sender_shadow_id == shadow_id)
    await session.execute(delete(Message).where(senders))


async def list_thread_ids_for_user(session: AsyncSession, *, user_id: str) -> list[str]:
    """Return every thread the caller participates in, open or closed."""
    statement = (
        select(ThreadParticipant.thread_id)
        .where(ThreadParticipant.user_id == user_id)
        .distinct()
    )
    return list((await session.scalars(statement)).all())


async def list_counterpart_user_ids(session: AsyncSession, *, user_id: str) -> set[str]:
    """Return every account that shares a thread with the caller."""
    own_threads = select(ThreadParticipant.thread_id).where(
        ThreadParticipant.user_id == user_id
    )
    statement = (
        select(ThreadParticipant.user_id)
        .where(
            ThreadParticipant.thread_id.in_(own_threads),
            ThreadParticipant.user_id != user_id,
        )
        .distinct()
    )
    return set((await session.scalars(statement)).all())


async def list_counterpart_participants(
    session: AsyncSession, *, thread_ids: Sequence[str], user_id: str
) -> list[ThreadParticipant]:
    """Return the other participants of the given threads."""
    if not thread_ids:
        return []
    statement = select(ThreadParticipant).where(
        ThreadParticipant.thread_id.in_(list(thread_ids)),
        ThreadParticipant.user_id != user_id,
    )
    return list((await session.scalars(statement)).all())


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
        .order_by(Thread.last_message_at.desc(), Thread.id.desc())
        .limit(1)
    )


async def list_open_threads_for_pair(
    session: AsyncSession, *, first_user_id: str, second_user_id: str
) -> list[Thread]:
    """Return every open shadow thread the pair shares, locked for a state change.

    Consent is per friendship, so a withdrawal must close the pair's thread even
    when it is only paused; ``_OPEN_STATUSES`` is the module's definition of a
    thread that can still take messages (FEAT-010; C-001).
    """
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
    statement = (
        select(Thread)
        .where(
            Thread.kind == ThreadKind.SHADOW_SHADOW,
            Thread.status.in_(_OPEN_STATUSES),
            first,
            second,
        )
        .order_by(Thread.created_at.asc(), Thread.id.asc())
        .with_for_update()
    )
    return list((await session.scalars(statement)).all())


async def list_open_threads_for_user(
    session: AsyncSession, *, user_id: str
) -> list[Thread]:
    """Return every open thread the caller participates in, locked for a close."""
    participant = exists(
        select(ThreadParticipant.id).where(
            ThreadParticipant.thread_id == Thread.id,
            ThreadParticipant.user_id == user_id,
        )
    )
    statement = (
        select(Thread)
        .where(
            Thread.status.in_(_OPEN_STATUSES),
            participant,
        )
        .order_by(Thread.created_at.asc(), Thread.id.asc())
        .with_for_update()
    )
    return list((await session.scalars(statement)).all())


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
    memory_outcome: str | None = None,
) -> Message:
    message = Message(
        thread_id=thread_id,
        sender_type=sender_type,
        sender_user_id=sender_user_id,
        sender_shadow_id=sender_shadow_id,
        body=body,
        disclosure_label=disclosure_label,
        status=status,
        memory_outcome=memory_outcome,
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
    query: str | None = None,
) -> list[Message]:
    statement = (
        select(Message)
        .where(Message.thread_id == thread_id)
        .order_by(Message.created_at.desc(), Message.id.desc())
        .limit(limit + 1)
    )
    if query:
        statement = statement.where(
            Message.body.ilike(_like_pattern(query), escape="\\")
        )
    statement = _apply_cursor(
        statement,
        timestamp_column=Message.created_at,
        identifier_column=Message.id,
        cursor=cursor,
    )
    return list((await session.scalars(statement)).all())


async def search_messages(
    session: AsyncSession,
    *,
    thread_id: str,
    query: str,
    limit: int,
) -> list[Message]:
    """Return one thread's messages whose body matches, newest first.

    C-005 revision 6 scopes the harness's session search to the session it
    names, so the thread filter is part of this query and no caller can widen
    it to another session (FEAT-004, Flow 12).
    """
    statement = (
        select(Message)
        .where(
            Message.thread_id == thread_id,
            Message.body.ilike(_like_pattern(query), escape="\\"),
        )
        .order_by(Message.created_at.desc(), Message.id.desc())
        .limit(limit)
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


async def first_owner_message_bodies(
    session: AsyncSession, *, thread_ids: Sequence[str], owner_user_id: str
) -> dict[str, str]:
    """Return the earliest message the owner wrote as a human per thread.

    The conversation list titles an owner-shadow session from its first owner
    message, so the title comes from one window query rather than a read per row
    (C-001 revision 23, FEAT-004, Screen 7). The caller's identifier is part of
    the predicate, so another participant's first message never becomes the
    viewer's title.
    """
    if not thread_ids:
        return {}
    ranked = (
        select(
            Message.thread_id.label("thread_id"),
            Message.body.label("body"),
            func.row_number()
            .over(
                partition_by=Message.thread_id,
                order_by=(Message.created_at.asc(), Message.id.asc()),
            )
            .label("position"),
        )
        .where(
            Message.thread_id.in_(list(thread_ids)),
            Message.sender_type == SenderType.HUMAN,
            Message.sender_user_id == owner_user_id,
        )
        .subquery()
    )
    statement = select(ranked.c.thread_id, ranked.c.body).where(ranked.c.position == 1)
    rows = (await session.execute(statement)).all()
    return {row.thread_id: row.body for row in rows}


async def holds_for_messages(
    session: AsyncSession, message_ids: Sequence[str]
) -> dict[str, MessageHold]:
    """Return the safety hold per message in one query (FEAT-011)."""
    if not message_ids:
        return {}
    statement = select(MessageHold).where(MessageHold.message_id.in_(list(message_ids)))
    return {hold.message_id: hold for hold in (await session.scalars(statement)).all()}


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


async def add_thread_proposal(
    session: AsyncSession,
    *,
    owner_user_id: str,
    friendship_id: str,
    recipient_user_id: str,
    draft_body: str,
    status: ThreadProposalStatus,
    created_at: datetime,
) -> ThreadProposal:
    proposal = ThreadProposal(
        owner_user_id=owner_user_id,
        friendship_id=friendship_id,
        recipient_user_id=recipient_user_id,
        draft_body=draft_body,
        status=status,
        created_at=created_at,
    )
    session.add(proposal)
    await session.flush()
    return proposal


async def get_thread_proposal_for_update(
    session: AsyncSession, *, proposal_id: str, owner_user_id: str
) -> ThreadProposal | None:
    """Lock one owner-scoped proposal; another owner's row is never returned."""
    return await session.scalar(
        select(ThreadProposal)
        .where(
            ThreadProposal.id == proposal_id,
            ThreadProposal.owner_user_id == owner_user_id,
        )
        .with_for_update()
    )


async def list_thread_proposals_for_owner(
    session: AsyncSession, *, owner_user_id: str
) -> list[ThreadProposal]:
    statement = (
        select(ThreadProposal)
        .where(ThreadProposal.owner_user_id == owner_user_id)
        .order_by(ThreadProposal.created_at.desc(), ThreadProposal.id.desc())
    )
    return list((await session.scalars(statement)).all())


async def list_open_proposals_for_friendship(
    session: AsyncSession,
    *,
    owner_user_id: str,
    friendship_id: str,
    exclude_id: str | None = None,
) -> list[ThreadProposal]:
    """Return the owner's still-open proposals for one friendship, locked.

    Sending one proposal cancels the others for the same friend, so the owner
    never ends up with two spawned threads from the same intent (FEAT-004).
    """
    statement = (
        select(ThreadProposal)
        .where(
            ThreadProposal.owner_user_id == owner_user_id,
            ThreadProposal.friendship_id == friendship_id,
            ThreadProposal.status == ThreadProposalStatus.PROPOSED,
        )
        .order_by(ThreadProposal.created_at.asc(), ThreadProposal.id.asc())
        .with_for_update()
    )
    if exclude_id is not None:
        statement = statement.where(ThreadProposal.id != exclude_id)
    return list((await session.scalars(statement)).all())


async def find_pending_proposal(
    session: AsyncSession, *, owner_user_id: str, friendship_id: str
) -> ThreadProposal | None:
    """Return the owner's newest still-proposed dispatch for one friendship.

    C-005 revision 6 carries this on the friend candidate, so the harness keeps
    the pending dispatch instead of proposing a second (FEAT-004, Flow 12).
    """
    return await session.scalar(
        select(ThreadProposal)
        .where(
            ThreadProposal.owner_user_id == owner_user_id,
            ThreadProposal.friendship_id == friendship_id,
            ThreadProposal.status == ThreadProposalStatus.PROPOSED,
        )
        .order_by(ThreadProposal.created_at.desc(), ThreadProposal.id.desc())
        .limit(1)
    )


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
