"""Stripe purchase lifecycle acceptance (FEAT-006, NFR-039, NFR-040; issue #310).

Every scenario runs the real API execution path against the real connector
service over HTTP, with Stripe's published test payment methods bound to the
adapter's local test-mode transport. The assertions read the Stripe objects the
simulator created, so a pass proves the charge or refund count, not merely the
connector's own claim.
"""

from __future__ import annotations

from uuid import uuid4

import pytest
from conftest import (
    connect_purchase,
    execution_payload,
    execution_supports_notifier,
    propose_purchase,
    provider_event,
)
from execution_helpers import FakeGrants
from report import StripeRunReport

from app.actions.execution import ActionExecutionService
from app.actions.models import Action
from app.actions.schemas import DecideApprovalRequest
from app.actions.service import ActionService
from app.errors import ProblemException
from app.persistence.database import Database
from app.persistence.models.enums import ActionStatus, PolicyDecision

SUCCESS_CARD = "4242424242424242"
DECLINE_CARD = "4000000000000002"
INSUFFICIENT_FUNDS_CARD = "4000000000009995"
SCA_CARD = "4000000000003220"
DISPUTED_CARD = "4000000000000259"


def _report(
    report: StripeRunReport,
    *,
    scenario: str,
    card: str,
    expected: str,
    observed: str,
    detail: dict | None = None,
) -> None:
    report.record(
        scenario=scenario,
        card=card,
        expected=expected,
        observed=observed,
        passed=True,
        detail=detail or {},
    )


async def _action(database: Database, action_id: str) -> Action:
    async with database.session() as session:
        row = await session.get(Action, action_id)
    assert row is not None
    return row


async def test_a_successful_card_charges_once(
    api_database: Database,
    action_service: ActionService,
    execution: ActionExecutionService,
    connector,
    grants: FakeGrants,
    stripe_report: StripeRunReport,
) -> None:
    """NFR-039: a saved test card is charged once, with one captured PaymentIntent."""
    scenario = await connect_purchase(
        database=api_database,
        service=action_service,
        grants=grants,
        connector=connector,
        card=SUCCESS_CARD,
    )
    proposed = await propose_purchase(
        service=action_service, database=api_database, scenario=scenario
    )

    result = await execution.execute(
        owner_user_id=scenario.owner.id, action_id=proposed.action.id
    )

    state = connector.stripe_state()
    assert result.status is ActionStatus.EXECUTED
    assert result.externalReference is not None
    assert result.reversible is True
    assert state["chargesCreated"] == 1
    assert state["chargedCents"] == 2500
    assert state["charges"][0]["card"] == SUCCESS_CARD
    assert state["paymentIntentAttempts"][0]["outcome"] == "succeeded"
    stored = await _action(api_database, proposed.action.id)
    assert stored.status is ActionStatus.EXECUTED
    assert stored.external_reference == result.externalReference
    _report(
        stripe_report,
        scenario="success",
        card=SUCCESS_CARD,
        expected="one charge at the approved amount",
        observed=(
            f"{result.status.value}; charges={state['chargesCreated']}; "
            f"charged={state['chargedCents']}"
        ),
        detail=state,
    )


async def test_a_declined_card_fails_once_and_is_not_retried(
    api_database: Database,
    action_service: ActionService,
    execution: ActionExecutionService,
    connector,
    grants: FakeGrants,
    stripe_report: StripeRunReport,
) -> None:
    """FEAT-006: a decline is a typed failure with no second attempt and no charge."""
    scenario = await connect_purchase(
        database=api_database,
        service=action_service,
        grants=grants,
        connector=connector,
        card=DECLINE_CARD,
    )
    proposed = await propose_purchase(
        service=action_service, database=api_database, scenario=scenario
    )

    result = await execution.execute(
        owner_user_id=scenario.owner.id, action_id=proposed.action.id
    )

    state = connector.stripe_state()
    assert result.status is ActionStatus.FAILED
    assert result.reversible is False
    assert state["chargesCreated"] == 0
    assert state["chargedCents"] == 0
    assert len(state["paymentIntentAttempts"]) == 1
    assert state["paymentIntentAttempts"][0]["outcome"] == "declined"
    assert state["paymentIntentAttempts"][0]["declineCode"] == "generic_decline"
    _report(
        stripe_report,
        scenario="decline",
        card=DECLINE_CARD,
        expected="typed failure, one attempt, no charge",
        observed=(
            f"{result.status.value}; attempts={len(state['paymentIntentAttempts'])}; "
            f"charges={state['chargesCreated']}"
        ),
        detail=state,
    )


async def test_insufficient_funds_keeps_the_stripe_reason(
    api_database: Database,
    action_service: ActionService,
    execution: ActionExecutionService,
    connector,
    grants: FakeGrants,
    stripe_report: StripeRunReport,
) -> None:
    """FEAT-006: a decline carries a plain-language reason the owner can see."""
    scenario = await connect_purchase(
        database=api_database,
        service=action_service,
        grants=grants,
        connector=connector,
        card=INSUFFICIENT_FUNDS_CARD,
    )
    proposed = await propose_purchase(
        service=action_service, database=api_database, scenario=scenario
    )

    result = await execution.execute(
        owner_user_id=scenario.owner.id, action_id=proposed.action.id
    )

    state = connector.stripe_state()
    assert result.status is ActionStatus.FAILED
    assert state["chargesCreated"] == 0
    assert state["paymentIntentAttempts"][0]["declineCode"] == "insufficient_funds"
    _report(
        stripe_report,
        scenario="insufficient funds",
        card=INSUFFICIENT_FUNDS_CARD,
        expected="typed failure, no charge",
        observed=f"{result.status.value}; charges={state['chargesCreated']}",
        detail=state,
    )


async def test_strong_customer_authentication_completes_and_captures_once(
    api_database: Database,
    action_service: ActionService,
    execution: ActionExecutionService,
    connector,
    grants: FakeGrants,
    stripe_report: StripeRunReport,
) -> None:
    """NFR-040: a challenged payment captures only after Stripe confirms success."""
    scenario = await connect_purchase(
        database=api_database,
        service=action_service,
        grants=grants,
        connector=connector,
        card=SCA_CARD,
    )
    proposed = await propose_purchase(
        service=action_service, database=api_database, scenario=scenario
    )

    challenged = await execution.execute(
        owner_user_id=scenario.owner.id, action_id=proposed.action.id
    )
    before = connector.stripe_state()
    handoff = await execution.authentication(
        owner_user_id=scenario.owner.id, action_id=proposed.action.id
    )
    assert challenged.status is ActionStatus.AUTHENTICATING
    assert challenged.reversible is False
    assert handoff.authenticationUrl.startswith("https://hooks.stripe.com/")
    assert before["chargesCreated"] == 0
    assert before["chargedCents"] == 0

    event = connector.complete(challenged.externalReference)
    ack = connector.relay_webhook(event)
    assert ack["accepted"] is True and ack["duplicate"] is False
    applied = await execution.apply_provider_event(provider_event(ack))

    after = connector.stripe_state()
    assert applied is True
    stored = await _action(api_database, proposed.action.id)
    assert stored.status is ActionStatus.EXECUTED
    assert stored.executed_at is not None
    assert after["chargesCreated"] == 1
    assert after["chargedCents"] == 2500
    _report(
        stripe_report,
        scenario="SCA complete",
        card=SCA_CARD,
        expected="authenticating, then one capture after Stripe confirms",
        observed=(
            f"before={before['chargesCreated']} charge(s); "
            f"after={after['chargesCreated']} charge(s), {after['chargedCents']} cents"
        ),
        detail={"before": before, "after": after},
    )


async def test_an_abandoned_challenge_leaves_no_charge(
    api_database: Database,
    action_service: ActionService,
    execution: ActionExecutionService,
    connector,
    grants: FakeGrants,
    stripe_report: StripeRunReport,
) -> None:
    """FEAT-006 / NFR-040: an abandoned authentication ends failed and charges nothing."""
    scenario = await connect_purchase(
        database=api_database,
        service=action_service,
        grants=grants,
        connector=connector,
        card=SCA_CARD,
    )
    proposed = await propose_purchase(
        service=action_service, database=api_database, scenario=scenario
    )

    challenged = await execution.execute(
        owner_user_id=scenario.owner.id, action_id=proposed.action.id
    )
    assert challenged.status is ActionStatus.AUTHENTICATING

    event = connector.abandon(challenged.externalReference)
    ack = connector.relay_webhook(event)
    applied = await execution.apply_provider_event(provider_event(ack))

    state = connector.stripe_state()
    stored = await _action(api_database, proposed.action.id)
    assert applied is True
    assert stored.status is ActionStatus.FAILED
    assert stored.executed_at is None
    assert state["chargesCreated"] == 0
    assert state["chargedCents"] == 0
    _report(
        stripe_report,
        scenario="SCA abandoned",
        card=SCA_CARD,
        expected="failed with zero captured amount",
        observed=(
            f"{stored.status.value}; charges={state['chargesCreated']}; "
            f"charged={state['chargedCents']}"
        ),
        detail=state,
    )


async def test_a_full_refund_returns_the_whole_charge_once(
    api_database: Database,
    action_service: ActionService,
    execution: ActionExecutionService,
    connector,
    grants: FakeGrants,
    stripe_report: StripeRunReport,
) -> None:
    """FEAT-006: undo refunds the full charge exactly once and reports undone."""
    scenario = await connect_purchase(
        database=api_database,
        service=action_service,
        grants=grants,
        connector=connector,
        card=SUCCESS_CARD,
    )
    proposed = await propose_purchase(
        service=action_service, database=api_database, scenario=scenario
    )
    executed = await execution.execute(
        owner_user_id=scenario.owner.id, action_id=proposed.action.id
    )
    assert executed.status is ActionStatus.EXECUTED

    undone = await execution.undo(
        owner_user_id=scenario.owner.id, action_id=proposed.action.id
    )
    state = connector.stripe_state()
    assert undone.status is ActionStatus.UNDONE
    assert state["chargesCreated"] == 1
    assert state["refundsCreated"] == 1
    assert state["refundedCents"] == 2500
    assert state["refunds"][0]["amount"] == 2500
    assert state["refunds"][0]["status"] == "succeeded"
    _report(
        stripe_report,
        scenario="full refund",
        card=SUCCESS_CARD,
        expected="one refund of the full 2500 cents",
        observed=(
            f"{undone.status.value}; refunds={state['refundsCreated']}; "
            f"refunded={state['refundedCents']}"
        ),
        detail=state,
    )

    with pytest.raises(ProblemException) as raised:
        await execution.undo(
            owner_user_id=scenario.owner.id, action_id=proposed.action.id
        )
    assert raised.value.status == 409
    assert connector.stripe_state()["refundsCreated"] == 1


async def test_a_disputed_charge_is_not_refundable(
    api_database: Database,
    action_service: ActionService,
    execution: ActionExecutionService,
    connector,
    grants: FakeGrants,
    stripe_report: StripeRunReport,
) -> None:
    """FEAT-006: Stripe will not refund a disputed charge; the action stays executed."""
    scenario = await connect_purchase(
        database=api_database,
        service=action_service,
        grants=grants,
        connector=connector,
        card=DISPUTED_CARD,
    )
    proposed = await propose_purchase(
        service=action_service, database=api_database, scenario=scenario
    )
    executed = await execution.execute(
        owner_user_id=scenario.owner.id, action_id=proposed.action.id
    )
    assert executed.status is ActionStatus.EXECUTED

    with pytest.raises(ProblemException) as raised:
        await execution.undo(
            owner_user_id=scenario.owner.id, action_id=proposed.action.id
        )

    state = connector.stripe_state()
    stored = await _action(api_database, proposed.action.id)
    assert raised.value.status == 409
    assert stored.status is ActionStatus.EXECUTED
    assert stored.reversible is False
    assert state["refundsCreated"] == 0
    assert state["refundAttempts"][0]["outcome"] == "charge_disputed"
    _report(
        stripe_report,
        scenario="non-refundable",
        card=DISPUTED_CARD,
        expected="409, action stays executed, no refund",
        observed=(
            f"{stored.status.value}; reversible={stored.reversible}; "
            f"refunds={state['refundsCreated']}"
        ),
        detail=state,
    )


async def test_an_amount_mismatch_charges_nothing(
    api_database: Database,
    action_service: ActionService,
    execution: ActionExecutionService,
    connector,
    grants: FakeGrants,
    stripe_report: StripeRunReport,
) -> None:
    """FEAT-006: a changed merchant total charges nothing and needs a fresh approval."""
    scenario = await connect_purchase(
        database=api_database,
        service=action_service,
        grants=grants,
        connector=connector,
        card=SUCCESS_CARD,
        decision=PolicyDecision.ASK,
    )
    proposed = await propose_purchase(
        service=action_service, database=api_database, scenario=scenario
    )
    assert proposed.approval is not None
    await action_service.decide_approval(
        owner_user_id=scenario.owner.id,
        approval_id=proposed.approval.id,
        payload=DecideApprovalRequest(status="approved"),
    )
    async with api_database.session() as session:
        action = await session.get(Action, proposed.action.id)
        assert action is not None
        action.parameters = {**action.parameters, "amountCents": 2999}
        await session.commit()

    with pytest.raises(ProblemException) as raised:
        await execution.execute(
            owner_user_id=scenario.owner.id, action_id=proposed.action.id
        )

    state = connector.stripe_state()
    stored = await _action(api_database, proposed.action.id)
    assert raised.value.status == 409
    assert stored.status is ActionStatus.APPROVED
    assert state["paymentIntentAttempts"] == []
    assert state["chargesCreated"] == 0
    _report(
        stripe_report,
        scenario="amount mismatch",
        card=SUCCESS_CARD,
        expected="409 before the provider, no charge",
        observed=(
            f"{raised.value.status}; attempts={len(state['paymentIntentAttempts'])}; "
            f"charges={state['chargesCreated']}"
        ),
        detail=state,
    )


async def test_a_duplicate_idempotency_key_creates_one_charge(
    connector,
    stripe_report: StripeRunReport,
) -> None:
    """C-006: a repeated key returns the first result and never charges twice."""
    owner_id = uuid4().hex
    connection_id = connector.connect(owner_id, SUCCESS_CARD)
    key = f"stripe-acceptance-duplicate-{uuid4().hex}"
    payload = execution_payload(
        owner_user_id=owner_id,
        connection_id=connection_id,
        idempotency_key=key,
    )

    first = connector.execute(payload)
    second = connector.execute(payload)

    state = connector.stripe_state()
    assert first.status_code == 200, first.text
    assert second.status_code == 200, second.text
    assert first.json() == second.json()
    assert first.json()["status"] == "executed"
    assert state["chargesCreated"] == 1
    assert len(state["paymentIntentAttempts"]) == 1
    _report(
        stripe_report,
        scenario="duplicate idempotency key",
        card=SUCCESS_CARD,
        expected="one charge, same recorded outcome",
        observed=(
            f"charges={state['chargesCreated']}; "
            f"attempts={len(state['paymentIntentAttempts'])}"
        ),
        detail=state,
    )


async def test_a_provider_5xx_is_retried_twice_with_the_same_key(
    connector,
    stripe_report: StripeRunReport,
) -> None:
    """C-006 / FEAT-006: a transient 5xx is retried at most twice with one key."""
    owner_id = uuid4().hex
    connection_id = connector.connect(owner_id, SUCCESS_CARD)
    connector.fail_next(2)
    key = f"stripe-acceptance-5xx-recovery-{uuid4().hex}"
    payload = execution_payload(
        owner_user_id=owner_id,
        connection_id=connection_id,
        idempotency_key=key,
    )

    response = connector.execute(payload)

    state = connector.stripe_state()
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "executed"
    assert state["chargesCreated"] == 1
    assert [attempt["outcome"] for attempt in state["paymentIntentAttempts"]] == [
        "server_error",
        "server_error",
        "succeeded",
    ]
    assert {
        attempt["idempotencyKey"] for attempt in state["paymentIntentAttempts"]
    } == {key}
    _report(
        stripe_report,
        scenario="provider 5xx recovered",
        card=SUCCESS_CARD,
        expected="two retries, then one charge",
        observed=(
            f"attempts={[a['outcome'] for a in state['paymentIntentAttempts']]}; "
            f"charges={state['chargesCreated']}"
        ),
        detail=state,
    )


async def test_a_persistent_provider_5xx_fails_without_a_charge(
    connector,
    stripe_report: StripeRunReport,
) -> None:
    """C-006: a persistent 5xx ends failed after the bounded retry and charges nothing."""
    owner_id = uuid4().hex
    connection_id = connector.connect(owner_id, SUCCESS_CARD)
    connector.fail_next(10)
    key = f"stripe-acceptance-5xx-failure-{uuid4().hex}"
    payload = execution_payload(
        owner_user_id=owner_id,
        connection_id=connection_id,
        idempotency_key=key,
    )

    response = connector.execute(payload)

    state = connector.stripe_state()
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "failed"
    assert state["chargesCreated"] == 0
    assert len(state["paymentIntentAttempts"]) == 3
    assert {
        attempt["idempotencyKey"] for attempt in state["paymentIntentAttempts"]
    } == {key}
    _report(
        stripe_report,
        scenario="provider 5xx persistent",
        card=SUCCESS_CARD,
        expected="failed after three attempts, no charge",
        observed=(
            f"{body['status']}; attempts={len(state['paymentIntentAttempts'])}; "
            f"charges={state['chargesCreated']}"
        ),
        detail=state,
    )


async def test_a_declined_purchase_notifies_the_owner(
    api_database: Database,
    action_service: ActionService,
    execution: ActionExecutionService,
    notifier,
    connector,
    grants: FakeGrants,
) -> None:
    """FEAT-006: a failed purchase tells the owner; blocked by the #302 port."""
    if not execution_supports_notifier():
        pytest.fail(
            "the execution path has no ActionNotifier port: a declined purchase "
            "does not notify the owner (FEAT-006; #302 adds the port)"
        )
    scenario = await connect_purchase(
        database=api_database,
        service=action_service,
        grants=grants,
        connector=connector,
        card=DECLINE_CARD,
    )
    proposed = await propose_purchase(
        service=action_service, database=api_database, scenario=scenario
    )

    result = await execution.execute(
        owner_user_id=scenario.owner.id, action_id=proposed.action.id
    )

    assert result.status is ActionStatus.FAILED
    assert notifier.failures == [(scenario.owner.id, proposed.action.id)]


async def test_a_challenged_purchase_asks_the_owner_to_authenticate(
    api_database: Database,
    action_service: ActionService,
    execution: ActionExecutionService,
    notifier,
    connector,
    grants: FakeGrants,
) -> None:
    """FEAT-006 / NFR-040: a challenged purchase raises the owner notice."""
    if not execution_supports_notifier():
        pytest.fail(
            "the execution path has no ActionNotifier port: a challenged purchase "
            "does not notify the owner (FEAT-006; #302 adds the port)"
        )
    scenario = await connect_purchase(
        database=api_database,
        service=action_service,
        grants=grants,
        connector=connector,
        card=SCA_CARD,
    )
    proposed = await propose_purchase(
        service=action_service, database=api_database, scenario=scenario
    )

    result = await execution.execute(
        owner_user_id=scenario.owner.id, action_id=proposed.action.id
    )

    assert result.status is ActionStatus.AUTHENTICATING
    assert notifier.authentication == [(scenario.owner.id, proposed.action.id)]
