"""Execution through the connector service (FEAT-006; C-001, C-006; Flow 3).

Execution is the only path from an allowed or approved action to an external
change. These tests prove the four re-checks that precede the call, the single
derived idempotency key, the typed outcomes the Action records, the retry bound,
and the audit entry each attempt appends.
"""

from __future__ import annotations

import asyncio

import httpx
import pytest
from action_helpers import MutableClock, create_thread, create_user, propose, set_rule
from execution_helpers import (
    FakeConnector,
    FakeGrants,
    FakeThreadScope,
    failed,
    gone,
    unavailable,
)
from sqlalchemy import select, update

from app.actions.execution import ActionExecutionService, execution_idempotency_key
from app.actions.models import Action
from app.actions.schemas import DecideApprovalRequest
from app.actions.service import ActionService
from app.audit.models import AuditEvent
from app.errors import ProblemException
from app.persistence.database import Database
from app.persistence.models.enums import (
    ActionCategory,
    ActionClass,
    ActionStatus,
    ConnectionStatus,
    PolicyDecision,
    ShadowConsent,
    TargetService,
)


async def _audit(database: Database) -> list[AuditEvent]:
    async with database.session() as session:
        return list(
            (
                await session.scalars(select(AuditEvent).order_by(AuditEvent.created_at))
            ).all()
        )


async def _action(database: Database, action_id: str) -> Action:
    async with database.session() as session:
        row = await session.scalar(select(Action).where(Action.id == action_id))
    assert row is not None
    return row


async def _approved_purchase(
    database: Database, service: ActionService, *, cost_cents: int = 2500, window_minutes: int = 120
):
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.PURCHASES,
        decision=PolicyDecision.ASK,
        approval_window_minutes=window_minutes,
    )
    result = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.PURCHASE,
        cost_cents=cost_cents,
    )
    assert result.approval is not None
    await service.decide_approval(
        owner_user_id=dana.id,
        approval_id=result.approval.id,
        payload=DecideApprovalRequest(status="approved"),
    )
    return dana, thread, result.action.id


async def test_an_allowed_scheduling_action_executes_once(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector, clock: MutableClock,
) -> None:
    """A policy-allowed action runs through the grant and records its reference."""
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    proposed = await propose(service, database, owner=dana, thread=thread)

    result = await execution.execute(owner_user_id=dana.id, action_id=proposed.action.id)

    assert result.status is ActionStatus.EXECUTED
    assert result.externalReference == "cal-event-1"
    assert result.reversible is True
    assert result.executedAt is not None
    assert len(connector.executions) == 1
    request = connector.executions[0]
    assert request.connection_id == "connection-calendar"
    assert request.category is ActionClass.SCHEDULING
    assert request.target_service is TargetService.CALENDAR
    assert request.idempotency_key == execution_idempotency_key(
        await _action(database, proposed.action.id)
    )
    stored = await _action(database, proposed.action.id)
    assert stored.status is ActionStatus.EXECUTED
    assert stored.external_reference == "cal-event-1"
    assert stored.executed_at is not None
    events = await _audit(database)
    assert [event.action for event in events] == ["execute_action"]
    assert events[0].actor_id == dana.id
    assert events[0].target_id == proposed.action.id


async def test_the_execution_key_is_derived_from_the_thread_owner_and_plan(
    database: Database, execution: ActionExecutionService, service: ActionService,
) -> None:
    """A retry reaches the connector under the same derived key."""
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    proposed = await propose(service, database, owner=dana, thread=thread, description="Book one.")
    other = await propose(
        service, database, owner=dana, thread=thread, description="Book another."
    )

    first = execution_idempotency_key(await _action(database, proposed.action.id))
    again = execution_idempotency_key(await _action(database, proposed.action.id))
    second = execution_idempotency_key(await _action(database, other.action.id))

    assert first == again
    assert first != second
    assert thread.id in first and dana.id in first
    assert len(first) <= 255


async def test_a_replayed_execution_request_returns_the_first_response(
    database: Database, client: httpx.AsyncClient, auth, connector: FakeConnector,
    service: ActionService,
) -> None:
    """The contract's Idempotency-Key replays the first result and calls once."""
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    proposed = await propose(service, database, owner=dana, thread=thread)
    headers = {**await auth(dana.id), "Idempotency-Key": "execute-once"}

    first = await client.post(f"/v1/actions/{proposed.action.id}/execution", headers=headers)
    second = await client.post(f"/v1/actions/{proposed.action.id}/execution", headers=headers)

    assert first.status_code == 200, first.text
    assert second.status_code == 200
    assert second.json() == first.json()
    assert len(connector.executions) == 1


async def test_a_second_execution_of_a_finished_action_does_not_charge_again(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """Neither a new client key nor a retry can execute an executed action twice."""
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    proposed = await propose(service, database, owner=dana, thread=thread)
    await execution.execute(owner_user_id=dana.id, action_id=proposed.action.id)

    with pytest.raises(ProblemException) as raised:
        await execution.execute(owner_user_id=dana.id, action_id=proposed.action.id)

    assert raised.value.status == 409
    assert len(connector.executions) == 1


async def test_concurrent_attempts_share_one_connector_key(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """Two racing attempts derive one key, so the connector records one call."""
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    proposed = await propose(service, database, owner=dana, thread=thread)

    first, second = await asyncio.gather(
        execution.execute(owner_user_id=dana.id, action_id=proposed.action.id),
        execution.execute(owner_user_id=dana.id, action_id=proposed.action.id),
        return_exceptions=True,
    )

    successes = [item for item in (first, second) if not isinstance(item, Exception)]
    assert len(successes) == 2, (first, second)
    assert len(connector.unique_execution_keys) == 1
    stored = await _action(database, proposed.action.id)
    assert stored.status is ActionStatus.EXECUTED


async def test_a_policy_block_at_execution_cancels_before_the_call(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """FEAT-006: a block stops the action before any provider call."""
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    proposed = await propose(service, database, owner=dana, thread=thread)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.SCHEDULING,
        decision=PolicyDecision.BLOCK,
    )

    with pytest.raises(ProblemException) as raised:
        await execution.execute(owner_user_id=dana.id, action_id=proposed.action.id)

    assert raised.value.status == 403
    assert connector.executions == []
    stored = await _action(database, proposed.action.id)
    assert stored.status is ActionStatus.CANCELLED
    assert [event.action for event in await _audit(database)] == ["cancel_action"]


async def test_withdrawn_consent_cancels_before_the_call(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector, thread_scope: FakeThreadScope,
) -> None:
    """FEAT-010: a recipient's withdrawal cancels the action before it runs."""
    thread_scope.shadow_thread = True
    thread_scope.consent = ShadowConsent.NONE
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    proposed = await propose(service, database, owner=dana, thread=thread)

    with pytest.raises(ProblemException) as raised:
        await execution.execute(owner_user_id=dana.id, action_id=proposed.action.id)

    assert raised.value.status == 403
    assert connector.executions == []
    assert (await _action(database, proposed.action.id)).status is ActionStatus.CANCELLED


async def test_standing_consent_lets_a_shadow_thread_action_run(
    database: Database, execution: ActionExecutionService, service: ActionService,
    thread_scope: FakeThreadScope,
) -> None:
    """One-time and persistent consent both allow the action to run."""
    thread_scope.shadow_thread = True
    thread_scope.consent = ShadowConsent.ONE_TIME
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    proposed = await propose(service, database, owner=dana, thread=thread)

    result = await execution.execute(owner_user_id=dana.id, action_id=proposed.action.id)

    assert result.status is ActionStatus.EXECUTED


async def test_a_revoked_connection_cancels_and_an_invalidated_one_pauses(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector, grants: FakeGrants,
) -> None:
    """A revoked grant cancels; an invalidated grant pauses for a reconnect."""
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    revoked = await propose(service, database, owner=dana, thread=thread, description="First.")
    paused = await propose(service, database, owner=dana, thread=thread, description="Second.")

    grants.set_status(TargetService.CALENDAR, ConnectionStatus.REVOKED)
    with pytest.raises(ProblemException) as raised:
        await execution.execute(owner_user_id=dana.id, action_id=revoked.action.id)
    assert raised.value.status == 403
    assert (await _action(database, revoked.action.id)).status is ActionStatus.CANCELLED

    grants.set_status(TargetService.CALENDAR, ConnectionStatus.ERROR)
    with pytest.raises(ProblemException) as paused_refusal:
        await execution.execute(owner_user_id=dana.id, action_id=paused.action.id)
    assert paused_refusal.value.status == 403
    assert (await _action(database, paused.action.id)).status is ActionStatus.PROPOSED
    assert connector.executions == []


async def test_a_missing_grant_pauses_the_action(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector, grants: FakeGrants,
) -> None:
    """No connected account pauses the action and points at Connections."""
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    proposed = await propose(service, database, owner=dana, thread=thread)
    grants.by_target[TargetService.CALENDAR] = None

    with pytest.raises(ProblemException) as raised:
        await execution.execute(owner_user_id=dana.id, action_id=proposed.action.id)

    assert raised.value.status == 403
    assert "Connections" in raised.value.detail
    assert connector.executions == []


async def test_a_changed_amount_is_refused_before_the_call(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """FEAT-006: a total that differs from the approved amount charges nothing."""
    dana, _thread, action_id = await _approved_purchase(database, service)
    async with database.session() as session:
        await session.execute(
            update(Action).where(Action.id == action_id).values(cost_cents=2600)
        )
        await session.commit()

    with pytest.raises(ProblemException) as raised:
        await execution.execute(owner_user_id=dana.id, action_id=action_id)

    assert raised.value.status == 409
    assert connector.executions == []
    assert (await _action(database, action_id)).status is ActionStatus.APPROVED


async def test_an_unapproved_action_that_policy_now_questions_is_refused(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """A policy change from allow to ask stops the run until an approval exists."""
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    proposed = await propose(service, database, owner=dana, thread=thread)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.SCHEDULING,
        decision=PolicyDecision.ASK,
        approval_window_minutes=120,
    )

    with pytest.raises(ProblemException) as raised:
        await execution.execute(owner_user_id=dana.id, action_id=proposed.action.id)

    assert raised.value.status == 409
    assert connector.executions == []
    assert (await _action(database, proposed.action.id)).status is ActionStatus.PROPOSED


async def test_an_approved_purchase_charges_the_bound_amount_once(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """The approved purchase reaches Stripe with the bound amount and reference."""
    dana, _thread, action_id = await _approved_purchase(database, service, cost_cents=2500)

    result = await execution.execute(owner_user_id=dana.id, action_id=action_id)

    assert result.status is ActionStatus.EXECUTED
    assert result.costCents == 2500
    assert result.externalReference == "cal-event-1"
    request = connector.executions[0]
    assert request.category is ActionClass.PURCHASE
    assert request.target_service is TargetService.STRIPE
    assert request.parameters["amountCents"] == 2500
    assert request.parameters["merchant"] == "The Ivy"


async def test_a_decline_is_recorded_as_failed_without_a_retry(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """FEAT-006: a declined card fails the action once and is never retried."""
    dana, _thread, action_id = await _approved_purchase(database, service)
    connector.execution_result = failed("declined", "The card issuer declined the payment.")

    result = await execution.execute(owner_user_id=dana.id, action_id=action_id)

    assert result.status is ActionStatus.FAILED
    assert result.reversible is False
    assert result.executedAt is None
    assert len(connector.executions) == 1
    events = await _audit(database)
    assert [event.action for event in events] == ["approve_action", "execute_action"]
    assert "declined" in events[-1].reason


async def test_a_provider_server_error_is_recorded_as_failed(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """An exhausted provider 5xx arrives as a typed failure, not an exception."""
    dana, _thread, action_id = await _approved_purchase(database, service)
    connector.execution_result = failed(
        "provider_unavailable", "Stripe could not complete the payment."
    )

    result = await execution.execute(owner_user_id=dana.id, action_id=action_id)

    assert result.status is ActionStatus.FAILED
    assert (await _action(database, action_id)).status is ActionStatus.FAILED


async def test_a_connector_outage_retries_twice_then_fails(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector, clock: MutableClock,
) -> None:
    """FEAT-006: the call is retried at most twice and then recorded failed."""
    sleeps: list[float] = []

    async def record_sleep(seconds: float) -> None:
        sleeps.append(seconds)

    executor = ActionExecutionService(
        database=database,
        connector=connector,
        connections=FakeGrants(),
        thread_scope=FakeThreadScope(),
        clock=clock,
        sleep=record_sleep,
    )
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    proposed = await propose(service, database, owner=dana, thread=thread)
    connector.failures = [unavailable(), unavailable(), unavailable()]

    result = await executor.execute(owner_user_id=dana.id, action_id=proposed.action.id)

    assert result.status is ActionStatus.FAILED
    assert len(connector.executions) == 3
    assert len(connector.unique_execution_keys) == 1
    assert sleeps == [0.25, 0.5]


async def test_a_connector_grant_revocation_cancels_the_action(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """A refusal that proves the grant is gone cancels and records cancel_action."""
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    proposed = await propose(service, database, owner=dana, thread=thread)
    connector.failures = [gone()]

    with pytest.raises(ProblemException) as raised:
        await execution.execute(owner_user_id=dana.id, action_id=proposed.action.id)

    assert raised.value.status == 403
    stored = await _action(database, proposed.action.id)
    assert stored.status is ActionStatus.CANCELLED
    assert [event.action for event in await _audit(database)] == ["cancel_action"]


async def test_a_grant_that_needs_reconnecting_pauses_the_action(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """C-006 connection_inactive asks for a reconnect instead of failing."""
    from app.gateway.connector_client import ConnectorProblem

    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    proposed = await propose(service, database, owner=dana, thread=thread)
    connector.failures = [
        ConnectorProblem(
            status=409,
            code="connection_inactive",
            detail="The connection needs to be reconnected.",
        )
    ]

    with pytest.raises(ProblemException) as raised:
        await execution.execute(owner_user_id=dana.id, action_id=proposed.action.id)

    assert raised.value.status == 403
    stored = await _action(database, proposed.action.id)
    assert stored.status is ActionStatus.PROPOSED


async def test_a_concurrent_attempt_in_progress_asks_the_client_to_retry(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """C-006 reports a held key as rate_limited; nothing local is recorded."""
    from app.gateway.connector_client import ConnectorProblem

    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    proposed = await propose(service, database, owner=dana, thread=thread)
    in_progress = ConnectorProblem(
        status=429, code="rate_limited", detail="Still in progress.", retry_after=1
    )
    connector.failures = [in_progress, in_progress, in_progress]

    with pytest.raises(ProblemException) as raised:
        await execution.execute(owner_user_id=dana.id, action_id=proposed.action.id)

    assert raised.value.status == 503
    assert (await _action(database, proposed.action.id)).status is ActionStatus.PROPOSED
    assert await _audit(database) == []


async def test_a_target_none_action_executes_without_a_provider_call(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """An in-product data share is recorded executed with nothing to undo."""
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.DATA_SHARING,
        decision=PolicyDecision.ALLOW,
    )
    proposed = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.DATA_SHARE,
        target_service=TargetService.NONE,
        reversible=False,
    )

    result = await execution.execute(owner_user_id=dana.id, action_id=proposed.action.id)

    assert result.status is ActionStatus.EXECUTED
    assert result.externalReference is None
    assert result.reversible is False
    assert connector.executions == []


async def test_the_execution_route_requires_an_idempotency_key(
    database: Database, client: httpx.AsyncClient, auth, service: ActionService,
) -> None:
    """C-001 lists the execution among the retryable writes that require a key."""
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    proposed = await propose(service, database, owner=dana, thread=thread)

    response = await client.post(
        f"/v1/actions/{proposed.action.id}/execution", headers=await auth(dana.id)
    )

    assert response.status_code == 422


async def test_an_owner_cannot_execute_another_owners_action(
    database: Database, client: httpx.AsyncClient, auth, service: ActionService,
    connector: FakeConnector,
) -> None:
    """The owner-scoped read answers 404 rather than revealing the action."""
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    proposed = await propose(service, database, owner=dana, thread=thread)
    intruder = await create_user(database, display_name="Jonas Weber")

    response = await client.post(
        f"/v1/actions/{proposed.action.id}/execution",
        headers={**await auth(intruder.id), "Idempotency-Key": "intruder"},
    )

    assert response.status_code == 404
    assert connector.executions == []