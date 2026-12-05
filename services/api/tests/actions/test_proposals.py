"""Proposal recording and the approval it creates (FEAT-007; FEAT-004 AC3, FEAT-005 AC3)."""

from __future__ import annotations

import logging
from datetime import timedelta

from action_helpers import (
    NOW,
    MutableClock,
    create_thread,
    create_user,
    get_shadow,
    propose,
    set_rule,
)
from sqlalchemy import select

from app.actions.service import ActionApprovalReader, ActionService
from app.persistence.database import Database
from app.persistence.models.actions import Approval
from app.persistence.models.enums import (
    ActionCategory,
    ActionClass,
    ActionStatus,
    ApprovalStatus,
    PolicyDecision,
    RiskLevel,
)
from app.policy.resolver import degraded_resolution


async def test_an_ask_rule_creates_an_action_and_an_approval(
    database: Database, service: ActionService, clock: MutableClock
) -> None:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.PURCHASES,
        decision=PolicyDecision.ASK,
        approval_window_minutes=120,
    )

    result = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.PURCHASE,
        cost_cents=2500,
    )

    assert result.action.status is ActionStatus.PROPOSED
    assert result.action.category is ActionClass.PURCHASE
    assert result.approval_required is True
    assert result.approval is not None
    assert result.approval.status is ApprovalStatus.PENDING
    assert result.approval.expiresAt == NOW + timedelta(minutes=120)
    assert result.approval.actionId == result.action.id


async def test_the_default_ask_window_is_twenty_four_hours(
    database: Database, service: ActionService
) -> None:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)

    result = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.PURCHASE,
        cost_cents=2500,
    )

    assert result.approval is not None
    assert result.approval.expiresAt == NOW + timedelta(hours=24)


async def test_an_allowed_action_has_no_approval(
    database: Database, service: ActionService
) -> None:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)

    result = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.SCHEDULING,
    )

    assert result.action.status is ActionStatus.PROPOSED
    assert result.approval_required is False
    assert result.approval is None


async def test_a_blocked_action_is_recorded_denied_without_an_approval(
    database: Database, service: ActionService
) -> None:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)

    result = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.DATA_SHARE,
    )

    assert result.action.status is ActionStatus.DENIED
    assert result.approval is None
    async with database.session() as session:
        rows = (await session.scalars(select(Approval))).all()
    assert rows == []


async def test_a_high_risk_allowed_action_still_needs_approval(
    database: Database, service: ActionService
) -> None:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.SCHEDULING,
        decision=PolicyDecision.ALLOW,
    )

    result = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.SCHEDULING,
        risk_level=RiskLevel.HIGH,
    )

    assert result.approval is not None
    assert result.approval.expiresAt == NOW + timedelta(hours=24)


async def test_a_spend_limit_above_the_rule_turns_a_purchase_into_an_ask(
    database: Database, service: ActionService
) -> None:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.PURCHASES,
        decision=PolicyDecision.ALLOW,
        spend_limit_cents=5000,
        approval_window_minutes=60,
    )

    result = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.PURCHASE,
        cost_cents=6500,
    )

    assert result.approval is not None
    assert result.approval.expiresAt == NOW + timedelta(minutes=60)


async def test_a_replayed_proposal_returns_the_first_action(
    database: Database, service: ActionService
) -> None:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)

    first = await propose(
        service, database, owner=dana, thread=thread, category=ActionClass.PURCHASE
    )
    second = await propose(
        service, database, owner=dana, thread=thread, category=ActionClass.PURCHASE
    )

    assert second.action.id == first.action.id
    assert second.approval is not None and first.approval is not None
    assert second.approval.id == first.approval.id
    async with database.session() as session:
        actions = (await session.scalars(select(Approval))).all()
    assert len(actions) == 1


async def test_a_degraded_policy_store_falls_back_to_an_approval(
    database: Database, clock: MutableClock
) -> None:
    class DegradedPolicy:
        async def resolve_for_user(self, user_id: str, **_: object):
            return degraded_resolution()

    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    service = ActionService(database=database, policy=DegradedPolicy(), clock=clock)

    result = await propose(
        service, database, owner=dana, thread=thread, category=ActionClass.SCHEDULING
    )

    assert result.approval is not None
    assert result.approval.expiresAt == NOW + timedelta(hours=24)


async def test_proposing_emits_evt_014(
    database: Database, service: ActionService, caplog
) -> None:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    caplog.set_level(logging.INFO, logger="app.actions.analytics")

    await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.PURCHASE,
        cost_cents=2500,
    )

    events = [
        record for record in caplog.records if getattr(record, "eventId", None) == "EVT-014"
    ]
    assert len(events) == 1
    assert events[0].category == "purchase"
    assert events[0].riskLevel == "low"
    assert events[0].costCents == 2500


async def test_the_reader_reports_a_thread_only_while_its_approval_is_live(
    database: Database, service: ActionService, clock: MutableClock
) -> None:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    await propose(
        service, database, owner=dana, thread=thread, category=ActionClass.PURCHASE
    )
    reader = ActionApprovalReader(database)

    assert await reader.pending_thread_ids([thread.id], now=NOW) == {thread.id}

    clock.now = NOW + timedelta(days=2)
    assert await reader.pending_thread_ids([thread.id], now=clock.now) == set()


async def test_the_proposal_carries_the_owner_shadow(
    database: Database, service: ActionService
) -> None:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    shadow = await get_shadow(database, dana.id)

    result = await propose(
        service, database, owner=dana, thread=thread, category=ActionClass.SCHEDULING
    )

    assert result.action.actorShadowId == shadow.id
    assert result.action.threadId == thread.id
    assert result.action.ownerUserId == dana.id
