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

from typing import TYPE_CHECKING, Protocol

from app.conversations.problem import ConversationProblem
from app.conversations.schemas import ThreadContextRequest
from app.errors import ProblemException
from app.policy.resolver import ResolutionScope

if TYPE_CHECKING:
    from app.conversations.schemas import ThreadContextResponse

# The thread context's message page is not part of the policy scope. Ask for the
# smallest page C-005 allows, so a decision reads no history it does not use.
_SCOPE_MESSAGE_LIMIT = 1


class ThreadPolicyScope(Protocol):
    """The friendship and group scope a thread's action is evaluated within."""

    async def resolve(
        self, *, thread_id: str, owner_user_id: str
    ) -> ResolutionScope | None:
        """Return the owner's current scope for the thread, or ``None`` unscoped."""
        ...


class NoThreadPolicyScope:
    """An unscoped reader for a service built without the conversation port."""

    async def resolve(
        self, *, thread_id: str, owner_user_id: str
    ) -> ResolutionScope | None:
        return None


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
        try:
            context = await self._conversations.fetch_thread_context(
                ThreadContextRequest(
                    threadId=thread_id, messageLimit=_SCOPE_MESSAGE_LIMIT
                )
            )
        except ConversationProblem as exc:
            # A decision must not proceed with a scope it could not read: doing
            # so would let a relationship or group rule silently stop applying.
            raise ProblemException(status=exc.status, detail=exc.detail) from exc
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
    "ThreadPolicyScope",
]
