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
without fabricating a reply. An action proposal goes through the actions module's
port, which records the Action and its Approval, then the thread pauses on it.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from datetime import UTC, datetime

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.conversations import repository
from app.conversations.approvals import NoPendingApprovals, PendingApprovalReader
from app.conversations.contact_policy import (
    AllowContactPolicy,
    ContactDecision,
    ContactPolicy,
)
from app.conversations.directories import (
    CounterpartDirectory,
    FriendDirectory,
    ShadowDirectory,
    permits_contact,
)
from app.conversations.events import ConversationAnalytics
from app.conversations.memories import MemoryProposalWriter, NoMemoryProposalWriter
from app.conversations.models import (
    Message,
    MessageHold,
    Thread,
    ThreadParticipant,
    ThreadProposal,
)
from app.conversations.pagination import decode_cursor, encode_cursor
from app.conversations.problem import ConversationProblem
from app.conversations.proposals import ActionProposalWriter
from app.conversations.repository import TAKEOVER_LABEL
from app.conversations.runtime_client import (
    TurnClient,
    TurnMalformed,
    TurnRejected,
    TurnUnavailable,
    turn_idempotency_key,
)
from app.conversations.safety_jobs import (
    PARTICIPANT_AGE_ADULT,
    SafetyCheckContext,
    SafetyDirection,
    SafetyJobQueue,
    SafetyJobsUnavailable,
)
from app.conversations.schemas import (
    CreateMessageRequest,
    CreateThreadRequest,
    FriendCandidate,
    MessageHoldView,
    MessageModel,
    MessagePage,
    SessionMessageSearchRequest,
    SessionMessageSearchResponse,
    ThreadContextRequest,
    ThreadContextResponse,
    ThreadDetail,
    ThreadListItem,
    ThreadMessage,
    ThreadModel,
    ThreadPage,
    ThreadParticipantModel,
    ThreadProposalCard,
    ThreadProposalModel,
    ThreadProposalSendResult,
    TurnActionProposal,
    TurnContext,
    TurnRequest,
    TurnResult,
    TurnThreadProposal,
    UpdateThreadProposalRequest,
    UpdateThreadRequest,
    UserSummary,
    thread_pause_causes,
)
from app.errors import ProblemException
from app.memory.schemas import MemoryCandidate
from app.persistence.database import Database
from app.persistence.models.enums import (
    DisclosureState,
    FriendshipStatus,
    MessageStatus,
    ParticipantRole,
    SenderType,
    ShadowConsent,
    ThreadKind,
    ThreadProposalStatus,
    ThreadStatus,
)

_OWNER_PAUSE_CAUSE = "owner"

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
_SAFETY_CHECK_UNAVAILABLE = (
    "The safety check could not be queued, so the message was not sent. Try again in a moment."
)
_SAFETY_REPLY_UNAVAILABLE = (
    "The shadow's reply could not be safety-checked, so the thread is paused and "
    "nothing was sent on your behalf. Try again in a moment."
)
# A session has no other participant and no pause control, so a failed turn keeps
# it writable and the next message retries (FEAT-004, Screen 8). Plain words only.
_SESSION_UNAVAILABLE_FALLBACK = (
    "Your shadow couldn't reply just now. Your message is saved — try again in a moment."
)
_SESSION_LOW_CONFIDENCE_FALLBACK = (
    "Your shadow wasn't sure how to answer. Try again, or say it another way."
)
_SESSION_SAFETY_FALLBACK = (
    "Your shadow's reply couldn't be checked, so nothing was sent. Try again in a moment."
)
_SYSTEM_LABEL = "System notice"
_REPEAT_LABEL = "Repeat question"
_DISCLOSURE_LABEL_MAX_LENGTH = 120
# The conversation list titles an owner-shadow session from the owner's first
# message, cut to the Session.title bound the specification declares (C-001
# revision 23, FEAT-004, Screen 7).
_SESSION_TITLE_MAX_LENGTH = 80

logger = logging.getLogger("app.conversations")


def _as_utc(value: datetime) -> datetime:
    """Normalize a database timestamp to UTC (SQLite returns naive values)."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _normalize_question(body: str) -> str:
    return " ".join("".join(char.lower() if char.isalnum() else " " for char in body).split())


def _parse_candidates(
    raw_candidates: Sequence[dict[str, object]] | None,
) -> list[MemoryCandidate]:
    """Validate the runtime's candidate projections before they reach the store.

    A candidate that does not match C-003's declared shape is filtered out, never
    written with guessed values. The turn's outcome then reports what actually
    exists rather than what the runtime claimed.
    """
    candidates: list[MemoryCandidate] = []
    for raw in raw_candidates or ():
        try:
            candidates.append(MemoryCandidate.model_validate(raw))
        except ValidationError:
            logger.warning("a memory candidate did not match its declared shape")
    return candidates


class ConversationService:
    """Domain rules for threads, participants, messages, and turn delivery."""

    def __init__(
        self,
        *,
        database: Database,
        turns: TurnClient,
        counterparts: CounterpartDirectory,
        shadows: ShadowDirectory,
        friends: FriendDirectory,
        proposals: ActionProposalWriter,
        safety: SafetyJobQueue,
        memories: MemoryProposalWriter | None = None,
        approvals: PendingApprovalReader | None = None,
        contact_policy: ContactPolicy | None = None,
        analytics: ConversationAnalytics | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._database = database
        self._turns = turns
        self._counterparts = counterparts
        self._shadows = shadows
        self._friends = friends
        self._proposals = proposals
        self._safety = safety
        self._memories = memories or NoMemoryProposalWriter()
        self._approvals = approvals or NoPendingApprovals()
        self._contact_policy = contact_policy or AllowContactPolicy()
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
            counterpart_user_ids: set[str] | None = None
            if query:
                candidate_ids = await repository.list_counterpart_user_ids(
                    uow.session, user_id=user_id
                )
                summaries = await self._counterparts.get_many(candidate_ids)
                needle = query.casefold()
                counterpart_user_ids = {
                    identifier
                    for identifier, summary in summaries.items()
                    if needle in summary.displayName.casefold()
                }
            rows = await repository.list_threads(
                uow.session,
                user_id=user_id,
                status=status,
                kind=kind,
                query=query,
                counterpart_user_ids=counterpart_user_ids,
                cursor=cursor,
                limit=limit,
            )
            has_more = len(rows) > limit
            page_rows = rows[:limit]
            thread_ids = [row.id for row in page_rows]
            owner_thread_ids = [
                row.id for row in page_rows if row.kind is ThreadKind.OWNER_SHADOW
            ]
            first_owner_messages = await repository.first_owner_message_bodies(
                uow.session, thread_ids=owner_thread_ids, owner_user_id=user_id
            )
            latest = await repository.latest_messages_for_threads(uow.session, thread_ids)
            holds = await repository.holds_for_messages(
                uow.session, [message.id for message in latest.values()]
            )
            counterparts = await self._counterpart_summaries(uow.session, user_id, thread_ids)
            pending = await self._approvals.pending_decisions(
                thread_ids, owner_user_id=user_id, now=now
            )

            items: list[ThreadListItem] = []
            for thread in page_rows:
                decision = pending.get(thread.id)
                waiting = decision is not None
                if waiting_for_owner is True and not waiting:
                    continue
                if waiting_for_owner is False and waiting:
                    continue
                last_message = latest.get(thread.id)
                first_owner_message = first_owner_messages.get(thread.id)
                items.append(
                    ThreadListItem(
                        thread=_thread_model(thread),
                        title=(
                            None
                            if first_owner_message is None
                            else first_owner_message[:_SESSION_TITLE_MAX_LENGTH]
                        ),
                        counterpart=counterparts.get(thread.id),
                        lastMessage=(
                            None
                            if last_message is None
                            else _thread_message(last_message, holds.get(last_message.id))
                        ),
                        waitingForOwner=waiting,
                        pendingDecision=decision,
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
        self,
        *,
        user_id: str,
        thread_id: str,
        cursor: str | None,
        limit: int,
        query: str | None = None,
    ) -> MessagePage:
        _cursor_or_bad_request(cursor)
        async with self._database.unit_of_work() as uow:
            thread = await repository.get_thread_for_participant(
                uow.session, thread_id=thread_id, user_id=user_id
            )
            if thread is None:
                raise _not_found()
            rows = await repository.list_messages(
                uow.session,
                thread_id=thread_id,
                cursor=cursor,
                limit=limit,
                query=query,
            )
            has_more = len(rows) > limit
            page_rows = rows[:limit]
            holds = await repository.holds_for_messages(
                uow.session, [row.id for row in page_rows]
            )
            next_cursor = None
            if has_more and page_rows:
                last = page_rows[-1]
                next_cursor = encode_cursor(_as_utc(last.created_at), last.id)
        return MessagePage(
            items=[
                _thread_message(row, holds.get(row.id)) for row in page_rows
            ],
            nextCursor=next_cursor,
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
                friendship = await self._friends.get_for_participant(
                    friendship_id=payload.friendshipId, user_id=user_id
                )
                if friendship is None:
                    raise _not_found("The friendship was not found.")
                other_id = (
                    friendship.addresseeId
                    if friendship.requesterId == user_id
                    else friendship.requesterId
                )
                if not permits_contact(friendship):
                    raise ProblemException(
                        status=403, detail="Shadow contact is not available for this friendship."
                    )
                if await self._friends.blocks_between(user_id, other_id):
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
                account = await self._counterparts.get(user_id)
                if account is None:
                    raise _not_found("The account was not found.")
                # The owner may hold several sessions; each owner-shadow thread is
                # one session, so a new one never conflicts with an open sibling
                # (C-001 revision 23, FEAT-004).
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

        # A session opens empty with its composer focused; only a friend
        # thread opens with the shadow's first message (FEAT-004, Screen 8).
        if payload.kind is ThreadKind.SHADOW_SHADOW:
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
        paused = False
        resumed = False
        now = self._clock()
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
                if payload.status != ThreadStatus.CLOSED:
                    await self._require_owner_pause_allowed(
                        uow.session, thread, user_id
                    )
                if payload.status == ThreadStatus.PAUSED:
                    # FEAT-004: either participant may add the owner cause, and
                    # it never replaces an existing safety or provider cause.
                    paused = self._add_owner_pause(thread, user_id)
                elif payload.status == ThreadStatus.ACTIVE:
                    self._remove_owner_pause(thread, user_id)
                    resumed = True
                else:
                    thread.status = payload.status
                    # The close time is written once by the transition that ends
                    # the thread and never moved afterward (C-001 revision 19).
                    if thread.closed_at is None:
                        thread.closed_at = now
            result = _thread_model(thread)
        if paused:
            self._analytics.thread_paused(user_id=user_id, cause=_OWNER_PAUSE_CAUSE)
        if resumed:
            self._analytics.thread_resumed(user_id=user_id, cause=_OWNER_PAUSE_CAUSE)
        return result

    async def _require_owner_pause_allowed(
        self, session: AsyncSession, thread: Thread, user_id: str
    ) -> None:
        """Refuse an owner pause or resume the thread state cannot carry (FEAT-004).

        Screen 8 offers no pause control on an owner-shadow, blocked, ended, or
        consent-ended thread, and a closed thread is already refused above.
        """
        if thread.kind is ThreadKind.OWNER_SHADOW:
            raise ProblemException(
                status=409, detail="An owner-shadow thread cannot be paused."
            )
        participants = await repository.list_participants(session, thread.id)
        other = next(
            (
                participant.user_id
                for participant in participants
                if participant.user_id != user_id
            ),
            None,
        )
        if other is None:
            raise ProblemException(status=409, detail="This thread cannot be paused.")
        if await self._friends.blocks_between(user_id, other):
            raise ProblemException(
                status=409, detail="A blocked thread cannot be paused."
            )
        friendship = await self._friends.find_friendship(user_id, other)
        if not permits_contact(friendship):
            raise ProblemException(
                status=409, detail="Shadow contact for this thread has ended."
            )

    def _add_owner_pause(self, thread: Thread, user_id: str) -> bool:
        """Add the owner cause, preserving any safety or provider cause (C-001 rev 14)."""
        causes = thread_pause_causes(thread.status, list(thread.pause_causes or []))
        added = _OWNER_PAUSE_CAUSE not in causes
        if added:
            causes.append(_OWNER_PAUSE_CAUSE)
            thread.paused_by_user_id = user_id
            thread.paused_at = self._clock()
        elif thread.paused_by_user_id is None:
            thread.paused_by_user_id = user_id
        if added or thread.paused_at is None:
            thread.paused_at = self._clock()
        thread.pause_causes = causes
        thread.status = ThreadStatus.PAUSED
        return added

    def _remove_owner_pause(self, thread: Thread, user_id: str) -> None:
        """Clear only the caller's owner cause; other causes keep the thread paused."""
        if thread.status is not ThreadStatus.PAUSED:
            raise ProblemException(status=409, detail="This thread is not paused.")
        causes = thread_pause_causes(thread.status, list(thread.pause_causes or []))
        if (
            _OWNER_PAUSE_CAUSE not in causes
            or thread.paused_by_user_id != user_id
        ):
            # A safety or provider pause has no owner to resume it (FEAT-004).
            raise ProblemException(
                status=403,
                detail="Only the owner who paused this thread can resume it.",
            )
        remaining = [cause for cause in causes if cause != _OWNER_PAUSE_CAUSE]
        thread.pause_causes = remaining
        thread.paused_by_user_id = None
        thread.paused_at = None
        thread.status = ThreadStatus.PAUSED if remaining else ThreadStatus.ACTIVE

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
            account = await self._counterparts.get(user_id)
            display_name = "The owner" if account is None else account.displayName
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
    ) -> ThreadMessage:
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
            # A session is never paused by a failed turn; a legacy pause with no
            # cause (the old fallback) clears here so this message retries. A
            # safety pause carries its cause and waits for the reviewer.
            if (
                thread.kind is ThreadKind.OWNER_SHADOW
                and thread.status is ThreadStatus.PAUSED
                and not (thread.pause_causes or [])
            ):
                thread.status = ThreadStatus.ACTIVE
            # FEAT-004: a pause holds shadow replies, never the owners. Both
            # participants keep writing while the thread is paused; the turn is
            # not dispatched so no shadow reply can land in the paused thread.
            paused = thread.status == ThreadStatus.PAUSED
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
            # FEAT-011: the message is not delivered until the safety worker
            # decides. Publishing inside this transaction means a queue outage
            # rolls the message back instead of storing an unchecked send.
            try:
                await self._safety.enqueue_check(
                    SafetyCheckContext(
                        message_id=message.id,
                        thread_id=thread_id,
                        sender_type=SenderType.HUMAN.value,
                        direction=SafetyDirection.INCOMING,
                        participant_age_status=PARTICIPANT_AGE_ADULT,
                    ),
                    occurred_at=_as_utc(message.created_at),
                )
            except SafetyJobsUnavailable as exc:
                raise ProblemException(
                    status=503, detail=_SAFETY_CHECK_UNAVAILABLE
                ) from exc
            taken_over = await repository.has_takeover(uow.session, thread_id)
            result = _thread_message(message)

        if not taken_over and not paused:
            await self._dispatch_turn(
                thread_id,
                triggering_message_id=result.message.id,
                sender_type=SenderType.HUMAN,
            )
        return result

    # -- Thread proposals --------------------------------------------------

    async def update_thread_proposal(
        self,
        *,
        user_id: str,
        proposal_id: str,
        payload: UpdateThreadProposalRequest,
    ) -> ThreadProposalModel:
        """Edit a proposal's draft while it is still waiting for the owner."""
        async with self._database.unit_of_work() as uow:
            proposal = await repository.get_thread_proposal_for_update(
                uow.session, proposal_id=proposal_id, owner_user_id=user_id
            )
            if proposal is None:
                raise _not_found()
            if proposal.status is not ThreadProposalStatus.PROPOSED:
                raise ProblemException(
                    status=409, detail="This proposal has already been decided."
                )
            proposal.draft_body = payload.draftBody
            return _thread_proposal_model(proposal)

    async def send_thread_proposal(
        self, *, user_id: str, proposal_id: str
    ) -> ThreadProposalSendResult:
        """Open the proposed friend thread and send the draft as its first message.

        The send is refused while the friendship is not accepted, consent is
        none, either owner has blocked the other, policy blocks contact, or the
        proposal was already decided. A refused send opens nothing (FEAT-004,
        C-001 revision 21).
        """
        now = self._clock()
        async with self._database.unit_of_work() as uow:
            proposal = await repository.get_thread_proposal_for_update(
                uow.session, proposal_id=proposal_id, owner_user_id=user_id
            )
            if proposal is None:
                raise _not_found()
            if proposal.status is not ThreadProposalStatus.PROPOSED:
                raise ProblemException(
                    status=409, detail="This proposal has already been decided."
                )
            friendship = await self._friends.get_for_participant(
                friendship_id=proposal.friendship_id, user_id=user_id
            )
            if friendship is None:
                raise ProblemException(
                    status=409, detail="Shadow contact for this friend has ended."
                )
            recipient_id = (
                friendship.addresseeId
                if friendship.requesterId == user_id
                else friendship.requesterId
            )
            if recipient_id != proposal.recipient_user_id:
                raise _not_found()
            if (
                friendship.status is not FriendshipStatus.ACCEPTED
                or friendship.shadowConsent is ShadowConsent.NONE
            ):
                raise ProblemException(
                    status=409, detail="Shadow contact for this friend has ended."
                )
            if await self._friends.blocks_between(user_id, recipient_id):
                raise ProblemException(
                    status=409, detail="Contact with this friend has ended."
                )
            group_ids = await self._friends.list_group_ids(
                owner_id=user_id, other_user_id=recipient_id
            )
            decision = await self._contact_policy.evaluate(
                owner_user_id=user_id,
                friendship_id=proposal.friendship_id,
                group_ids=group_ids,
            )
            if decision.blocked:
                raise ProblemException(
                    status=409,
                    detail=decision.reason or "A policy rule blocks contact with this friend.",
                )
            shadow = await self._shadows.get(user_id)
            if shadow is None:
                raise ProblemException(
                    status=409, detail="The shadow is not available to open this thread."
                )
            existing = await repository.find_open_thread_for_pair(
                uow.session, first_user_id=user_id, second_user_id=recipient_id
            )
            if existing is not None:
                raise ProblemException(
                    status=409, detail="An open thread already exists with this friend."
                )
            # Sending one proposal cancels the others the owner left open for
            # the same friend, so one intent never opens two threads (FEAT-004).
            for other in await repository.list_open_proposals_for_friendship(
                uow.session,
                owner_user_id=user_id,
                friendship_id=proposal.friendship_id,
                exclude_id=proposal.id,
            ):
                other.status = ThreadProposalStatus.CANCELLED
                other.decided_at = now
            thread = await repository.add_thread(
                uow.session,
                kind=ThreadKind.SHADOW_SHADOW,
                status=ThreadStatus.ACTIVE,
                created_at=now,
            )
            await repository.add_participant(
                uow.session,
                thread_id=thread.id,
                user_id=user_id,
                role=ParticipantRole.OWNER,
                joined_at=now,
            )
            await repository.add_participant(
                uow.session,
                thread_id=thread.id,
                user_id=recipient_id,
                role=ParticipantRole.RECIPIENT,
                joined_at=now,
            )
            message = await repository.add_message(
                uow.session,
                thread_id=thread.id,
                sender_type=SenderType.SHADOW,
                body=proposal.draft_body,
                disclosure_label=_proposal_disclosure_label(shadow.name),
                status=MessageStatus.SENT,
                created_at=now,
                sender_shadow_id=shadow.id,
            )
            # FEAT-011: a first shadow message is not delivered until the safety
            # worker decides. A queue outage rolls the thread and proposal back.
            try:
                await self._safety.enqueue_check(
                    SafetyCheckContext(
                        message_id=message.id,
                        thread_id=thread.id,
                        sender_type=SenderType.SHADOW.value,
                        direction=SafetyDirection.OUTGOING,
                        participant_age_status=PARTICIPANT_AGE_ADULT,
                    ),
                    occurred_at=_as_utc(message.created_at),
                )
            except SafetyJobsUnavailable as exc:
                raise ProblemException(
                    status=503, detail=_SAFETY_CHECK_UNAVAILABLE
                ) from exc
            proposal.status = ThreadProposalStatus.CONFIRMED
            proposal.thread_id = thread.id
            proposal.decided_at = now
            result = ThreadProposalSendResult(
                proposal=_thread_proposal_model(proposal),
                thread=_thread_model(thread),
                message=_message_model(message),
            )
        self._analytics.thread_proposal_confirmed(
            user_id=user_id, status=ThreadProposalStatus.CONFIRMED.value
        )
        self._analytics.thread_spawned(
            user_id=user_id, kind=ThreadKind.SHADOW_SHADOW.value
        )
        return result

    async def cancel_thread_proposal(
        self, *, user_id: str, proposal_id: str
    ) -> ThreadProposalModel:
        """Cancel a waiting proposal without opening a thread or sending."""
        now = self._clock()
        async with self._database.unit_of_work() as uow:
            proposal = await repository.get_thread_proposal_for_update(
                uow.session, proposal_id=proposal_id, owner_user_id=user_id
            )
            if proposal is None:
                raise _not_found()
            if proposal.status is not ThreadProposalStatus.PROPOSED:
                raise ProblemException(
                    status=409, detail="This proposal has already been decided."
                )
            proposal.status = ThreadProposalStatus.CANCELLED
            proposal.decided_at = now
            result = _thread_proposal_model(proposal)
        self._analytics.thread_proposal_cancelled(
            user_id=user_id, status=ThreadProposalStatus.CANCELLED.value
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
                users = await self._counterparts.get_many(
                    {participant.user_id for participant in participants}
                )
                owner = _participant_with_role(participants, ParticipantRole.OWNER)
                recipient = _participant_with_role(participants, ParticipantRole.RECIPIENT)
                owner_user = None if owner is None else users.get(owner.user_id)
                recipient_user = None if recipient is None else users.get(recipient.user_id)
                if owner_user is None:
                    raise ConversationProblem.dependency_unavailable()
                shadow = await self._shadows.get(owner_user.id)
                if shadow is None:
                    raise ConversationProblem.dependency_unavailable()
                consent: ShadowConsent | None = None
                friendship_id: str | None = None
                group_ids: list[str] = []
                if thread.kind is ThreadKind.SHADOW_SHADOW and recipient_user is not None:
                    friendship = await self._friends.find_friendship(
                        owner_user.id, recipient_user.id
                    )
                    if friendship is not None:
                        consent = (
                            friendship.shadowConsent
                            if friendship.status == FriendshipStatus.ACCEPTED
                            else ShadowConsent.NONE
                        )
                        friendship_id = friendship.id
                    group_ids = await self._friends.list_group_ids(
                        owner_id=owner_user.id,
                        other_user_id=recipient_user.id,
                    )
                friend_candidates = (
                    await self._friend_candidates(uow.session, owner_user.id)
                    if thread.kind is ThreadKind.OWNER_SHADOW
                    else []
                )
                response = ThreadContextResponse(
                    thread=_thread_model(thread),
                    participants=[_participant_model(row) for row in participants],
                    # C-005 context is the runtime's read model, not the owner
                    # view; a hold is exposed through the owner message page.
                    messages=[_message_model(row) for row in messages],
                    ownerDisplayName=owner_user.displayName,
                    recipientDisplayName=(
                        None if recipient_user is None else recipient_user.displayName
                    ),
                    shadowConsent=consent,
                    friendshipId=friendship_id,
                    groupIds=group_ids,
                    friendCandidates=friend_candidates,
                    shadowId=shadow.id,
                    shadowName=shadow.name,
                    shadowTone=shadow.tone,
                    generatedAt=self._clock(),
                )
                return response
        except SQLAlchemyError as exc:
            raise ConversationProblem.dependency_unavailable() from exc

    async def search_session_messages(
        self, payload: SessionMessageSearchRequest
    ) -> SessionMessageSearchResponse:
        """Search one session's messages for the harness (C-005 revision 6).

        The service resolves the session's owner from the thread the request
        names and reads only that thread's messages, so a search never crosses
        into another session. Before separate sessions ship, the owner-shadow
        thread is the session (FEAT-004, Flow 12).
        """
        try:
            async with self._database.unit_of_work() as uow:
                thread = await repository.get_thread(uow.session, payload.threadId)
                if thread is None:
                    raise ConversationProblem.not_found()
                participants = await repository.list_participants(
                    uow.session, payload.threadId
                )
                owner = _participant_with_role(participants, ParticipantRole.OWNER)
                if owner is None:
                    raise ConversationProblem.not_found()
                messages = await repository.search_messages(
                    uow.session,
                    thread_id=payload.threadId,
                    query=payload.query,
                    limit=payload.limit,
                )
                return SessionMessageSearchResponse(
                    messages=[_message_model(message) for message in messages]
                )
        except SQLAlchemyError as exc:
            raise ConversationProblem.dependency_unavailable() from exc

    async def _friend_candidates(
        self, session: AsyncSession, owner_user_id: str
    ) -> list[FriendCandidate]:
        """Project the owner's accepted friendships into C-005 friend candidates.

        C-005 revision 5 lets the runtime name a friend only from this list. A
        blocked friendship stays on it with ``blocked`` true so the runtime
        renders the blocked proposal state; the send re-checks consent, block,
        and policy before anything opens. C-005 revision 6 adds the friend's
        open thread and pending dispatch, so the harness continues or reports
        that state instead of dispatching a second (FEAT-004, Flow 12). The list
        is empty for a thread that already has its one friend.
        """
        candidates: list[FriendCandidate] = []
        for candidate in await self._friends.list_accepted_friendships(
            user_id=owner_user_id
        ):
            recipient = candidate.recipient
            group_ids = await self._friends.list_group_ids(
                owner_id=owner_user_id, other_user_id=recipient.id
            )
            blocked = await self._friends.blocks_between(
                owner_user_id, recipient.id
            )
            open_thread = await repository.find_open_thread_for_pair(
                session,
                first_user_id=owner_user_id,
                second_user_id=recipient.id,
            )
            pending = await repository.find_pending_proposal(
                session,
                owner_user_id=owner_user_id,
                friendship_id=candidate.friendship.id,
            )
            candidates.append(
                FriendCandidate(
                    friendshipId=candidate.friendship.id,
                    recipientUserId=recipient.id,
                    recipientDisplayName=recipient.displayName,
                    shadowConsent=candidate.friendship.shadowConsent,
                    blocked=blocked,
                    groupIds=group_ids,
                    openThreadId=None if open_thread is None else open_thread.id,
                    openThreadStatus=(
                        None if open_thread is None else open_thread.status
                    ),
                    openThreadLastMessageAt=(
                        None
                        if open_thread is None
                        else _as_utc(open_thread.last_message_at)
                    ),
                    pendingProposalId=None if pending is None else pending.id,
                )
            )
        return candidates

    # -- Turn dispatch -----------------------------------------------------

    async def _dispatch_opening_turn(self, thread_id: str, *, user_id: str) -> None:
        async with self._database.unit_of_work() as uow:
            thread = await repository.get_thread(uow.session, thread_id)
            if thread is None or thread.status is not ThreadStatus.ACTIVE:
                return
            if await repository.has_takeover(uow.session, thread_id):
                return
        shadow = await self._shadows.get(user_id)
        if shadow is None:
            return
        # C-003 names a triggering Message; an opening turn has no human message,
        # so the API supplies one stable identifier for the thread's first turn.
        await self._dispatch_turn(
            thread_id,
            triggering_message_id=f"opening:{thread_id}",
            sender_type=SenderType.SYSTEM,
            owner_shadow_id=shadow.id,
            owner_user_id=user_id,
        )

    async def _dispatch_turn(
        self,
        thread_id: str,
        *,
        triggering_message_id: str,
        sender_type: SenderType,
        owner_shadow_id: str | None = None,
        owner_user_id: str | None = None,
    ) -> None:
        if owner_shadow_id is None:
            async with self._database.unit_of_work() as uow:
                participants = await repository.list_participants(uow.session, thread_id)
                owner = _participant_with_role(participants, ParticipantRole.OWNER)
                if owner is None:
                    return
                owner_user_id = owner.user_id
            shadow = await self._shadows.get(owner_user_id)
            if shadow is None:
                return
            owner_shadow_id = shadow.id
        if owner_user_id is None:
            return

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
        except TurnUnavailable as exc:
            # The reason belongs in the log, never in the owner's copy.
            logger.warning("turn unavailable for %s: %s", thread_id, exc)
            await self._fallback(
                thread_id, _UNAVAILABLE_FALLBACK, _SESSION_UNAVAILABLE_FALLBACK
            )
            return
        except TurnRejected as exc:
            if exc.code == "consent_withdrawn":
                await self._pause(thread_id)
                return
            logger.warning("turn rejected for %s: %s", thread_id, exc.code)
            await self._fallback(
                thread_id, _UNAVAILABLE_FALLBACK, _SESSION_UNAVAILABLE_FALLBACK
            )
            return
        except TurnMalformed as exc:
            logger.warning("turn malformed for %s: %s", thread_id, exc)
            await self._fallback(
                thread_id, _UNAVAILABLE_FALLBACK, _SESSION_UNAVAILABLE_FALLBACK
            )
            return
        try:
            await self._apply_result(
                thread_id,
                result,
                owner_shadow_id=owner_shadow_id,
                owner_user_id=owner_user_id,
                turn_key=request.idempotencyKey,
                sender_type=request.senderType,
            )
        except SafetyJobsUnavailable:
            # The reply transaction rolled back; nothing unchecked is stored.
            await self._fallback(
                thread_id, _SAFETY_REPLY_UNAVAILABLE, _SESSION_SAFETY_FALLBACK
            )

    async def _apply_result(
        self,
        thread_id: str,
        result: TurnResult,
        *,
        owner_shadow_id: str,
        owner_user_id: str,
        turn_key: str,
        sender_type: SenderType,
    ) -> None:
        if result.resultType == "reply":
            reply = result.reply
            if reply is None or not reply.disclosureLabel.strip():
                # A shadow message without a disclosure label is never delivered.
                await self._fallback(
                    thread_id, _UNAVAILABLE_FALLBACK, _SESSION_UNAVAILABLE_FALLBACK
                )
                return
            if reply.intent == "handoff" or result.confidence < _LOW_CONFIDENCE:
                await self._fallback(
                    thread_id, _LOW_CONFIDENCE_FALLBACK, _SESSION_LOW_CONFIDENCE_FALLBACK
                )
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
                        friendship = await self._friends.find_friendship(
                            owner.user_id, recipient.user_id
                        )
                        if not permits_contact(friendship):
                            # Consent withdrawal stops a new shadow message even
                            # when a turn was already in flight (C-001 guarantee).
                            thread.status = ThreadStatus.PAUSED
                            return
                # C-003 revision 5, FEAT-002: only an owner-shadow reply to
                # an owner statement reports an outcome and carries candidates.
                # A shadow-to-shadow reply and a turn with no owner statement
                # keep null even if a runtime sent a value.
                memory_outcome: str | None = None
                if (
                    thread.kind is ThreadKind.OWNER_SHADOW
                    and sender_type is SenderType.HUMAN
                ):
                    memory_outcome = await self._record_turn_candidates(
                        uow.session,
                        shadow_id=owner_shadow_id,
                        thread_id=thread_id,
                        reported=reply.memoryOutcome,
                        raw_candidates=result.memoryCandidates,
                    )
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
                    # FEAT-011: the shadow message is submitted, not delivered,
                    # until the safety worker returns its decision.
                    status=MessageStatus.SENT,
                    created_at=now,
                    sender_shadow_id=owner_shadow_id,
                    memory_outcome=memory_outcome,
                )
                # A queue failure aborts this transaction, so no unchecked
                # shadow message is stored and the caller pauses the thread.
                await self._safety.enqueue_check(
                    SafetyCheckContext(
                        message_id=message.id,
                        thread_id=thread_id,
                        sender_type=SenderType.SHADOW.value,
                        direction=SafetyDirection.OUTGOING,
                        participant_age_status=PARTICIPANT_AGE_ADULT,
                    ),
                    occurred_at=_as_utc(message.created_at),
                )
                await repository.touch_thread(uow.session, thread, _as_utc(message.created_at))
                # A settled outcome ends a friend thread. The owner-shadow
                # thread is the owner's session and keeps running after any
                # reply, including a confirmation; sessions end only by an
                # explicit action or account deletion (FEAT-004).
                if (
                    reply.intent == "confirmation"
                    and thread.kind is ThreadKind.SHADOW_SHADOW
                ):
                    thread.status = ThreadStatus.CLOSED
                    # The settled outcome fixes the close time in the same
                    # transaction that ends the thread (C-001 revision 19).
                    if thread.closed_at is None:
                        thread.closed_at = now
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
                self._analytics.shadow_message_sent(
                    user_id=owner_user_id, kind=kind
                )
                if resolved:
                    for participant_id in participant_ids:
                        self._analytics.thread_resolved(
                            user_id=participant_id, kind=kind
                        )
            return
        if result.resultType == "thread_proposal":
            # FEAT-004: the shadow proposes a friend thread; the owner decides.
            # Nothing is created here but the proposal itself.
            await self._record_thread_proposal(
                thread_id,
                proposal=result.threadProposal,
                owner_user_id=owner_user_id,
            )
            return
        if result.resultType == "action_proposal":
            # FEAT-004: policy asks for a decision, so the thread pauses. The
            # actions module owns the Action and Approval rows and applies its
            # own policy check; this path only supplies the thread context.
            await self._record_proposal(
                thread_id,
                turn_key=turn_key,
                proposal=result.actionProposal,
                owner_shadow_id=owner_shadow_id,
                owner_user_id=owner_user_id,
            )
            return
        # A conversation turn returns a reply or a handoff; anything else is a
        # configuration mismatch, so the declared fallback applies.
        await self._fallback(
            thread_id, _UNAVAILABLE_FALLBACK, _SESSION_UNAVAILABLE_FALLBACK
        )

    async def _record_turn_candidates(
        self,
        session: AsyncSession,
        *,
        shadow_id: str,
        thread_id: str,
        reported: str | None,
        raw_candidates: Sequence[dict[str, object]] | None,
    ) -> str | None:
        """Record a reply's extracted candidates and settle its memory outcome.

        FEAT-002 makes the reply, its outcome, and the memories it proposes one
        result, so the candidates are written through the Memory Service on the
        turn's session. They run inside a savepoint: a failed write leaves the
        reply intact, reports nothing extracted, and never fabricates a memory.
        Neither the candidates nor the exception text reach the log.
        """
        candidates = _parse_candidates(raw_candidates)
        if not candidates and reported != "proposed":
            return reported
        try:
            async with session.begin_nested():
                recorded = await self._memories.record_candidates(
                    session,
                    shadow_id=shadow_id,
                    candidates=candidates,
                    source_thread_id=thread_id,
                )
        except Exception as exc:
            logger.warning(
                "memory candidates were not recorded; nothing was saved",
                extra={
                    "threadId": thread_id,
                    "candidateCount": len(candidates),
                    "errorType": type(exc).__name__,
                },
            )
            return "nothing_extracted"
        # A proposed outcome is only truthful when a proposed memory exists;
        # every duplicate or filtered candidate therefore reports nothing.
        return "proposed" if recorded else "nothing_extracted"

    async def _record_thread_proposal(
        self,
        thread_id: str,
        *,
        proposal: TurnThreadProposal | None,
        owner_user_id: str,
    ) -> None:
        """Persist the proposal a turn returned, never a thread or a message.

        The proposal is shown in the owner's shadow conversation and waits for
        the owner. Consent state is checked at send, not here, so a consent-none
        proposal still reaches the owner with the state the card declares
        (FEAT-004, C-003 revision 8, C-001 revision 21).
        """
        if proposal is None:
            return
        created = False
        async with self._database.unit_of_work() as uow:
            thread = await repository.get_thread(uow.session, thread_id)
            if thread is None or thread.status is not ThreadStatus.ACTIVE:
                return
            if thread.kind is not ThreadKind.OWNER_SHADOW:
                return
            if await repository.has_takeover(uow.session, thread_id):
                return
            friendship = await self._friends.get_for_participant(
                friendship_id=proposal.friendshipId, user_id=owner_user_id
            )
            if friendship is None:
                return
            recipient_id = (
                friendship.addresseeId
                if friendship.requesterId == owner_user_id
                else friendship.requesterId
            )
            if recipient_id != proposal.recipientUserId:
                return
            await repository.add_thread_proposal(
                uow.session,
                owner_user_id=owner_user_id,
                friendship_id=proposal.friendshipId,
                recipient_user_id=proposal.recipientUserId,
                draft_body=proposal.draftBody,
                status=ThreadProposalStatus.PROPOSED,
                created_at=self._clock(),
            )
            created = True
        if created:
            self._analytics.thread_proposal_shown(
                user_id=owner_user_id, status=ThreadProposalStatus.PROPOSED.value
            )

    async def _record_proposal(
        self,
        thread_id: str,
        *,
        turn_key: str,
        proposal: TurnActionProposal | None,
        owner_shadow_id: str,
        owner_user_id: str,
    ) -> None:
        """Record a turn's proposal, then pause the thread on its approval.

        The actions module owns the Action and Approval rows and applies policy.
        This path contributes the C-005 relationship and group scope plus the
        C-003 turn key; a replayed turn therefore returns the first Action. A
        turn that lost its thread, consent, or ownership writes nothing.
        """
        if proposal is None:
            await self._fallback(
                thread_id, _UNAVAILABLE_FALLBACK, _SESSION_UNAVAILABLE_FALLBACK
            )
            return
        relationship_id: str | None = None
        group_ids: list[str] = []
        async with self._database.unit_of_work() as uow:
            thread = await repository.get_thread(uow.session, thread_id)
            if thread is None or thread.status is not ThreadStatus.ACTIVE:
                return
            if await repository.has_takeover(uow.session, thread_id):
                return
            if thread.kind is ThreadKind.SHADOW_SHADOW:
                participants = await repository.list_participants(uow.session, thread_id)
                recipient = _participant_with_role(
                    participants, ParticipantRole.RECIPIENT
                )
                if recipient is None:
                    return
                friendship = await self._friends.find_friendship(
                    owner_user_id, recipient.user_id
                )
                if friendship is None or not permits_contact(friendship):
                    # Consent withdrew while the turn was in flight: the shadow
                    # proposes nothing and the thread pauses (C-001 guarantee).
                    thread.status = ThreadStatus.PAUSED
                    return
                relationship_id = friendship.id
                group_ids = await self._friends.list_group_ids(
                    owner_id=owner_user_id, other_user_id=recipient.user_id
                )
        await self._proposals.record(
            thread_id=thread_id,
            owner_user_id=owner_user_id,
            actor_shadow_id=owner_shadow_id,
            turn_key=turn_key,
            category=proposal.category,
            target_service=proposal.targetService,
            description=proposal.description,
            risk_level=proposal.riskLevel,
            reversible=proposal.reversible,
            cost_cents=proposal.costCents,
            relationship_id=relationship_id,
            group_ids=group_ids,
        )
        await self._pause(thread_id)

    async def _fallback(
        self, thread_id: str, body: str, session_body: str
    ) -> None:
        now = self._clock()
        async with self._database.unit_of_work() as uow:
            thread = await repository.get_thread(uow.session, thread_id)
            if thread is None or thread.status is ThreadStatus.CLOSED:
                return
            if await repository.has_takeover(uow.session, thread_id):
                return
            friend = thread.kind is ThreadKind.SHADOW_SHADOW
            # No reply is fabricated: the notice says the shadow did not answer.
            notice = await repository.add_message(
                uow.session,
                thread_id=thread_id,
                sender_type=SenderType.SYSTEM,
                body=body if friend else session_body,
                disclosure_label=_SYSTEM_LABEL,
                status=MessageStatus.DELIVERED,
                created_at=now,
            )
            await repository.touch_thread(uow.session, thread, _as_utc(notice.created_at))
            # Only a friend thread pauses: the other person must not be left
            # mid-conversation. A session stays active and retries next message.
            if friend:
                thread.status = ThreadStatus.PAUSED

    async def _pause(self, thread_id: str) -> None:
        async with self._database.unit_of_work() as uow:
            thread = await repository.get_thread(uow.session, thread_id)
            if thread is None or thread.status is ThreadStatus.CLOSED:
                return
            # A session is never paused by a turn path (FEAT-004).
            if thread.kind is not ThreadKind.SHADOW_SHADOW:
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
        friendship = await self._friends.find_friendship(user_id, other)
        if not permits_contact(friendship):
            raise ProblemException(
                status=403, detail="Shadow contact for this thread has ended."
            )
        if await self._friends.blocks_between(user_id, other):
            raise ProblemException(status=403, detail="Contact for this thread has ended.")

    async def _counterpart_summaries(
        self, session: AsyncSession, user_id: str, thread_ids: list[str]
    ) -> dict[str, UserSummary]:
        if not thread_ids:
            return {}
        rows = await repository.list_counterpart_participants(
            session, thread_ids=thread_ids, user_id=user_id
        )
        users = await self._counterparts.get_many({row.user_id for row in rows})
        summaries: dict[str, UserSummary] = {}
        for row in rows:
            user = users.get(row.user_id)
            if user is not None:
                summaries[row.thread_id] = user
        return summaries

    async def _detail(self, session: AsyncSession, thread: Thread) -> ThreadDetail:
        participants = await repository.list_participants(session, thread.id)
        user_ids = {participant.user_id for participant in participants}
        users = await self._counterparts.get_many(user_ids)
        shadows = await self._shadows.get_many(user_ids)
        ordered_users = [
            users[participant.user_id]
            for participant in participants
            if participant.user_id in users
        ]
        ordered_shadows = [
            shadows[participant.user_id]
            for participant in participants
            if participant.user_id in shadows
        ]
        proposals = None
        if thread.kind is ThreadKind.OWNER_SHADOW:
            owner = _participant_with_role(participants, ParticipantRole.OWNER)
            if owner is not None:
                proposals = await self._proposal_cards(
                    session, owner_user_id=owner.user_id
                )
        return ThreadDetail(
            thread=_thread_model(thread),
            participants=[_participant_model(row) for row in participants],
            users=ordered_users,
            shadows=ordered_shadows,
            proposals=proposals,
        )

    async def _proposal_cards(
        self, session: AsyncSession, *, owner_user_id: str
    ) -> list[ThreadProposalCard]:
        """Project the owner's proposals with the friend, consent, and status.

        The view is assembled from the modules that own each fact: identity for
        the friend summary, the friend graph for live consent and groups, policy
        for the contact decision, and this module for the spawned thread.
        """
        rows = await repository.list_thread_proposals_for_owner(
            session, owner_user_id=owner_user_id
        )
        if not rows:
            return []
        recipients = await self._counterparts.get_many(
            {row.recipient_user_id for row in rows}
        )
        cards: list[ThreadProposalCard] = []
        for row in rows:
            recipient = recipients.get(row.recipient_user_id)
            if recipient is None:
                # A deleted recipient can no longer be contacted; the proposal
                # is not shown rather than rendered without a friend.
                continue
            friendship = await self._friends.get_for_participant(
                friendship_id=row.friendship_id, user_id=owner_user_id
            )
            consent = (
                friendship.shadowConsent
                if friendship is not None
                and friendship.status is FriendshipStatus.ACCEPTED
                else ShadowConsent.NONE
            )
            decision = ContactDecision(blocked=False)
            if row.status is ThreadProposalStatus.PROPOSED and friendship is not None:
                group_ids = await self._friends.list_group_ids(
                    owner_id=owner_user_id, other_user_id=row.recipient_user_id
                )
                decision = await self._contact_policy.evaluate(
                    owner_user_id=owner_user_id,
                    friendship_id=row.friendship_id,
                    group_ids=group_ids,
                )
            spawned = None
            if row.thread_id is not None:
                spawned_thread = await repository.get_thread(session, row.thread_id)
                if spawned_thread is not None:
                    spawned = _thread_model(spawned_thread)
            cards.append(
                ThreadProposalCard(
                    proposal=_thread_proposal_model(row),
                    recipient=recipient,
                    shadowConsent=consent,
                    policyBlocked=decision.blocked,
                    policyReason=decision.reason,
                    thread=spawned,
                )
            )
        return cards


def _participant_with_role(
    participants: list[ThreadParticipant], role: ParticipantRole
) -> ThreadParticipant | None:
    return next((row for row in participants if row.role == role), None)


def _thread_proposal_model(row: ThreadProposal) -> ThreadProposalModel:
    return ThreadProposalModel(
        id=row.id,
        ownerUserId=row.owner_user_id,
        friendshipId=row.friendship_id,
        recipientUserId=row.recipient_user_id,
        draftBody=row.draft_body,
        status=row.status,
        threadId=row.thread_id,
        createdAt=_as_utc(row.created_at),
        decidedAt=None if row.decided_at is None else _as_utc(row.decided_at),
    )


def _proposal_disclosure_label(shadow_name: str) -> str:
    """The agent label the first spawned message carries (FEAT-009, Screen 8)."""
    return f"{shadow_name}, an AI agent"[:_DISCLOSURE_LABEL_MAX_LENGTH]


def _thread_model(thread: Thread) -> ThreadModel:
    return ThreadModel(
        id=thread.id,
        kind=thread.kind,
        status=thread.status,
        pauseCauses=thread_pause_causes(thread.status, thread.pause_causes or []),
        pausedByUserId=thread.paused_by_user_id,
        pausedAt=(
            None if thread.paused_at is None else _as_utc(thread.paused_at)
        ),
        disclosureState=thread.disclosure_state,
        createdAt=_as_utc(thread.created_at),
        lastMessageAt=_as_utc(thread.last_message_at),
        closedAt=None if thread.closed_at is None else _as_utc(thread.closed_at),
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
        memoryOutcome=row.memory_outcome,
        createdAt=_as_utc(row.created_at),
    )


def _thread_message(row: Message, hold: MessageHold | None = None) -> ThreadMessage:
    """Pair a Message with its sender-facing hold, never the reviewer identity."""
    return ThreadMessage(
        message=_message_model(row),
        hold=None if hold is None else _hold_view(hold),
    )


def _hold_view(row: MessageHold) -> MessageHoldView:
    return MessageHoldView(
        id=row.id,
        messageId=row.message_id,
        category=row.category,
        severity=row.severity,
        reason=row.reason,
        status=row.status,
        reviewedAt=None if row.reviewed_at is None else _as_utc(row.reviewed_at),
        createdAt=_as_utc(row.created_at),
    )


def _not_found(detail: str = "The requested resource was not found.") -> ProblemException:
    return ProblemException(status=404, detail=detail)


def _cursor_or_bad_request(cursor: str | None) -> None:
    if cursor is not None:
        try:
            decode_cursor(cursor)
        except ValueError as exc:
            raise ProblemException(status=400, detail="The cursor is not valid.") from exc


async def list_thread_ids_for_user(session: AsyncSession, *, user_id: str) -> list[str]:
    """Return every thread the account participates in, open or closed."""
    return await repository.list_thread_ids_for_user(session, user_id=user_id)


async def delete_messages_sent_by(
    session: AsyncSession, *, user_id: str, shadow_id: str | None
) -> None:
    """Remove messages the account or its shadow sent, in the caller's unit of work.

    FEAT-015 removes the account's messages within the removal window; the
    counterpart's messages stay in the thread.
    """
    await repository.delete_messages_sent_by(
        session, user_id=user_id, shadow_id=shadow_id
    )


async def close_open_threads_for_user(
    session: AsyncSession,
    *,
    user_id: str,
    closed_at: datetime | None = None,
) -> list[str]:
    """Close every open thread the account participates in, inside its unit of work.

    FEAT-015 ends the account's conversations when the deletion request is
    accepted, so no turn can reach a deleted participant and every counterpart
    sees a read-only thread. The close time is written once, on the transition,
    and never moved; an already-closed thread is left untouched (C-001 revision
    20, FEAT-004).
    """
    moment = closed_at if closed_at is not None else datetime.now(UTC)
    threads = await repository.list_open_threads_for_user(session, user_id=user_id)
    for thread in threads:
        thread.status = ThreadStatus.CLOSED
        if thread.closed_at is None:
            thread.closed_at = moment
    return [thread.id for thread in threads]


async def close_shadow_threads_for_pair(
    session: AsyncSession,
    *,
    first_user_id: str,
    second_user_id: str,
    closed_at: datetime | None = None,
) -> list[str]:
    """Close every open shadow thread a pair shares, inside the caller's unit of work.

    The friend graph calls this when shadow consent is withdrawn, a friendship is
    revoked, or an owner blocks the other, so the relationship change and the
    thread close commit together (FEAT-010; C-001). A closed thread is read-only:
    the message path refuses it and a later turn cannot reopen it. The close time
    is written once, on the transition that ended the thread, and never moved
    (C-001 revision 19). Returns the identifiers of the threads it closed.
    """
    moment = closed_at if closed_at is not None else datetime.now(UTC)
    threads = await repository.list_open_threads_for_pair(
        session, first_user_id=first_user_id, second_user_id=second_user_id
    )
    for thread in threads:
        thread.status = ThreadStatus.CLOSED
        if thread.closed_at is None:
            thread.closed_at = moment
    return [thread.id for thread in threads]
