"""Strong customer authentication for a challenged purchase (FEAT-006, NFR-040).

A challenged payment holds the action in authenticating with no confirmed charge.
The Stripe-hosted step is returned as a capability secret and stored nowhere; the
provider's own lifecycle event settles the action afterwards, so an abandoned or
expired step charges nothing and a confirmed payment is the only path to executed.
"""

from __future__ import annotations

import httpx
import pytest
from action_helpers import NOW, create_thread, create_user, propose, set_rule
from execution_helpers import FakeConnector, authenticating
from sqlalchemy import select

from app.actions.execution import ActionExecutionService
from app.actions.models import Action
from app.actions.schemas import DecideApprovalRequest
from app.actions.service import ActionService
from app.audit.models import AuditEvent
from app.errors import ProblemException
from app.gateway.connector_client import ConnectorProblem
from app.gateway.connector_contract import ProviderEventModel
from app.persistence.database import Database
from app.persistence.models.enums import (
    ActionCategory,
    ActionClass,
    ActionStatus,
    PolicyDecision,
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


async def _challenged_purchase(
    database: Database,
    service: ActionService,
    execution: ActionExecutionService,
    connector: FakeConnector,
):
    connector.execution_result = authenticating("pi_challenged")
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
    result = await execution.execute(
        owner_user_id=dana.id, action_id=proposed.action.id
    )
    return dana, proposed.action.id, result


def _event(kind: str, reference: str = "pi_challenged") -> ProviderEventModel:
    return ProviderEventModel(
        provider="stripe",
        kind=kind,
        externalReference=reference,
        occurredAt=NOW,
    )


async def test_a_challenged_purchase_holds_authenticating_with_no_charge(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """The payment reference is recorded and the handoff URL is not."""
    _dana, action_id, result = await _challenged_purchase(
        database, service, execution, connector
    )

    assert result.status is ActionStatus.AUTHENTICATING
    assert result.externalReference == "pi_challenged"
    assert result.reversible is False
    assert result.executedAt is None
    stored = await _action(database, action_id)
    assert stored.status is ActionStatus.AUTHENTICATING
    assert "stripe.com" not in str(stored.external_reference)
    assert "stripe.com" not in str(stored.parameters)
    assert [event.action for event in await _audit(database)][-1] == "execute_action"


async def test_the_authentication_route_returns_the_hosted_handoff(
    database: Database, client: httpx.AsyncClient, auth, execution: ActionExecutionService,
    service: ActionService, connector: FakeConnector,
) -> None:
    """C-001 createActionAuthentication returns the transport-only step."""
    dana, action_id, _result = await _challenged_purchase(
        database, service, execution, connector
    )

    response = await client.post(
        f"/v1/actions/{action_id}/authentication", headers=await auth(dana.id)
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["authenticationUrl"].startswith("https://checkout.stripe.com/")
    assert body["expiresAt"] is not None
    called_action_id, request = connector.authentications[0]
    assert called_action_id == action_id
    assert request.connection_id == "connection-stripe"
    assert request.external_reference == "pi_challenged"


async def test_the_handoff_is_refused_for_a_settled_action(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """Only an authenticating purchase has a step to open."""
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    proposed = await propose(service, database, owner=dana, thread=thread)

    with pytest.raises(ProblemException) as raised:
        await execution.authentication(
            owner_user_id=dana.id, action_id=proposed.action.id
        )

    assert raised.value.status == 409
    assert connector.authentications == []


async def test_a_settled_payment_reports_a_conflict(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """A payment Stripe no longer holds needs authentication is a conflict."""
    dana, action_id, _result = await _challenged_purchase(
        database, service, execution, connector
    )
    connector.authentication_failures = [
        ConnectorProblem(
            status=409,
            code="not_authenticating",
            detail="The payment does not require authentication.",
        )
    ]

    with pytest.raises(ProblemException) as raised:
        await execution.authentication(owner_user_id=dana.id, action_id=action_id)

    assert raised.value.status == 409


async def test_a_confirmed_payment_completes_the_action(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """NFR-040: only Stripe's confirmation may produce executed."""
    _dana, action_id, _result = await _challenged_purchase(
        database, service, execution, connector
    )

    applied = await execution.apply_provider_event(
        _event("payment_succeeded")
    )

    assert applied is True
    stored = await _action(database, action_id)
    assert stored.status is ActionStatus.EXECUTED
    assert stored.executed_at is not None
    assert stored.reversible is True
    assert stored.external_reference == "pi_challenged"
    assert [event.action for event in await _audit(database)][-1] == "execute_action"
    again = await execution.apply_provider_event(_event("payment_succeeded"))
    assert again is False


async def test_an_abandoned_challenge_ends_failed_with_no_charge(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """FEAT-006: abandoning the step charges nothing and ends the action failed."""
    _dana, action_id, _result = await _challenged_purchase(
        database, service, execution, connector
    )

    assert await execution.apply_provider_event(_event("authentication_abandoned"))

    stored = await _action(database, action_id)
    assert stored.status is ActionStatus.FAILED
    assert stored.reversible is False
    assert stored.executed_at is None
    assert [event.action for event in await _audit(database)][-1] == "execute_action"


async def test_an_expired_challenge_ends_failed_with_no_charge(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """NFR-040: expiry charges nothing and cannot be retried into a capture."""
    dana, action_id, _result = await _challenged_purchase(
        database, service, execution, connector
    )

    assert await execution.apply_provider_event(_event("authentication_expired"))

    assert (await _action(database, action_id)).status is ActionStatus.FAILED
    with pytest.raises(ProblemException) as raised:
        await execution.execute(owner_user_id=dana.id, action_id=action_id)
    assert raised.value.status == 409


async def test_a_confirmed_refund_ends_undone(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """A refund confirmed after the fact is the same outcome as a synchronous undo."""
    connector.execution_result = authenticating("pi_challenged")
    _dana, action_id, _result = await _challenged_purchase(
        database, service, execution, connector
    )
    assert await execution.apply_provider_event(_event("payment_succeeded"))
    assert await execution.apply_provider_event(_event("refund_succeeded"))

    stored = await _action(database, action_id)
    assert stored.status is ActionStatus.UNDONE
    assert stored.external_reference == "pi_challenged"
    assert [event.action for event in await _audit(database)][-1] == "undo_action"


async def test_an_event_for_an_unknown_reference_changes_nothing(
    database: Database, execution: ActionExecutionService,
) -> None:
    """A provider event that names no action this executor started is ignored."""
    assert await execution.apply_provider_event(_event("payment_succeeded", "pi_unknown")) is False


async def test_an_event_does_not_move_a_settled_action(
    database: Database, execution: ActionExecutionService, service: ActionService,
    connector: FakeConnector,
) -> None:
    """A late failure event never overrides a confirmed charge."""
    _dana, action_id, _result = await _challenged_purchase(
        database, service, execution, connector
    )
    assert await execution.apply_provider_event(_event("payment_succeeded"))

    assert await execution.apply_provider_event(_event("payment_failed")) is False
    assert (await _action(database, action_id)).status is ActionStatus.EXECUTED