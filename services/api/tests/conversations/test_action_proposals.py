"""A turn's action proposal becomes an Action and its Approval (FEAT-004 AC3, FEAT-007).

The conversation path pauses the thread on any proposal; the actions module records
the Action and, when policy returns ``ask`` or the plan is high risk, the pending
Approval the owner sees in the approvals list (C-001, C-003).
"""

from __future__ import annotations

from datetime import datetime
from uuid import uuid4

import httpx
from conversation_helpers import (
    NOW,
    action_result,
    create_friendship,
    create_thread,
    create_user,
    get_shadow,
)

from app.persistence.models.enums import (
    ActionCategory,
    PolicyDecision,
    PolicyScopeType,
    ThreadKind,
)
from app.persistence.models.policy import PolicyRule


async def _thread(database):
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    friendship = await create_friendship(
        database, requester_id=dana.id, addressee_id=jonas.id
    )
    thread = await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, jonas.id],
        last_message_at=NOW,
    )
    return dana, jonas, friendship, thread


async def test_a_proposed_action_appears_in_approvals_and_the_thread_waits(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana, _jonas, _friendship, thread = await _thread(database)
    shadow = await get_shadow(database, dana.id)
    turn_client.result = action_result(
        category="purchase", target_service="none", cost_cents=2500
    )
    headers = await auth(dana.id)

    sent = await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Book the table and pay the deposit."},
        headers={**headers, "Idempotency-Key": "proposal"},
    )

    assert sent.status_code == 201
    approvals = await client.get("/v1/approvals", headers=headers)
    items = approvals.json()["items"]
    assert len(items) == 1
    approval = items[0]["approval"]
    action = items[0]["action"]
    assert approval["status"] == "pending"
    assert datetime.fromisoformat(approval["expiresAt"]) > datetime.fromisoformat(
        approval["createdAt"]
    )
    assert action["threadId"] == thread.id
    assert action["ownerUserId"] == dana.id
    assert action["actorShadowId"] == shadow.id
    assert action["category"] == "purchase"
    assert action["costCents"] == 2500

    detail = await client.get(f"/v1/threads/{thread.id}", headers=headers)
    assert detail.json()["thread"]["status"] == "paused"

    waiting = await client.get(
        "/v1/threads", params={"waitingForOwner": "true"}, headers=headers
    )
    rows = waiting.json()["items"]
    assert [row["thread"]["id"] for row in rows] == [thread.id]
    assert rows[0]["waitingForOwner"] is True

    log = await client.get("/v1/actions", headers=headers)
    assert [item["id"] for item in log.json()["items"]] == [action["id"]]


async def test_the_proposal_is_evaluated_against_the_relationship_scope(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana, _jonas, friendship, thread = await _thread(database)
    rule_id = str(uuid4())
    async with database.session() as session:
        session.add(
            PolicyRule(
                id=rule_id,
                user_id=dana.id,
                scope_type=PolicyScopeType.RELATIONSHIP,
                scope_id=friendship.id,
                action_category=ActionCategory.SCHEDULING,
                decision=PolicyDecision.ASK,
                spend_limit_cents=None,
                quiet_start=None,
                quiet_end=None,
                approval_window_minutes=90,
                created_at=NOW,
                updated_at=NOW,
            )
        )
        await session.commit()
    # Scheduling defaults to allow, so an approval proves the thread's
    # relationship scope reached the policy evaluation (C-005).
    turn_client.result = action_result(category="scheduling")
    headers = await auth(dana.id)

    await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Can you book us a table?"},
        headers={**headers, "Idempotency-Key": "scoped-proposal"},
    )

    approvals = await client.get("/v1/approvals", headers=headers)
    items = approvals.json()["items"]
    assert len(items) == 1
    assert items[0]["action"]["category"] == "scheduling"


async def test_a_replayed_send_does_not_create_a_second_action(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana, _jonas, _friendship, thread = await _thread(database)
    turn_client.result = action_result(
        category="purchase", target_service="none", cost_cents=2500
    )
    headers = await auth(dana.id)

    first = await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Book the table."},
        headers={**headers, "Idempotency-Key": "replayed-proposal"},
    )
    second = await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Book the table."},
        headers={**headers, "Idempotency-Key": "replayed-proposal"},
    )

    assert second.status_code == 201
    assert second.json()["message"]["id"] == first.json()["message"]["id"]
    log = await client.get("/v1/actions", headers=headers)
    assert len(log.json()["items"]) == 1
