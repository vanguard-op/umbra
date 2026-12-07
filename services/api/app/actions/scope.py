"""The policy scope an approval is re-evaluated with (FEAT-005; C-001, C-005).

An Action and an Approval carry no policy scope, so a decision cannot read the
proposal's friendship or friend groups from the row it is deciding. The decision
path resolves them from the thread again, through the conversation service and
the friend-graph reads that service makes, and hands the result to the pure
resolver. A relationship or group rule changed between proposal and decision
therefore re-evaluates the open approval exactly as FEAT-005 requires.

This module never reads the conversation or friend-graph tables. It projects the
C-005 thread context, the boundary that already carries the scope, into the
resolver's shape.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol

from app.conversations.problem import ConversationProblem
from app.conversations.schemas import ThreadContextRequest
from app.errors import ProblemException
from app.persistence.models.enums import ShadowConsent, ThreadKind
from app.policy.resolver import ResolutionScope

if TYPE_CHECKING:
    from app.conversations.schemas import ThreadContextResponse

# The thread context's message page is not part of the policy scope. Ask for the
# smallest page C-005 allows, so a decision reads no history it does not use.
_SCOPE_MESSAGE_LIMIT = 1


@dataclass(frozen=True)
class ThreadExecutionContext:
    """The thread facts an execution re-checks before any external call.

    ``scope`` feeds the policy re-evaluation, ``shadow_consent`` is the
    recipient's standing consent, and ``shadow_thread`` says whether a
    counterparty exists at all. An owner-to-own-shadow thread has no recipient
    consent to withdraw (FEAT-006, FEAT-010).
    """

    scope: ResolutionScope | None
    shadow_consent: ShadowConsent | None
    shadow_thread: bool


class ThreadPolicyScope(Protocol):
    """The friendship and group scope a thread's action is evaluated within."""

    async def resolve(
        self, *, thread_id: str, owner_user_id: str
    ) -> ResolutionScope | None:
        """Return the owner's current scope for the thread, or ``None`` unscoped."""
        ...


class ThreadExecutionScope(Protocol):
    """The scope and consent an execution re-checks through the thread."""

    async def execution_context(
        self, *, thread_id: str, owner_user_id: str
    ) -> ThreadExecutionContext:
        """Return the thread's current policy scope and recipient consent."""
        ...


class NoThreadPolicyScope:
    """An unscoped reader for a service built without the conversation port."""

    async def resolve(
        self, *, thread_id: str, owner_user_id: str
    ) -> ResolutionScope | None:
        return None

    async def execution_context(
        self, *, thread_id: str, owner_user_id: str
    ) -> ThreadExecutionContext:
        return ThreadExecutionContext(
            scope=None, shadow_consent=None, shadow_thread=False
        )


class ThreadContextReader(Protocol):
    """The conversation service read the scope comes from (C-005)."""

    async def fetch_thread_context(
        self, payload: ThreadContextRequest
    ) -> ThreadContextResponse: ...


class ConversationThreadPolicyScope:
    """Project the thread's C-005 context into a resolver scope.

    The conversation service resolves the friendship and the owner groups that
    contain the other participant from the friend graph, so the actions module
    receives the same scope the runtime passed when the proposal was made without
    querying either module's tables.
    """

    def __init__(self, conversations: ThreadContextReader) -> None:
        self._conversations = conversations

    async def resolve(
        self, *, thread_id: str, owner_user_id: str
    ) -> ResolutionScope | None:
        return _scope_of(await self._context(thread_id=thread_id))

    async def execution_context(
        self, *, thread_id: str, owner_user_id: str
    ) -> ThreadExecutionContext:
        context = await self._context(thread_id=thread_id)
        return ThreadExecutionContext(
            scope=_scope_of(context),
            shadow_consent=context.shadowConsent,
            shadow_thread=context.thread.kind is ThreadKind.SHADOW_SHADOW,
        )

    async def _context(self, *, thread_id: str) -> ThreadContextResponse:
        try:
            return await self._conversations.fetch_thread_context(
                ThreadContextRequest(
                    threadId=thread_id, messageLimit=_SCOPE_MESSAGE_LIMIT
                )
            )
        except ConversationProblem as exc:
            # A decision or execution must not proceed with a scope it could not
            # read: doing so would let a relationship or group rule silently stop
            # applying, or let a withdrawn consent pass unnoticed.
            raise ProblemException(status=exc.status, detail=exc.detail) from exc


def _scope_of(context: ThreadContextResponse) -> ResolutionScope | None:
    if context.friendshipId is None and not context.groupIds:
        return None
    return ResolutionScope(
        relationship_id=context.friendshipId,
        group_ids=frozenset(context.groupIds),
    )


__all__ = [
    "ConversationThreadPolicyScope",
    "NoThreadPolicyScope",
    "ThreadContextReader",
    "ThreadExecutionContext",
    "ThreadExecutionScope",
    "ThreadPolicyScope",
]
