"""The conversation list names the decision a waiting thread waits on (FEAT-007).

Screen 7 leads with the pending decision, and C-001 revision 13 projects it as
``pendingDecision``, required and nullable, on every thread list item. It is
present only while an owner Approval is pending and before its ``expiresAt``, and
``waitingForOwner`` follows exactly the same condition.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import httpx
from conversation_helpers import (
    NOW,
    create_pending_approval,
    create_thread,
    create_user,
    get_shadow,
)

from app.persistence.models.enums import ActionClass, ThreadKind


async def _thread(database):
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    thread = await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, jonas.id],
        last_message_at=NOW,
    )
    return dana, thread, await get_shadow(database, dana.id)


def _decision(item: dict) -> dict:
    assert "pendingDecision" in item, "pendingDecision must be present, not omitted"
    return item["pendingDecision"]


async def test_a_thread_without_an_approval_carries_a_null_decision(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _thread_row, _shadow = await _thread(database)
    headers = await auth(dana.id)

    response = await client.get("/v1/threads", headers=headers)

    assert response.status_code == 200
    item = response.json()["items"][0]
    assert _decision(item) is None
    assert item["waitingForOwner"] is False


async def test_a_pending_scheduling_decision_carries_no_cost_or_currency(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, thread, shadow = await _thread(database)
    _action, approval = await create_pending_approval(
        database,
        thread=thread,
        owner=dana,
        shadow=shadow,
        category=ActionClass.SCHEDULING,
        description="Book a table for two on Thursday at seven.",
        cost_cents=0,
        parameters={
            "title": "Table for two",
            "startsAt": "2026-12-10T19:00:00Z",
            "endsAt": "2026-12-10T21:00:00Z",
            "participants": ["Jonas Weber"],
        },
    )
    headers = await auth(dana.id)

    response = await client.get("/v1/threads", headers=headers)

    item = response.json()["items"][0]
    decision = _decision(item)
    assert item["waitingForOwner"] is True
    assert set(decision) == {
        "approvalId",
        "actionDescription",
        "actionCategory",
        "costCents",
        "expiresAt",
    }
    assert decision["approvalId"] == approval.id
    assert decision["actionDescription"] == (
        "Book a table for two on Thursday at seven."
    )
    assert decision["actionCategory"] == "scheduling"
    assert decision["costCents"] == 0
    assert datetime.fromisoformat(decision["expiresAt"]) == (
        NOW + timedelta(hours=1)
    )


async def test_a_purchase_decision_carries_its_currency(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, thread, shadow = await _thread(database)
    _action, approval = await create_pending_approval(
        database,
        thread=thread,
        owner=dana,
        shadow=shadow,
        category=ActionClass.PURCHASE,
        description="Reserve the corner table and pay the deposit.",
        cost_cents=2500,
        parameters={
            "merchant": "Bistro Verde",
            "amountCents": 2500,
            "currency": "EUR",
        },
    )
    headers = await auth(dana.id)

    response = await client.get("/v1/threads", headers=headers)

    decision = _decision(response.json()["items"][0])
    assert decision["approvalId"] == approval.id
    assert decision["actionCategory"] == "purchase"
    assert decision["costCents"] == 2500
    assert decision["currency"] == "EUR"


async def test_the_earliest_expiring_approval_wins(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, thread, shadow = await _thread(database)
    _late_action, late = await create_pending_approval(
        database,
        thread=thread,
        owner=dana,
        shadow=shadow,
        description="Book the later table.",
        expires_at=NOW + timedelta(hours=3),
    )
    _early_action, early = await create_pending_approval(
        database,
        thread=thread,
        owner=dana,
        shadow=shadow,
        description="Book the earlier table.",
        expires_at=NOW + timedelta(hours=1),
    )
    headers = await auth(dana.id)

    response = await client.get("/v1/threads", headers=headers)

    decision = _decision(response.json()["items"][0])
    assert decision["approvalId"] == early.id
    assert decision["approvalId"] != late.id
    assert decision["actionDescription"] == "Book the earlier table."


async def test_a_lapsed_approval_leaves_the_row_quiet(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, thread, shadow = await _thread(database)
    await create_pending_approval(
        database,
        thread=thread,
        owner=dana,
        shadow=shadow,
        expires_at=NOW - timedelta(minutes=1),
    )
    headers = await auth(dana.id)

    response = await client.get("/v1/threads", headers=headers)

    item = response.json()["items"][0]
    assert _decision(item) is None
    assert item["waitingForOwner"] is False

    waiting = await client.get(
        "/v1/threads", params={"waitingForOwner": "true"}, headers=headers
    )
    quiet = await client.get(
        "/v1/threads", params={"waitingForOwner": "false"}, headers=headers
    )
    assert waiting.json()["items"] == []
    assert [row["thread"]["id"] for row in quiet.json()["items"]] == [thread.id]


async def test_another_owners_approval_never_decides_the_row(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, thread, _shadow = await _thread(database)
    jonas = await create_user(database, display_name="Jonas Weber")
    _action, _approval = await create_pending_approval(
        database,
        thread=thread,
        owner=jonas,
        shadow=await get_shadow(database, jonas.id),
        expires_at=NOW + timedelta(hours=1),
    )
    headers = await auth(dana.id)

    response = await client.get("/v1/threads", headers=headers)

    item = response.json()["items"][0]
    assert _decision(item) is None
    assert item["waitingForOwner"] is False


async def test_only_the_threads_with_a_live_decision_filter_as_waiting(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    waiting_thread = await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, jonas.id],
        last_message_at=NOW,
    )
    quiet_thread = await create_thread(
        database,
        kind=ThreadKind.OWNER_SHADOW,
        participant_ids=[dana.id],
        last_message_at=NOW - timedelta(minutes=5),
    )
    shadow = await get_shadow(database, dana.id)
    await create_pending_approval(
        database,
        thread=waiting_thread,
        owner=dana,
        shadow=shadow,
        expires_at=datetime.now(UTC) + timedelta(hours=1),
    )
    headers = await auth(dana.id)

    response = await client.get("/v1/threads", headers=headers)

    items = {row["thread"]["id"]: row for row in response.json()["items"]}
    assert items[waiting_thread.id]["waitingForOwner"] is True
    assert _decision(items[waiting_thread.id]) is not None
    assert items[quiet_thread.id]["waitingForOwner"] is False
    assert _decision(items[quiet_thread.id]) is None
