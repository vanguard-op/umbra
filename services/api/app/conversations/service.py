"""Conversation rules: threads, messages, disclosure, takeover, and turn dispatch.

FEAT-004 owns the behavior: a thread opens with an agent message, a confirmed
outcome closes it, a pending approval pauses it, an owner can pause, resume,
acknowledge the disclosure, or take over, and either owner reads the same ordered
history. FEAT-009 requires an agent label on every shadow message, so a runtime
reply with no label is a malformed result and never a stored message.

The service owns the transaction boundary. A turn is dispatched after the human
message commits, because the Shadow Runtime reads the thread context back over
C-005; the runtime's own C-003 key makes a repeated turn idempotent. When the
runtime cannot answer, the fallback posts a handoff notice and pauses the thread
without fabricating a reply.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.conversations import repository
from app.conversations.approvals import NoPendingApprovals, PendingApprovalReader
from app.conversations.events import ConversationAnalytics
from app.conversations.models import Message, Thread, ThreadParticipant
from app.conversations.pagination import decode_cursor, encode_cursor
from app.conversations.problem import ConversationProblem
from app.conversations.repository import TAKEOVER_LABEL
from app.conversations.runtime_client import (
    TurnClient,
    TurnMalformed,
    TurnRejected,
    TurnUnavailable,
    turn_idempotency_key,
)
from app.conversations.schemas import (
    CreateMessageRequest,
    CreateThreadRequest,
    MessageModel,
    MessagePage,
    ShadowModel,
    ThreadContextRequest,
    ThreadContextResponse,
    ThreadDetail,
    ThreadListItem,
    ThreadModel,
    ThreadPage,
    ThreadParticipantModel,
    TurnContext,
    TurnRequest,
    TurnResult,
    UpdateThreadRequest,
    UserSummary,
)
from app.errors import ProblemException
from app.persistence.database import Database
from app.persistence.models.enums import (
    DisclosureState,
    FriendshipStatus,
    MessageStatus,
    ParticipantRole,
    SenderType,
    ShadowConsent,
    ThreadKind,
    ThreadStatus,
    UserStatus,
)
from app.persistence.models.identity import Shadow, User

_LOW_CONFIDENCE = 0.5
_LOW_CONFIDENCE_FALLBACK = (
    "The shadow was not sure enough to answer, so the thread is paused and nothing "
    "was sent on your behalf. Try again in a moment or take over the conversation."
)
_UNAVAILABLE_FALLBACK = (
    "The shadow could not reply just now, so the thread is paused and nothing was "
    "sent on your behalf. Try again in a moment."
)
_HANDOFF_FALLBACK = (
    "The shadow stopped here and left the next step to you. The thread is paused "
    "until you reply or take over."
)
_REPEAT_QUESTION_NOTICE = (
    "Your shadow asked a question it already asked. You can correct its memory so "
    "it does not repeat the question."
)
_SYSTEM_LABEL = "System notice"
_REPEAT_LABEL = "Repeat question"


def _as_utc(value: datetime) -> datetime:
    """Normalize a database timestamp to UTC (SQLite returns naive values)."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _normalize_question(body: str) -> str:
    return " ".join("".join(char.lower() if char.isalnum() else " " for char in body).split())


class ConversationService:
    """Domain rules for threads, participants, messages, and turn delivery."""

    def __init__(
        self,
        *,
        database: Database,
        turns: TurnClient,
        approvals: PendingApprovalReader | None = None,
        analytics: ConversationAnalytics | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._database = database
        self._turns = turns
        self._approvals = approvals or NoPendingApprovals()
        self._analytics = analytics or ConversationAnalytics()
        self._clock = clock or (lambda: datetime.now(UTC))

    # -- Reads -------------------------------------------------------------

    async def list_threads(
        self,
        *,
        user_id: str,
        status: ThreadStatus | None,
        kind: ThreadKind | None,
        query: str | None,
        waiting_for_owner: bool | None,
        cursor: str | None,
        limit: int,
    ) -> ThreadPage:
        _cursor_or_bad_request(cursor)
        now = self._clock()
        async with self._database.unit_of_work() as uow:
            rows = await repository.list_threads(
                uow.session,
                user_id=user_id,
                status=status,
                kind=kind,
                query=query,
                cursor=cursor,
                limit=limit,
            )
            has_more = len(rows) > limit
            page_rows = rows[:limit]
            thread_ids = [row.id for row in page_rows]
            latest = await repository.latest_messages_for_threads(uow.session, thread_ids)
            counterparts = await self._counterparts(uow.session, user_id, thread_ids)
            pending = await self._approvals.pending_thread_ids(thread_ids, now=now)

            items: list[ThreadListItem] = []
            for thread in page_rows:
                waiting = thread.id in pending
                if waiting_for_owner is True and not waiting:
                    continue
                if waiting_for_owner is False and waiting:
                    continue
                last_message = latest.get(thread.id)
                items.append(
                    ThreadListItem(
                        thread=_thread_model(thread),
                        counterpart=counterparts.get(thread.id),
                        lastMessage=None if last_message is None else _message_model(last_message),
                        waitingForOwner=waiting,
                    )
                )
            next_cursor = None
            if has_more and page_rows:
                last = page_rows[-1]
                next_cursor = encode_cursor(_as_utc(last.last_message_at), last.id)
        return ThreadPage(items=items, nextCursor=next_cursor)

    async def get_thread(self, *, user_id: str, thread_id: str) -> ThreadDetail:
        async with self._database.unit_of_work() as uow:
            thread = await repository.get_thread_for_participant(
                uow.session, thread_id=thread_id, user_id=user_id
            )
            if thread is None:
                raise _not_found()
            return await self._detail(uow.session, thread)

    async def list_messages(
        self, *, user_id: str, thread_id: str, cursor: str | None, limit: int
    ) -> MessagePage:
        _cursor_or_bad_request(cursor)
        async with self._database.unit_of_work() as uow:
            thread = await repository.get_thread_for_participant(
                uow.session, thread_id=thread_id, user_id=user_id
            )
            if thread is None:
                raise _not_found()
            rows = await repository.list_messages(
                uow.session, thread_id=thread_id, cursor=cursor, limit=limit
            )
            has_more = len(rows) > limit
            page_rows = rows[:limit]
            next_cursor = None
            if has_more and page_rows:
                last = page_rows[-1]
                next_cursor = encode_cursor(_as_utc(last.created_at), last.id)
        return MessagePage(
            items=[_message_model(row) for row in page_rows], nextCursor=next_cursor
        )

    # -- Writes ------------------------------------------------------------

    async def create_thread(
        self, *, user_id: str, payload: CreateThreadRequest
    ) -> ThreadDetail:
        now = self._clock()
        participant_ids: list[str]
        async with self._database.unit_of_work() as uow:
            if payload.kind is ThreadKind.SHADOW_SHADOW:
                if payload.friendshipId is None:  # guarded by the request model
                    raise ProblemException(
                        status=422, detail="friendshipId is required for this thread."
                    )
                friendship = await repository.get_friendship_for_participant(
                    uow.session, friendship_id=payload.friendshipId, user_id=user_id
                )
                if friendship is None:
                    raise _not_found("The friendship was not found.")
                other_id = (
                    friendship.addressee_id
                    if friendship.requester_id == user_id
                    else friendship.requester_id
                )
                if not repository.accepted_with_consent(friendship):
                    raise ProblemException(
                        status=403, detail="Shadow contact is not available for this friendship."
                    )
                if await repository.blocks_between(uow.session, user_id, other_id):
                    raise ProblemException(
                        status=403, detail="Contact is not available with this account."
                    )
                existing = await repository.find_open_thread_for_pair(
                    uow.session, first_user_id=user_id, second_user_id=other_id
                )
                if existing is not None:
                    raise ProblemException(
                        status=409, detail="An open thread already exists with this friend."
                    )
                participant_ids = [user_id, other_id]
                roles = {user_id: ParticipantRole.OWNER, other_id: ParticipantRole.RECIPIENT}
            else:
                account = await repository.get_user(uow.session, user_id)
                if account is None or account.status == UserStatus.DELETED:
                    raise _not_found("The account was not found.")
                existing = await repository.find_open_owner_thread(
                    uow.session, user_id=user_id
                )
                if existing is not None:
                    raise ProblemException(
                        status=409,
                        detail="An open thread with your shadow already exists.",
                    )
                participant_ids = [user_id]
                roles = {user_id: ParticipantRole.OWNER}

            thread = await repository.add_thread(
                uow.session, kind=payload.kind, status=ThreadStatus.ACTIVE, created_at=now
            )
            for participant_id in participant_ids:
                await repository.add_participant(
                    uow.session,
                    thread_id=thread.id,
                    user_id=participant_id,
                    role=roles[participant_id],
                    joined_at=now,
                )
            thread_id = thread.id

        for participant_id in participant_ids:
            self._analytics.thread_opened(user_id=participant_id, kind=payload.kind.value)

        await self._dispatch_opening_turn(thread_id, user_id=user_id)

        async with self._database.unit_of_work() as uow:
            thread = await repository.get_thread_for_participant(
                uow.session, thread_id=thread_id, user_id=user_id
            )
            if thread is None:  # pragma: no cover - the row was just committed
                raise _not_found()
            return await self._detail(uow.session, thread)

    async def update_thread(
        self, *, user_id: str, thread_id: str, payload: UpdateThreadRequest
    ) -> ThreadModel:
        async with self._database.unit_of_work() as uow:
            thread = await repository.get_thread_for_update(
                uow.session, thread_id=thread_id, user_id=user_id
            )
            if thread is None:
                raise _not_found()
            if thread.status == ThreadStatus.CLOSED:
                raise ProblemException(
                    status=409, detail="A closed thread cannot be updated."
                )
            if payload.disclosureState is not None:
                if (
                    payload.disclosureState == DisclosureState.LABELED
                    and thread.disclosure_state == DisclosureState.ACKNOWLEDGED
                ):
                    raise ProblemException(
                        status=409,
                        detail="The disclosure acknowledgement cannot be reversed.",
                    )
                thread.disclosure_state = payload.disclosureState
            if payload.status is not None:
                thread.status = payload.status
            result = _thread_model(thread)
        return result

    async def take_over_thread(self, *, user_id: str, thread_id: str) -> ThreadDetail:
        now = self._clock()
        async with self._database.unit_of_work() as uow:
            thread = await repository.get_thread_for_update(
                uow.session, thread_id=thread_id, user_id=user_id
            )
            if thread is None:
                raise _not_found()
            if thread.status == ThreadStatus.CLOSED:
                raise ProblemException(status=409, detail="This thread is already closed.")
            if await repository.has_takeover(uow.session, thread_id):
                raise ProblemException(
                    status=409, detail="The owner already took over this thread."
                )
            account = await repository.get_user(uow.session, user_id)
            display_name = account.display_name if account is not None else "The owner"
            notice = await repository.add_message(
                uow.session,
                thread_id=thread_id,
                sender_type=SenderType.SYSTEM,
                body=f"{display_name} took over this conversation. The shadow will not reply here.",
                disclosure_label=TAKEOVER_LABEL,
                status=MessageStatus.DELIVERED,
                created_at=now,
            )
            await repository.touch_thread(uow.session, thread, _as_utc(notice.created_at))
            kind = thread.kind.value
            detail = await self._detail(uow.session, thread)
        self._analytics.takeover_started(user_id=user_id, kind=kind)
        return detail

    async def create_message(
        self, *, user_id: str, thread_id: str, payload: CreateMessageRequest
    ) -> MessageModel:
        now = self._clock()
        async with self._database.unit_of_work() as uow:
            thread = await repository.get_thread_for_participant(
                uow.session, thread_id=thread_id, user_id=user_id
            )
            if thread is None:
                raise _not_found()
            if thread.status == ThreadStatus.CLOSED:
                raise ProblemException(
                    status=403, detail="This thread is closed and cannot take new messages."
                )
            if thread.status == ThreadStatus.PAUSED:
                raise ProblemException(
                    status=409, detail="This thread is paused. Resume it to send a message."
                )
            await self._require_current_contact(uow.session, thread, user_id)
            message = await repository.add_message(
                uow.session,
                thread_id=thread_id,
                sender_type=SenderType.HUMAN,
                body=payload.body,
                disclosure_label="",
                status=MessageStatus.SENT,
                created_at=now,
                sender_user_id=user_id,
            )
            await repository.touch_thread(uow.session, thread, _as_utc(message.created_at))
            taken_over = await repository.has_takeover(uow.session, thread_id)
            result = _message_model(message)

        if not taken_over:
            await self._dispatch_turn(
                thread_id, triggering_message_id=result.id, sender_type=SenderType.HUMAN
            )
        return result

    # -- C-005 thread context ---------------------------------------------

    async def fetch_thread_context(
        self, payload: ThreadContextRequest
    ) -> ThreadContextResponse:
        try:
            async with self._database.unit_of_work() as uow:
                thread = await repository.get_thread(uow.session, payload.threadId)
                if thread is None:
                    raise ConversationProblem.not_found()
                participants = await repository.list_participants(
                    uow.session, payload.threadId
                )
                before = None
                if payload.beforeMessageId is not None:
                    before = await repository.get_message(
                        uow.session,
                        thread_id=payload.threadId,
                        message_id=payload.beforeMessageId,
                    )
                    if before is None:
                        raise ConversationProblem.malformed_request()
                messages = await repository.list_recent_messages(
                    uow.session,
                    thread_id=payload.threadId,
                    limit=payload.messageLimit,
                    before_message=before,
                )
                users = await repository.get_users(
                    uow.session, {participant.user_id for participant in participants}
                )
                owner = _participant_with_role(participants, ParticipantRole.OWNER)
                recipient = _participant_with_role(participants, ParticipantRole.RECIPIENT)
                owner_user = None if owner is None else users.get(owner.user_id)
                recipient_user = None if recipient is None else users.get(recipient.user_id)
                if owner_user is None:
                    raise ConversationProblem.dependency_unavailable()
                shadow = await repository.get_shadow_for_user(uow.session, owner_user.id)
                if shadow is None:
                    raise ConversationProblem.dependency_unavailable()
                consent: ShadowConsent | None = None
                friendship_id: str | None = None
                group_ids: list[str] = []
                if thread.kind is ThreadKind.SHADOW_SHADOW and recipient_user is not None:
                    friendship = await repository.find_friendship_between(
                        uow.session, owner_user.id, recipient_user.id
                    )
                    if friendship is not None:
                        consent = (
                            friendship.shadow_consent
                            if friendship.status == FriendshipStatus.ACCEPTED
                            else ShadowConsent.NONE
                        )
                        friendship_id = friendship.id
                    group_ids = await repository.list_group_ids_for_pair(
                        uow.session,
                        owner_id=owner_user.id,
                        other_user_id=recipient_user.id,
                    )
                first_shadow_message = not await repository.has_shadow_message(
                    uow.session, payload.threadId
                )
                response = ThreadContextResponse(
                    thread=_thread_model(thread),
                    participants=[_participant_model(row) for row in participants],
                    messages=[_message_model(row) for row in messages],
                    ownerDisplayName=owner_user.display_name,
                    recipientDisplayName=(
                        None if recipient_user is None else recipient_user.display_name
                    ),
                    shadowConsent=consent,
                    friendshipId=friendship_id,
                    groupIds=group_ids,
                    shadowId=shadow.id,
                    shadowName=shadow.name,
                    shadowTone=shadow.tone,
                    firstShadowMessage=first_shadow_message,
                    generatedAt=self._clock(),
                )
                return response
        except SQLAlchemyError as exc:
            raise ConversationProblem.dependency_unavailable() from exc

    # -- Turn dispatch -----------------------------------------------------

    async def _dispatch_opening_turn(self, thread_id: str, *, user_id: str) -> None:
        async with self._database.unit_of_work() as uow:
            thread = await repository.get_thread(uow.session, thread_id)
            if thread is None or thread.status is not ThreadStatus.ACTIVE:
                return
            if await repository.has_takeover(uow.session, thread_id):
                return
            shadow = await repository.get_shadow_for_user(uow.session, user_id)
            if shadow is None:
                return
        # C-003 names a triggering Message; an opening turn has no human message,
        # so the API supplies one stable identifier for the thread's first turn.
        await self._dispatch_turn(
            thread_id,
            triggering_message_id=f"opening:{thread_id}",
            sender_type=SenderType.SYSTEM,
            owner_shadow_id=shadow.id,
        )

    async def _dispatch_turn(
        self,
        thread_id: str,
        *,
        triggering_message_id: str,
        sender_type: SenderType,
        owner_shadow_id: str | None = None,
    ) -> None:
        if owner_shadow_id is None:
            async with self._database.unit_of_work() as uow:
                participants = await repository.list_participants(uow.session, thread_id)
                owner = _participant_with_role(participants, ParticipantRole.OWNER)
                if owner is None:
                    return
                shadow = await repository.get_shadow_for_user(uow.session, owner.user_id)
                if shadow is None:
                    return
                owner_shadow_id = shadow.id

        request = TurnRequest(
            capability="conversation",
            threadId=thread_id,
            triggeringMessageId=triggering_message_id,
            senderType=sender_type,
            context=TurnContext(memoryIds=[]),
            idempotencyKey=turn_idempotency_key(thread_id, triggering_message_id),
        )
        try:
            result = await self._turns.run_turn(request)
        except TurnUnavailable:
            await self._fallback(thread_id, _UNAVAILABLE_FALLBACK)
            return
        except TurnRejected as exc:
            if exc.code == "consent_withdrawn":
                await self._pause(thread_id)
                return
            await self._fallback(thread_id, _UNAVAILABLE_FALLBACK)
            return
        except TurnMalformed:
            await self._fallback(thread_id, _UNAVAILABLE_FALLBACK)
            return
        await self._apply_result(thread_id, result, owner_shadow_id=owner_shadow_id)

    async def _apply_result(
        self, thread_id: str, result: TurnResult, *, owner_shadow_id: str
    ) -> None:
        if result.resultType == "reply":
            reply = result.reply
            if reply is None or not reply.disclosureLabel.strip():
                # A shadow message without a disclosure label is never delivered.
                await self._fallback(thread_id, _UNAVAILABLE_FALLBACK)
                return
            if reply.intent == "handoff" or result.confidence < _LOW_CONFIDENCE:
                await self._fallback(thread_id, _LOW_CONFIDENCE_FALLBACK)
                return
            resolved = False
            kind: str | None = None
            participant_ids: list[str] = []
            now = self._clock()
            async with self._database.unit_of_work() as uow:
                thread = await repository.get_thread(uow.session, thread_id)
                if thread is None or thread.status != ThreadStatus.ACTIVE:
                    return
                if await repository.has_takeover(uow.session, thread_id):
                    return
                if thread.kind is ThreadKind.SHADOW_SHADOW:
                    participants = await repository.list_participants(
                        uow.session, thread_id
                    )
                    owner = _participant_with_role(participants, ParticipantRole.OWNER)
                    recipient = _participant_with_role(
                        participants, ParticipantRole.RECIPIENT
                    )
                    if owner is not None and recipient is not None:
                        friendship = await repository.find_friendship_between(
                            uow.session, owner.user_id, recipient.user_id
                        )
                        if friendship is None or not repository.accepted_with_consent(
                            friendship
                        ):
                            # Consent withdrawal stops a new shadow message even
                            # when a turn was already in flight (C-001 guarantee).
                            thread.status = ThreadStatus.PAUSED
                            return
                repeat = False
                if reply.intent == "question":
                    prior = await repository.list_shadow_bodies(uow.session, thread_id)
                    normalized = _normalize_question(reply.body)
                    repeat = bool(normalized) and any(
                        _normalize_question(body) == normalized for body in prior
                    )
                message = await repository.add_message(
                    uow.session,
                    thread_id=thread_id,
                    sender_type=SenderType.SHADOW,
                    body=reply.body,
                    disclosure_label=reply.disclosureLabel,
                    status=MessageStatus.DELIVERED,
                    created_at=now,
                    sender_shadow_id=owner_shadow_id,
                )
                await repository.touch_thread(uow.session, thread, _as_utc(message.created_at))
                if reply.intent == "confirmation":
                    thread.status = ThreadStatus.CLOSED
                    resolved = True
                if repeat:
                    notice = await repository.add_message(
                        uow.session,
                        thread_id=thread_id,
                        sender_type=SenderType.SYSTEM,
                        body=_REPEAT_QUESTION_NOTICE,
                        disclosure_label=_REPEAT_LABEL,
                        status=MessageStatus.DELIVERED,
                        created_at=now,
                    )
                    await repository.touch_thread(
                        uow.session, thread, _as_utc(notice.created_at)
                    )
                kind = thread.kind.value
                participant_ids = [
                    participant.user_id
                    for participant in await repository.list_participants(
                        uow.session, thread_id
                    )
                ]
            if kind is not None:
                shadow_owner = await self._shadow_owner(owner_shadow_id)
                self._analytics.shadow_message_sent(
                    user_id=shadow_owner, kind=kind
                )
                if resolved:
                    for participant_id in participant_ids:
                        self._analytics.thread_resolved(
                            user_id=participant_id, kind=kind
                        )
            return
        if result.resultType == "action_proposal":
            # FEAT-004: policy asks for a decision, so the thread pauses. The
            # actions module owns the Action and Approval rows (#58).
            await self._pause(thread_id)
            return
        # A conversation turn returns a reply or a handoff; anything else is a
        # configuration mismatch, so the declared fallback applies.
        await self._fallback(thread_id, _UNAVAILABLE_FALLBACK)

    async def _fallback(self, thread_id: str, body: str) -> None:
        now = self._clock()
        async with self._database.unit_of_work() as uow:
            thread = await repository.get_thread(uow.session, thread_id)
            if thread is None or thread.status is ThreadStatus.CLOSED:
                return
            if await repository.has_takeover(uow.session, thread_id):
                return
            # No reply is fabricated: the notice says the shadow did not answer.
            notice = await repository.add_message(
                uow.session,
                thread_id=thread_id,
                sender_type=SenderType.SYSTEM,
                body=body,
                disclosure_label=_SYSTEM_LABEL,
                status=MessageStatus.DELIVERED,
                created_at=now,
            )
            await repository.touch_thread(uow.session, thread, _as_utc(notice.created_at))
            thread.status = ThreadStatus.PAUSED

    async def _pause(self, thread_id: str) -> None:
        async with self._database.unit_of_work() as uow:
            thread = await repository.get_thread(uow.session, thread_id)
            if thread is None or thread.status is ThreadStatus.CLOSED:
                return
            thread.status = ThreadStatus.PAUSED

    async def _require_current_contact(
        self, session: AsyncSession, thread: Thread, user_id: str
    ) -> None:
        """Refuse a write once consent is withdrawn or a block is in place."""
        if thread.kind is not ThreadKind.SHADOW_SHADOW:
            return
        participants = await repository.list_participants(session, thread.id)
        other = next(
            (participant.user_id for participant in participants if participant.user_id != user_id),
            None,
        )
        if other is None:
            raise ProblemException(status=403, detail="This thread cannot take new messages.")
        friendship = await repository.find_friendship_between(session, user_id, other)
        if friendship is None or not repository.accepted_with_consent(friendship):
            raise ProblemException(
                status=403, detail="Shadow contact for this thread has ended."
            )
        if await repository.blocks_between(session, user_id, other):
            raise ProblemException(status=403, detail="Contact for this thread has ended.")

    async def _shadow_owner(self, shadow_id: str) -> str:
        async with self._database.unit_of_work() as uow:
            shadow = await uow.session.get(Shadow, shadow_id)
            return "" if shadow is None else shadow.user_id

    async def _counterparts(
        self, session: AsyncSession, user_id: str, thread_ids: list[str]
    ) -> dict[str, UserSummary]:
        if not thread_ids:
            return {}
        rows = (
            await session.scalars(
                select(ThreadParticipant).where(
                    ThreadParticipant.thread_id.in_(thread_ids),
                    ThreadParticipant.user_id != user_id,
                )
            )
        ).all()
        users = await repository.get_users(session, {row.user_id for row in rows})
        summaries: dict[str, UserSummary] = {}
        for row in rows:
            user = users.get(row.user_id)
            if user is not None:
                summaries[row.thread_id] = _user_summary(user)
        return summaries

    async def _detail(self, session: AsyncSession, thread: Thread) -> ThreadDetail:
        participants = await repository.list_participants(session, thread.id)
        users = await repository.get_users(
            session, {participant.user_id for participant in participants}
        )
        shadows = await repository.get_shadows_for_users(
            session, {participant.user_id for participant in participants}
        )
        ordered_users = [
            _user_summary(users[participant.user_id])
            for participant in participants
            if participant.user_id in users
        ]
        ordered_shadows = [
            _shadow_model(shadows[participant.user_id])
            for participant in participants
            if participant.user_id in shadows
        ]
        return ThreadDetail(
            thread=_thread_model(thread),
            participants=[_participant_model(row) for row in participants],
            users=ordered_users,
            shadows=ordered_shadows,
        )


def _participant_with_role(
    participants: list[ThreadParticipant], role: ParticipantRole
) -> ThreadParticipant | None:
    return next((row for row in participants if row.role == role), None)


def _thread_model(thread: Thread) -> ThreadModel:
    return ThreadModel(
        id=thread.id,
        kind=thread.kind,
        status=thread.status,
        disclosureState=thread.disclosure_state,
        createdAt=_as_utc(thread.created_at),
        lastMessageAt=_as_utc(thread.last_message_at),
    )


def _participant_model(row: ThreadParticipant) -> ThreadParticipantModel:
    return ThreadParticipantModel(
        id=row.id,
        threadId=row.thread_id,
        userId=row.user_id,
        role=row.role,
        joinedAt=_as_utc(row.joined_at),
    )


def _message_model(row: Message) -> MessageModel:
    return MessageModel(
        id=row.id,
        threadId=row.thread_id,
        senderType=row.sender_type,
        senderUserId=row.sender_user_id,
        senderShadowId=row.sender_shadow_id,
        body=row.body,
        disclosureLabel=row.disclosure_label,
        status=row.status,
        createdAt=_as_utc(row.created_at),
    )


def _user_summary(user: User) -> UserSummary:
    return UserSummary(
        id=user.id,
        displayName=user.display_name,
        photoUrl=user.photo_url,
    )


def _shadow_model(shadow: Shadow) -> ShadowModel:
    return ShadowModel(
        id=shadow.id,
        userId=shadow.user_id,
        name=shadow.name,
        tone=shadow.tone,
        status=shadow.status,
        modelVersion=shadow.model_version,
        createdAt=_as_utc(shadow.created_at),
    )


def _not_found(detail: str = "The requested resource was not found.") -> ProblemException:
    return ProblemException(status=404, detail=detail)


def _cursor_or_bad_request(cursor: str | None) -> None:
    if cursor is not None:
        try:
            decode_cursor(cursor)
        except ValueError as exc:
            raise ProblemException(status=400, detail="The cursor is not valid.") from exc
