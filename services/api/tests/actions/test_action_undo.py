"""Undo of an executed action (FEAT-006, FEAT-008; C-001; Screen 16).

Undo reverses the external change through the connector service and reports
undone only after the provider confirms it. A rejected refund leaves the action
executed, a payment the provider will not refund is marked not reversible, and a
retry never refunds twice.
"""

from __future__ import annotations

import httpx
import pytest
from action_helpers import create_thread, create_user, propose, set_rule
from execution_helpers import FakeConnector, FakeGrants, executed, unavailable
from sqlalchemy import select

from app.actions.execution import ActionExecutionService, undo_idempotency_key
from app.actions.models import Action
from app.actions.schemas import DecideApprovalRequest
from app.actions.service import ActionService
from app.audit.models import AuditEvent
from app.errors import ProblemException
from app.gateway.connector_contract import UndoResultModel
from app.persistence.database import Database
from app.persistence.models.enums import (
    ActionCategory,
    ActionClass,
    ActionStatus,
    ConnectionStatus,
    PolicyDecision,
    TargetService,
)


async def _action(database: Database, action_id: str) -> Action:
    async with database.session() as session:
        row = await session.scalar(select(Action).where(Action.id == action_id))
    assert row is not None
    return row


async def _audit(database: Database) -> list[AuditEvent]:
    async with database.session() as session:
        return list(
            (
                await session.scalars(select(AuditEvent).order_by(AuditEvent.created_at))
            ).all()
        )


async def _executed_purchase(
    database: Database,
    service: ActionService,
    execution: ActionExecutionService,
    connector: FakeConnector,
):
    connector.execution_result = executed(reference="pi_123", reversible=True)
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.PURCHASES,
        decision=PolicyDecision.ASK,
        approval_window_minutes=1440,
    )
    proposed = await propose(
        service, database, owner=dana, thread=thread, category=ActionClass.PURCHASE,
        cost_cents=2500,
    )
    assert proposed.approval is not None
    await service.decide_approval(
        owner_user_id=dana.id,
        approval_id=proposed.approval.id,
        payload=DecideApprovalRequest(status="approved"),
    )
    await execution.execute(owner_user_id=dana.id, action_id=proposed.action.id)
    return dana, proposed.action.id


async def test_undo_refunds_the_payment_and_marks_it_undone(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """A confirmed refund marks the action undone and keeps the payment reference."""
    dana, action_id = await _executed_purchase(database, service, execution, connector)

    result = await execution.undo(owner_user_id=dana.id, action_id=action_id)

    assert result.status is ActionStatus.UNDONE
    assert result.externalReference == "pi_123"
    assert len(connector.undos) == 1
    called_action_id, request = connector.undos[0]
    assert called_action_id == action_id
    assert request.connection_id == "connection-stripe"
    assert request.external_reference == "pi_123"
    assert request.target_service is TargetService.STRIPE
    assert request.idempotency_key == undo_idempotency_key(
        await _action(database, action_id)
    )
    assert [event.action for event in await _audit(database)] == [
        "approve_action",
        "execute_action",
        "undo_action",
    ]


async def test_a_rejected_refund_leaves_the_action_executed(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """FEAT-006: a refund the provider rejects leaves the charge in place."""
    dana, action_id = await _executed_purchase(database, service, execution, connector)
    connector.undo_result = UndoResultModel(
        status="failed",
        failure_code="refund_rejected",
        failure_reason="Stripe did not complete the refund.",
    )

    with pytest.raises(ProblemException) as raised:
        await execution.undo(owner_user_id=dana.id, action_id=action_id)

    assert raised.value.status == 409
    stored = await _action(database, action_id)
    assert stored.status is ActionStatus.EXECUTED
    assert stored.reversible is True
    assert [event.action for event in await _audit(database)][-1] == "undo_action"


async def test_a_payment_stripe_will_not_refund_is_marked_not_reversible(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """C-001: the action stays executed and loses its undo control."""
    dana, action_id = await _executed_purchase(database, service, execution, connector)
    connector.undo_result = UndoResultModel(
        status="failed",
        failure_code="not_refundable",
        failure_reason="Stripe will not refund this payment.",
    )

    with pytest.raises(ProblemException) as raised:
        await execution.undo(owner_user_id=dana.id, action_id=action_id)

    assert raised.value.status == 409
    stored = await _action(database, action_id)
    assert stored.status is ActionStatus.EXECUTED
    assert stored.reversible is False


async def test_a_non_reversible_action_is_refused(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """An action whose provider allows no reversal never reaches the connector."""
    connector.execution_result = executed(reference="cal-event-1", reversible=False)
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    proposed = await propose(service, database, owner=dana, thread=thread)
    await execution.execute(owner_user_id=dana.id, action_id=proposed.action.id)

    with pytest.raises(ProblemException) as raised:
        await execution.undo(owner_user_id=dana.id, action_id=proposed.action.id)

    assert raised.value.status == 409
    assert connector.undos == []


async def test_an_action_that_never_executed_cannot_be_undone(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """Only an executed action has an external change to reverse."""
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    proposed = await propose(service, database, owner=dana, thread=thread)

    with pytest.raises(ProblemException) as raised:
        await execution.undo(owner_user_id=dana.id, action_id=proposed.action.id)

    assert raised.value.status == 409
    assert connector.undos == []


async def test_a_replayed_undo_refunds_once(
    database: Database, client: httpx.AsyncClient, auth, execution: ActionExecutionService,
    service: ActionService, connector: FakeConnector,
) -> None:
    """The contract's key makes a retry safe and never refunds twice."""
    dana, action_id = await _executed_purchase(database, service, execution, connector)
    headers = {**await auth(dana.id), "Idempotency-Key": "undo-once"}

    first = await client.post(f"/v1/actions/{action_id}/undo", headers=headers)
    second = await client.post(f"/v1/actions/{action_id}/undo", headers=headers)

    assert first.status_code == 200, first.text
    assert second.status_code == 200
    assert second.json() == first.json()
    assert len(connector.undos) == 1


async def test_a_revoked_connection_defers_the_refund(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector, grants: FakeGrants,
) -> None:
    """FEAT-006: a refund waits for Stripe to be reconnected."""
    dana, action_id = await _executed_purchase(database, service, execution, connector)
    grants.set_status(TargetService.STRIPE, ConnectionStatus.REVOKED)

    with pytest.raises(ProblemException) as raised:
        await execution.undo(owner_user_id=dana.id, action_id=action_id)

    assert raised.value.status == 409
    assert connector.undos == []
    assert (await _action(database, action_id)).status is ActionStatus.EXECUTED


async def test_an_unreachable_provider_leaves_the_action_executed(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """An outage is reported as unavailable and the charge stays recorded."""
    dana, action_id = await _executed_purchase(database, service, execution, connector)
    connector.undo_failures = [unavailable(), unavailable(), unavailable()]

    with pytest.raises(ProblemException) as raised:
        await execution.undo(owner_user_id=dana.id, action_id=action_id)

    assert raised.value.status == 503
    assert len(connector.undos) == 3
    assert (await _action(database, action_id)).status is ActionStatus.EXECUTED