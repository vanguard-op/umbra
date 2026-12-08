"""The action's read of the decision a conversation row shows (C-001 rev 13).

Screen 7 leads with the pending decision, and the conversation list asks the
actions module for it once, scoped to the page's threads. This read selects the
summary columns only — no parameters payload, versions, or full entity rows — and
picks the earliest-expiring live approval per thread, with the approval id
breaking a tie (FEAT-007, C-001 revision 13).
"""

from __future__ import annotations

from dataclasses import fields
from datetime import datetime, timedelta
from uuid import uuid4

from action_helpers import NOW, create_thread, create_user, get_shadow

from app.actions import repository
from app.actions.models import Action, Approval
from app.actions.service import ActionService
from app.persistence.database import Database
from app.persistence.models.enums import (
    ActionClass,
    ActionStatus,
    ApprovalStatus,
    RiskLevel,
    TargetService,
)


async def _seed(
    database: Database,
    *,
    thread_id: str,
    owner_id: str,
    category: ActionClass = ActionClass.SCHEDULING,
    description: str = "Book a table for two on Thursday at seven.",
    cost_cents: int = 0,
    parameters: dict[str, object] | None = None,
    expires_at: datetime | None = None,
    action_id: str | None = None,
    approval_id: str | None = None,
) -> tuple[str, str]:
    """Insert one proposed Action with its pending Approval, as the module stores them."""
    shadow = await get_shadow(database, owner_id)
    action = Action(
        id=action_id or str(uuid4()),
        thread_id=thread_id,
        actor_shadow_id=shadow.id,
        owner_user_id=owner_id,
        category=category,
        target_service=(
            TargetService.STRIPE
            if category is ActionClass.PURCHASE
            else TargetService.CALENDAR
        ),
        description=description,
        parameters=parameters or {},
        risk_level=RiskLevel.LOW,
        status=ActionStatus.PROPOSED,
        reversible=True,
        cost_cents=cost_cents,
        created_at=NOW,
        idempotency_key=str(uuid4()),
    )
    approval = Approval(
        id=approval_id or str(uuid4()),
        action_id=action.id,
        owner_user_id=owner_id,
        status=ApprovalStatus.PENDING,
        created_at=NOW,
        expires_at=expires_at or NOW + timedelta(hours=1),
    )
    async with database.session() as session:
        session.add(action)
        session.add(approval)
        await session.commit()
    return action.id, approval.id


async def test_several_pending_approvals_on_one_thread_pick_the_earliest(
    database: Database, service: ActionService
) -> None:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    _late_action, late = await _seed(
        database,
        thread_id=thread.id,
        owner_id=dana.id,
        description="Book the later table.",
        expires_at=NOW + timedelta(hours=4),
    )
    _early_action, early = await _seed(
        database,
        thread_id=thread.id,
        owner_id=dana.id,
        description="Book the earlier table.",
        expires_at=NOW + timedelta(hours=2),
    )
    _last_action, _last = await _seed(
        database,
        thread_id=thread.id,
        owner_id=dana.id,
        description="Book the latest table.",
        expires_at=NOW + timedelta(hours=6),
    )

    decisions = await service.pending_decisions(
        [thread.id], owner_user_id=dana.id, now=NOW
    )

    assert len(decisions) == 1
    assert decisions[0].approval_id == early
    assert decisions[0].approval_id != late
    assert decisions[0].description == "Book the earlier table."


async def test_a_tie_on_expiry_breaks_on_the_approval_id(
    database: Database, service: ActionService
) -> None:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    later_id = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
    earlier_id = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
    await _seed(
        database,
        thread_id=thread.id,
        owner_id=dana.id,
        description="Inserted first, larger id.",
        expires_at=NOW + timedelta(hours=2),
        action_id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
        approval_id=later_id,
    )
    await _seed(
        database,
        thread_id=thread.id,
        owner_id=dana.id,
        description="Inserted second, smaller id.",
        expires_at=NOW + timedelta(hours=2),
        action_id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
        approval_id=earlier_id,
    )

    decisions = await service.pending_decisions(
        [thread.id], owner_user_id=dana.id, now=NOW
    )

    assert [decision.approval_id for decision in decisions] == [earlier_id]


async def test_a_lapsed_approval_is_excluded_and_swept_to_expired(
    database: Database, service: ActionService
) -> None:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    _live_action, live = await _seed(
        database,
        thread_id=thread.id,
        owner_id=dana.id,
        expires_at=NOW + timedelta(minutes=5),
    )
    _lapsed_action, lapsed = await _seed(
        database,
        thread_id=thread.id,
        owner_id=dana.id,
        expires_at=NOW - timedelta(minutes=1),
    )

    decisions = await service.pending_decisions(
        [thread.id], owner_user_id=dana.id, now=NOW
    )

    assert [decision.approval_id for decision in decisions] == [live]
    async with database.session() as session:
        row = await session.get(Approval, lapsed)
    assert row is not None
    assert row.status is ApprovalStatus.EXPIRED


async def test_another_owners_approval_is_excluded(
    database: Database, service: ActionService
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    thread = await create_thread(database, owner_id=dana.id)
    _action, jonas_approval = await _seed(
        database,
        thread_id=thread.id,
        owner_id=jonas.id,
        expires_at=NOW + timedelta(hours=1),
    )

    for_jonas = await service.pending_decisions(
        [thread.id], owner_user_id=jonas.id, now=NOW
    )
    for_dana = await service.pending_decisions(
        [thread.id], owner_user_id=dana.id, now=NOW
    )

    assert [decision.approval_id for decision in for_jonas] == [jonas_approval]
    assert for_dana == []


async def test_a_thread_without_a_live_decision_is_absent(
    database: Database, service: ActionService
) -> None:
    dana = await create_user(database)
    waiting = await create_thread(database, owner_id=dana.id)
    quiet = await create_thread(database, owner_id=dana.id)
    _action, approval = await _seed(
        database,
        thread_id=waiting.id,
        owner_id=dana.id,
        expires_at=NOW + timedelta(hours=1),
    )

    decisions = await service.pending_decisions(
        [waiting.id, quiet.id], owner_user_id=dana.id, now=NOW
    )

    assert [decision.thread_id for decision in decisions] == [waiting.id]
    assert [decision.approval_id for decision in decisions] == [approval]


async def test_currency_is_projected_only_for_a_purchase(
    database: Database, service: ActionService
) -> None:
    dana = await create_user(database)
    scheduling_thread = await create_thread(database, owner_id=dana.id)
    purchase_thread = await create_thread(database, owner_id=dana.id)
    await _seed(
        database,
        thread_id=scheduling_thread.id,
        owner_id=dana.id,
        category=ActionClass.SCHEDULING,
        description="Book a table for two on Thursday at seven.",
        parameters={
            "title": "Table for two",
            "startsAt": "2026-12-10T19:00:00Z",
            "endsAt": "2026-12-10T21:00:00Z",
            "participants": ["Jonas Weber"],
            "currency": "GBP",
        },
        expires_at=NOW + timedelta(hours=1),
    )
    await _seed(
        database,
        thread_id=purchase_thread.id,
        owner_id=dana.id,
        category=ActionClass.PURCHASE,
        description="Reserve the corner table and pay the deposit.",
        cost_cents=2500,
        parameters={
            "merchant": "Bistro Verde",
            "amountCents": 2500,
            "currency": "EUR",
        },
        expires_at=NOW + timedelta(hours=2),
    )

    decisions = await service.pending_decisions(
        [scheduling_thread.id, purchase_thread.id], owner_user_id=dana.id, now=NOW
    )
    by_thread = {decision.thread_id: decision for decision in decisions}

    assert by_thread[scheduling_thread.id].currency is None
    assert by_thread[purchase_thread.id].currency == "EUR"
    assert by_thread[purchase_thread.id].cost_cents == 2500


async def test_the_projection_carries_no_parameter_payload_fields(
    database: Database,
) -> None:
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    await _seed(
        database,
        thread_id=thread.id,
        owner_id=dana.id,
        category=ActionClass.MESSAGING,
        description="Email Jonas about Thursday.",
        parameters={
            "recipient": "jonas@example.test",
            "subject": "Dinner on Thursday",
            "body": "Are you free at seven?",
        },
        expires_at=NOW + timedelta(hours=1),
    )

    async with database.session() as session:
        summaries = await repository.pending_decisions(
            session, [thread.id], owner_user_id=dana.id, now=NOW
        )
        loaded_entities = list(session.identity_map.values())

    assert [field.name for field in fields(repository.PendingDecisionSummary)] == [
        "approval_id",
        "thread_id",
        "description",
        "category",
        "cost_cents",
        "currency",
        "expires_at",
    ]
    summary = summaries[0]
    for excluded in (
        "parameters",
        "versions",
        "recipient",
        "subject",
        "body",
        "data_description",
    ):
        assert not hasattr(summary, excluded)
    # The read selects columns, so it loads no Action or Approval entity.
    assert loaded_entities == []
