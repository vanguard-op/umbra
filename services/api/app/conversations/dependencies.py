"""Composition for the conversation routes.

The public router depends on the service; the service owns the transaction. The
Shadow Runtime turn client and the approvals port are read from the application
state so a test or a later module can replace them without touching the module.

The projections a thread view needs come from the modules that own them: the
identity service for accounts, the shadows service for the running shadow, and the
friend graph for the friendship, group, and block facts that gate contact. The
conversation service receives those reads as ports, so it never queries another
module's tables (C-001, C-005; services/api/AGENTS.md).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Request
from redis.asyncio import Redis

from app.actions.service import (
    ActionProposalRecorder,
    ActionService,
)
from app.conversations.approvals import ActionPendingDecisions, PendingApprovalReader
from app.conversations.contact_policy import ContactPolicy, DatabaseContactPolicy
from app.conversations.directories import (
    IdentityCounterparts,
    ServiceFriends,
    ServiceShadows,
)
from app.conversations.memories import MemoryProposalWriter
from app.conversations.proposals import ActionProposalWriter
from app.conversations.runtime_client import (
    HttpTurnClient,
    RuntimeConnection,
    TurnClient,
)
from app.conversations.safety_jobs import RedisSafetyJobQueue, SafetyJobQueue
from app.conversations.service import ConversationService
from app.friends.router import get_friend_graph_service
from app.friends.service import FriendGraphService
from app.gateway.dependencies import get_database, get_redis
from app.identity.dependencies import IdentityServiceDep
from app.memory.dependencies import SessionMemoryCandidateRecorder
from app.notifications.action_notices import QueuedActionNotifier
from app.notifications.dependencies import NotificationJobQueueDep
from app.persistence.database import Database
from app.shadows.dependencies import ShadowServiceDep


def get_turn_client(request: Request) -> TurnClient:
    """Return the injected turn client or the one the C-003 boundary needs."""
    injected = getattr(request.app.state, "turn_client", None)
    if injected is not None:
        return injected
    return HttpTurnClient(RuntimeConnection.from_environment())


def get_pending_approvals(
    request: Request, database: Annotated[Database, Depends(get_database)]
) -> PendingApprovalReader:
    """Return the injected reader or the actions service's pending projection."""
    injected = getattr(request.app.state, "pending_approval_reader", None)
    if injected is not None:
        return injected
    return ActionPendingDecisions(ActionService(database=database))


def get_action_proposal_writer(
    request: Request,
    database: Annotated[Database, Depends(get_database)],
    jobs: NotificationJobQueueDep,
) -> ActionProposalWriter:
    """Return the injected writer or the actions module's proposal recorder.

    A shadow-turn proposal can create an Approval, so the recorder is built with
    the owner-notice adapter: FEAT-007 and NFR-004 require the prompt to be
    queued when that approval is created.
    """
    injected = getattr(request.app.state, "action_proposal_writer", None)
    if injected is not None:
        return injected
    return ActionProposalRecorder(
        ActionService(database=database, notifier=QueuedActionNotifier(jobs))
    )


def get_memory_proposal_writer(
    request: Request,
    database: Annotated[Database, Depends(get_database)],
    shadows: ShadowServiceDep,
) -> MemoryProposalWriter:
    """Return the injected memory writer or bind the Memory Service to the turn.

    A reply records its extracted candidates in the same unit of work as the
    message, so the writer takes the conversation session rather than opening a
    second transaction (C-003 revision 5, FEAT-002).
    """
    injected = getattr(request.app.state, "memory_proposal_writer", None)
    if injected is not None:
        return injected
    return SessionMemoryCandidateRecorder(
        request=request,
        database=database,
        shadows=shadows,
    )


def get_contact_policy(
    request: Request, database: Annotated[Database, Depends(get_database)]
) -> ContactPolicy:
    """Return the injected policy port or bind the policy module's evaluated rule."""
    injected = getattr(request.app.state, "contact_policy", None)
    if injected is not None:
        return injected
    return DatabaseContactPolicy(database)


def get_safety_jobs(
    request: Request, redis: Annotated[Redis, Depends(get_redis)]
) -> SafetyJobQueue:
    """Return the injected safety queue or publish on the process Redis."""
    injected = getattr(request.app.state, "safety_jobs", None)
    if injected is not None:
        return injected
    return RedisSafetyJobQueue(redis)


def get_conversation_service(
    database: Annotated[Database, Depends(get_database)],
    turns: Annotated[TurnClient, Depends(get_turn_client)],
    approvals: Annotated[PendingApprovalReader, Depends(get_pending_approvals)],
    proposals: Annotated[ActionProposalWriter, Depends(get_action_proposal_writer)],
    memories: Annotated[MemoryProposalWriter, Depends(get_memory_proposal_writer)],
    contact_policy: Annotated[ContactPolicy, Depends(get_contact_policy)],
    safety: Annotated[SafetyJobQueue, Depends(get_safety_jobs)],
    identity: IdentityServiceDep,
    shadows: ShadowServiceDep,
    friends: Annotated[FriendGraphService, Depends(get_friend_graph_service)],
) -> ConversationService:
    """Build the module service around the process database and its read ports."""
    return ConversationService(
        database=database,
        turns=turns,
        approvals=approvals,
        proposals=proposals,
        memories=memories,
        contact_policy=contact_policy,
        safety=safety,
        counterparts=IdentityCounterparts(identity),
        shadows=ServiceShadows(shadows),
        friends=ServiceFriends(friends),
    )


ConversationServiceDep = Annotated[ConversationService, Depends(get_conversation_service)]
