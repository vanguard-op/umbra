"""Approval re-evaluation with the thread's policy scope (FEAT-005; C-001, C-005).

An Action and an Approval carry no policy scope, so a decision resolves the
proposal's friendship and friend groups from the thread again. These tests prove
that a relationship or group rule changed between proposal and decision reaches
the re-evaluation, and that the conversation context is projected into the
resolver's scope without reading another module's tables.
"""

from __future__ import annotations

from types import SimpleNamespace

import httpx
import pytest
from action_helpers import MutableClock, create_thread, create_user, propose, set_rule
from fastapi import FastAPI

from app.actions.router import router as actions_router
from app.actions.schemas import DecideApprovalRequest
from app.actions.scope import ConversationThreadPolicyScope
from app.actions.service import ActionService
from app.conversations.dependencies import get_conversation_service
from app.conversations.problem import ConversationProblem
from app.errors import ProblemException, register_exception_handlers
from app.gateway.dependencies import get_database, get_redis
from app.gateway.idempotency import IdempotencyStore
from app.gateway.principal import SessionStore
from app.persistence.database import Database
from app.persistence.models.enums import (
    ActionCategory,
    ActionClass,
    ActionStatus,
    ApprovalStatus,
    PolicyDecision,
    PolicyScopeType,
    UserRole,
)
from app.policy.resolver import ResolutionScope
from app.settings import Settings


class _StaticScope:
    """A scope reader that answers with the scope the test supplies."""

    def __init__(self, scope: ResolutionScope | None) -> None:
        self._scope = scope
        self.calls: list[tuple[str, str]] = []

    async def resolve(
        self, *, thread_id: str, owner_user_id: str
    ) -> ResolutionScope | None:
        self.calls.append((thread_id, owner_user_id))
        return self._scope


class _ContextReader:
    """The C-005 conversation read, reduced to the fields the scope uses."""

    def __init__(self, friendship_id: str | None, group_ids: list[str]) -> None:
        self.friendship_id = friendship_id
        self.group_ids = group_ids
        self.requests: list[object] = []

    async def fetch_thread_context(self, payload):
        self.requests.append(payload)
        return SimpleNamespace(
            friendshipId=self.friendship_id, groupIds=self.group_ids
        )


async def _decide(service: ActionService, *, owner_id: str, approval_id: str):
    return await service.decide_approval(
        owner_user_id=owner_id,
        approval_id=approval_id,
        payload=DecideApprovalRequest(status="approved"),
    )


async def test_a_relationship_rule_change_withdraws_the_open_approval(
    database: Database, clock: MutableClock
) -> None:
    """FEAT-005 edge case: a rule change during an open approval re-evaluates it."""
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    relationship_id = "friendship-relationship-1"
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.SCHEDULING,
        decision=PolicyDecision.ASK,
        approval_window_minutes=120,
        scope_type=PolicyScopeType.RELATIONSHIP,
        scope_id=relationship_id,
    )
    scope = _StaticScope(ResolutionScope(relationship_id=relationship_id))
    service = ActionService(database=database, clock=clock, thread_scope=scope)
    result = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.SCHEDULING,
        scope=ResolutionScope(relationship_id=relationship_id),
    )
    assert result.approval is not None

    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.SCHEDULING,
        decision=PolicyDecision.BLOCK,
        approval_window_minutes=120,
        scope_type=PolicyScopeType.RELATIONSHIP,
        scope_id=relationship_id,
    )

    with pytest.raises(ProblemException) as raised:
        await _decide(service, owner_id=dana.id, approval_id=result.approval.id)

    assert raised.value.status == 409
    listed = await service.list_approvals(owner_user_id=dana.id)
    assert listed.items[0].approval.status is ApprovalStatus.EXPIRED
    assert listed.items[0].action.status is ActionStatus.DENIED
    assert scope.calls == [(thread.id, dana.id)]


async def test_a_group_rule_change_withdraws_the_open_approval(
    database: Database, clock: MutableClock
) -> None:
    """A group-scoped rule change reaches the decision through the thread scope."""
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    group_id = "group-design-partners"
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.SCHEDULING,
        decision=PolicyDecision.ASK,
        approval_window_minutes=120,
        scope_type=PolicyScopeType.GROUP,
        scope_id=group_id,
    )
    scope = _StaticScope(ResolutionScope(group_ids=frozenset({group_id})))
    service = ActionService(database=database, clock=clock, thread_scope=scope)
    result = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.SCHEDULING,
        scope=ResolutionScope(group_ids=frozenset({group_id})),
    )
    assert result.approval is not None

    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.SCHEDULING,
        decision=PolicyDecision.BLOCK,
        approval_window_minutes=120,
        scope_type=PolicyScopeType.GROUP,
        scope_id=group_id,
    )

    with pytest.raises(ProblemException) as raised:
        await _decide(service, owner_id=dana.id, approval_id=result.approval.id)

    assert raised.value.status == 409
    listed = await service.list_approvals(owner_user_id=dana.id)
    assert listed.items[0].approval.status is ApprovalStatus.EXPIRED
    assert listed.items[0].action.status is ActionStatus.DENIED
    assert scope.calls == [(thread.id, dana.id)]


async def test_an_unrelated_scope_rule_does_not_withdraw_the_approval(
    database: Database, clock: MutableClock
) -> None:
    """Only the proposal's resolved scope participates in the decision."""
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.SCHEDULING,
        decision=PolicyDecision.ASK,
        approval_window_minutes=120,
        scope_type=PolicyScopeType.RELATIONSHIP,
        scope_id="friendship-of-record",
    )
    scope = _StaticScope(ResolutionScope(relationship_id="friendship-of-record"))
    service = ActionService(database=database, clock=clock, thread_scope=scope)
    result = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.SCHEDULING,
        scope=ResolutionScope(relationship_id="friendship-of-record"),
    )
    assert result.approval is not None
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.SCHEDULING,
        decision=PolicyDecision.BLOCK,
        approval_window_minutes=120,
        scope_type=PolicyScopeType.GROUP,
        scope_id="some-other-group",
    )

    decided = await _decide(service, owner_id=dana.id, approval_id=result.approval.id)

    assert decided.approval.status is ApprovalStatus.APPROVED
    assert decided.action.status is ActionStatus.APPROVED


async def test_the_conversation_context_is_projected_into_the_policy_scope() -> None:
    """The thread context's friendship and groups become the resolver's scope."""
    reader = _ContextReader("friendship-1", ["group-a", "group-b"])

    scope = await ConversationThreadPolicyScope(reader).resolve(
        thread_id="thread-1", owner_user_id="owner-1"
    )

    assert scope == ResolutionScope(
        relationship_id="friendship-1",
        group_ids=frozenset({"group-a", "group-b"}),
    )
    assert len(reader.requests) == 1
    assert reader.requests[0].threadId == "thread-1"
    # The decision reads the smallest message page the context contract allows.
    assert reader.requests[0].messageLimit == 1


async def test_a_thread_without_a_relationship_or_groups_has_no_scope() -> None:
    """An owner-only thread resolves unscoped, exactly as it was proposed."""
    reader = _ContextReader(None, [])

    scope = await ConversationThreadPolicyScope(reader).resolve(
        thread_id="thread-owner-only", owner_user_id="owner-1"
    )

    assert scope is None


async def test_a_thread_context_failure_is_a_typed_problem() -> None:
    """A decision is refused rather than run with a scope it could not read."""

    class FailingReader:
        async def fetch_thread_context(self, payload):
            raise ConversationProblem.dependency_unavailable()

    with pytest.raises(ProblemException) as raised:
        await ConversationThreadPolicyScope(FailingReader()).resolve(
            thread_id="thread-1", owner_user_id="owner-1"
        )

    assert raised.value.status == 503


async def test_the_decision_route_resolves_the_thread_scope(
    database: Database,
    fake_redis,
    settings: Settings,
    clock: MutableClock,
) -> None:
    """The real route wiring re-evaluates with the scope the context returns."""
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    relationship_id = "friendship-route"
    # The route builds its service with the process clock, so the window must
    # outlast the wall clock the suite runs under (a year of minutes does).
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.SCHEDULING,
        decision=PolicyDecision.ASK,
        approval_window_minutes=525600,
        scope_type=PolicyScopeType.RELATIONSHIP,
        scope_id=relationship_id,
    )
    result = await propose(
        ActionService(database=database, clock=clock),
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.SCHEDULING,
        scope=ResolutionScope(relationship_id=relationship_id),
    )
    assert result.approval is not None
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.SCHEDULING,
        decision=PolicyDecision.BLOCK,
        approval_window_minutes=525600,
        scope_type=PolicyScopeType.RELATIONSHIP,
        scope_id=relationship_id,
    )

    application = FastAPI()
    register_exception_handlers(application)
    application.include_router(actions_router, prefix="/v1")
    application.state.database = database
    application.state.redis = fake_redis
    application.state.settings = settings
    application.state.sessions = SessionStore(
        fake_redis, settings.access_token_ttl_seconds
    )
    application.state.idempotency = IdempotencyStore(
        fake_redis, settings.idempotency_ttl_seconds
    )
    application.dependency_overrides[get_database] = lambda: database
    application.dependency_overrides[get_redis] = lambda: fake_redis
    application.dependency_overrides[get_conversation_service] = lambda: _ContextReader(
        relationship_id, []
    )
    token, _ = await application.state.sessions.create(
        user_id=dana.id, role=UserRole.USER
    )

    transport = httpx.ASGITransport(app=application)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            f"/v1/approvals/{result.approval.id}/decision",
            json={"status": "approved"},
            headers={
                "Authorization": f"Bearer {token}",
                "Idempotency-Key": "route-thread-scope",
            },
        )

    assert response.status_code == 409
    listed = await ActionService(database=database).list_approvals(
        owner_user_id=dana.id
    )
    assert listed.items[0].approval.status is ApprovalStatus.EXPIRED
    assert listed.items[0].action.status is ActionStatus.DENIED
