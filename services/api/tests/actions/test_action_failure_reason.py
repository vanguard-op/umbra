"""The plain-language failure reason on a failed action (FEAT-006, FEAT-008; C-001).

A failed action carries one short reason the owner reads on Action Detail. The
executor writes it from the outcome it observed, never from a provider response
body, token, or card datum, and every other lifecycle status carries none
(C-001 revision 12, Screen 16).
"""

from __future__ import annotations

import httpx
import pytest
from action_helpers import NOW, create_thread, create_user, propose, set_rule
from execution_helpers import (
    FakeConnector,
    failed,
    gone,
    unavailable,
)
from sqlalchemy import select

from app.actions.execution import ActionExecutionService, failure_reason_for
from app.actions.models import Action
from app.actions.schemas import ActionModel, DecideApprovalRequest
from app.actions.service import ActionService
from app.errors import ProblemException
from app.gateway.connector_contract import ProviderEventModel, UndoResultModel
from app.persistence.database import Database
from app.persistence.models.enums import (
    ActionCategory,
    ActionClass,
    ActionStatus,
    PolicyDecision,
)

_PROVIDER_TEXT = (
    'Declined by issuer for card 4242 4242 4242 4242; raw_body={"error":"do_not_store"}'
)


async def _action(database: Database, action_id: str) -> Action:
    async with database.session() as session:
        row = await session.scalar(select(Action).where(Action.id == action_id))
    assert row is not None
    return row


async def _approved_purchase(
    database: Database, service: ActionService, *, cost_cents: int = 2500
) -> tuple[str, str]:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.PURCHASES,
        decision=PolicyDecision.ASK,
        approval_window_minutes=120,
    )
    proposed = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.PURCHASE,
        cost_cents=cost_cents,
    )
    assert proposed.approval is not None
    await service.decide_approval(
        owner_user_id=dana.id,
        approval_id=proposed.approval.id,
        payload=DecideApprovalRequest(status="approved"),
    )
    return dana.id, proposed.action.id


async def _challenged_purchase(
    database: Database,
    service: ActionService,
    execution: ActionExecutionService,
    connector: FakeConnector,
) -> tuple[str, str]:
    from execution_helpers import authenticating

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
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.PURCHASE,
        cost_cents=2500,
    )
    assert proposed.approval is not None
    await service.decide_approval(
        owner_user_id=dana.id,
        approval_id=proposed.approval.id,
        payload=DecideApprovalRequest(status="approved"),
    )
    await execution.execute(owner_user_id=dana.id, action_id=proposed.action.id)
    return dana.id, proposed.action.id


def _event(kind: str, reference: str = "pi_challenged") -> ProviderEventModel:
    return ProviderEventModel(
        provider="stripe",
        kind=kind,
        externalReference=reference,
        occurredAt=NOW,
        reason=_PROVIDER_TEXT,
    )


async def test_a_decline_stores_the_products_own_reason(
    database: Database,
    execution: ActionExecutionService,
    service: ActionService,
    connector: FakeConnector,
    client: httpx.AsyncClient,
    auth,
) -> None:
    """FEAT-006: a decline fails once with a plain-language reason, not provider text."""
    owner_id, action_id = await _approved_purchase(database, service)
    connector.execution_result = failed("declined", _PROVIDER_TEXT)

    result = await execution.execute(owner_user_id=owner_id, action_id=action_id)

    expected = failure_reason_for("declined")
    assert result.status is ActionStatus.FAILED
    assert result.failureReason == expected
    assert "4242" not in result.failureReason
    assert "raw_body" not in result.failureReason
    stored = await _action(database, action_id)
    assert stored.failure_reason == expected

    response = await client.get(f"/v1/actions/{action_id}", headers=await auth(owner_id))
    assert response.status_code == 200
    assert response.json()["failureReason"] == expected


async def test_a_provider_outage_fails_with_a_reason(
    database: Database,
    execution: ActionExecutionService,
    service: ActionService,
    connector: FakeConnector,
) -> None:
    """FEAT-006: an unreachable provider is retried twice, then fails with the reason."""
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    proposed = await propose(service, database, owner=dana, thread=thread)
    connector.failures = [unavailable(), unavailable(), unavailable()]

    result = await execution.execute(
        owner_user_id=dana.id, action_id=proposed.action.id
    )

    assert result.status is ActionStatus.FAILED
    assert result.failureReason == failure_reason_for("provider_unavailable")
    assert (await _action(database, proposed.action.id)).failure_reason == (
        failure_reason_for("provider_unavailable")
    )


@pytest.mark.parametrize(
    ("kind", "code"),
    [
        ("authentication_abandoned", "authentication_abandoned"),
        ("authentication_expired", "authentication_expired"),
        ("payment_failed", "declined"),
    ],
)
async def test_a_settled_without_a_charge_failure_records_the_reason(
    database: Database,
    execution: ActionExecutionService,
    service: ActionService,
    connector: FakeConnector,
    kind: str,
    code: str,
) -> None:
    """FEAT-006, NFR-040: abandoned, expired, and declined challenges name the outcome."""
    _owner_id, action_id = await _challenged_purchase(
        database, service, execution, connector
    )

    assert await execution.apply_provider_event(_event(kind)) is True

    stored = await _action(database, action_id)
    assert stored.status is ActionStatus.FAILED
    assert stored.failure_reason == failure_reason_for(code)
    assert "4242" not in stored.failure_reason
    assert "raw_body" not in stored.failure_reason
    assert stored.executed_at is None


@pytest.mark.parametrize(
    "status",
    [
        ActionStatus.PROPOSED,
        ActionStatus.APPROVED,
        ActionStatus.AUTHENTICATING,
        ActionStatus.EXECUTED,
        ActionStatus.DENIED,
        ActionStatus.UNDONE,
        ActionStatus.CANCELLED,
    ],
)
async def test_a_non_failed_action_carries_no_reason(
    database: Database,
    execution: ActionExecutionService,
    service: ActionService,
    connector: FakeConnector,
    client: httpx.AsyncClient,
    auth,
    status: ActionStatus,
) -> None:
    """C-001 revision 12: only a failed action carries Action.failureReason."""
    owner_id, action_id = await _status_action(
        database, service, execution, connector, status
    )

    stored = await _action(database, action_id)
    assert stored.status is status
    assert stored.failure_reason is None

    response = await client.get(f"/v1/actions/{action_id}", headers=await auth(owner_id))
    assert response.status_code == 200
    assert "failureReason" not in response.json()


async def _status_action(
    database: Database,
    service: ActionService,
    execution: ActionExecutionService,
    connector: FakeConnector,
    status: ActionStatus,
) -> tuple[str, str]:
    """Drive one action into the requested lifecycle state."""
    if status is ActionStatus.AUTHENTICATING:
        return await _challenged_purchase(database, service, execution, connector)
    if status is ActionStatus.DENIED:
        dana = await create_user(database)
        thread = await create_thread(database, owner_id=dana.id)
        await set_rule(
            database,
            owner_id=dana.id,
            action_category=ActionCategory.SCHEDULING,
            decision=PolicyDecision.BLOCK,
        )
        proposed = await propose(service, database, owner=dana, thread=thread)
        return dana.id, proposed.action.id
    if status is ActionStatus.APPROVED:
        return await _approved_purchase(database, service)
    if status is ActionStatus.EXECUTED:
        owner_id, action_id = await _approved_purchase(database, service)
        await execution.execute(owner_user_id=owner_id, action_id=action_id)
        return owner_id, action_id
    if status is ActionStatus.UNDONE:
        owner_id, action_id = await _approved_purchase(database, service)
        await execution.execute(owner_user_id=owner_id, action_id=action_id)
        await execution.undo(owner_user_id=owner_id, action_id=action_id)
        return owner_id, action_id
    if status is ActionStatus.CANCELLED:
        dana = await create_user(database)
        thread = await create_thread(database, owner_id=dana.id)
        proposed = await propose(service, database, owner=dana, thread=thread)
        connector.failures = [gone()]
        with pytest.raises(ProblemException):
            await execution.execute(
                owner_user_id=dana.id, action_id=proposed.action.id
            )
        return dana.id, proposed.action.id
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    proposed = await propose(service, database, owner=dana, thread=thread)
    return dana.id, proposed.action.id


async def test_a_rejected_undo_keeps_the_action_executed_without_a_reason(
    database: Database,
    execution: ActionExecutionService,
    service: ActionService,
    connector: FakeConnector,
    client: httpx.AsyncClient,
    auth,
) -> None:
    """FEAT-006: a rejected refund is a recovery note, not an action failure."""
    owner_id, action_id = await _approved_purchase(database, service)
    await execution.execute(owner_user_id=owner_id, action_id=action_id)
    connector.undo_result = UndoResultModel(
        status="failed",
        failureCode="refund_rejected",
        failure_reason=_PROVIDER_TEXT,
    )

    response = await client.post(
        f"/v1/actions/{action_id}/undo",
        headers={**await auth(owner_id), "Idempotency-Key": "undo-rejected-1"},
    )

    assert response.status_code == 409
    assert "manual path" in response.json()["detail"]
    stored = await _action(database, action_id)
    assert stored.status is ActionStatus.EXECUTED
    assert stored.failure_reason is None


async def test_a_failed_action_projects_through_the_approval_response(
    database: Database,
    execution: ActionExecutionService,
    service: ActionService,
    connector: FakeConnector,
    client: httpx.AsyncClient,
    auth,
) -> None:
    """C-001 revision 12: the approval's embedded action carries the reason too."""
    owner_id, action_id = await _approved_purchase(database, service)
    connector.execution_result = failed("declined", _PROVIDER_TEXT)
    await execution.execute(owner_user_id=owner_id, action_id=action_id)

    response = await client.get(
        f"/v1/approvals?actionId={action_id}", headers=await auth(owner_id)
    )

    assert response.status_code == 200
    item = response.json()["items"][0]
    assert item["action"]["id"] == action_id
    assert item["action"]["failureReason"] == failure_reason_for("declined")


def test_the_reason_field_is_bounded_to_the_schema_length() -> None:
    """schema.md: failureReason is at most 300 characters."""
    overflow = "x" * 301
    with pytest.raises(ValueError):
        ActionModel(
            id="action-1",
            threadId="thread-1",
            actorShadowId="shadow-1",
            ownerUserId="user-1",
            category=ActionClass.SCHEDULING,
            targetService="calendar",
            description="Book a table.",
            riskLevel="low",
            status=ActionStatus.FAILED,
            reversible=False,
            costCents=0,
            failureReason=overflow,
            versions=[
                {
                    "versionNumber": 1,
                    "source": "proposed",
                    "description": "Book a table.",
                    "parameters": {},
                    "costCents": 0,
                    "createdAt": NOW,
                }
            ],
            createdAt=NOW,
        )


def test_every_product_reason_fits_the_length_bound() -> None:
    """A reason the product writes can never overflow the stored column."""
    from app.actions.execution import _DEFAULT_FAILURE_REASON, _FAILURE_REASONS

    reasons = {*_FAILURE_REASONS.values(), _DEFAULT_FAILURE_REASON}
    assert all(len(reason) <= 300 for reason in reasons)
    assert all(reason.strip() for reason in reasons)
