"""Conversation, policy, and memory acceptance over the booted gateway.

The scenarios use the real routes and the real database. A thread opened without
a reachable Shadow Runtime takes the FEAT-004 fallback (a system notice and a
paused thread); the paused thread still accepts owner messages, which exercises
idempotency, takeover, and the C-005 policy decision. Memory edits show the
corrected/active split FEAT-002 declares.
"""

from __future__ import annotations

import statistics
import time
import uuid

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from tests.support import gate

pytestmark = pytest.mark.gate


async def _pair_with_thread(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
):
    dana = await gate.create_owner(gate_http, gate_redis, label="conv-dana", display_name="Dana")
    sam = await gate.create_owner(gate_http, gate_redis, label="conv-sam", display_name="Sam")
    owned_emails.extend([dana.email, sam.email])

    invite = (await gate_http.post("/v1/invites", json={}, headers=dana.headers)).json()
    friendship = (
        await gate_http.post(
            f"/v1/invites/{invite['token']}/resolution",
            json={"shadowConsent": "persistent"},
            headers={**sam.headers, "Idempotency-Key": f"conv-{invite['invite']['id']}"},
        )
    ).json()
    await gate_http.post(
        f"/v1/friendships/{friendship['id']}/decision",
        json={"status": "accepted", "shadowConsent": "persistent"},
        headers=sam.headers,
    )
    thread = await gate_http.post(
        "/v1/threads",
        json={"kind": "shadow_shadow", "friendshipId": friendship["id"]},
        headers=dana.headers,
    )
    assert thread.status_code == 201, thread.text
    return dana, sam, friendship, thread.json()["thread"]


async def test_thread_opening_falls_back_when_the_runtime_cannot_reply(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    """FEAT-004 fallback: no fabricated shadow reply; the thread pauses with retry."""
    dana, _sam, _friendship, thread = await _pair_with_thread(
        gate_http, gate_redis, owned_emails
    )
    assert thread["kind"] == "shadow_shadow"
    assert thread["disclosureState"] == "labeled"

    messages = await gate_http.get(
        f"/v1/threads/{thread['id']}/messages", headers=dana.headers
    )
    assert messages.status_code == 200, messages.text
    items = messages.json()["items"]
    assert items, "the opening turn must leave a system notice, not an empty thread"
    notice = items[0]["message"]
    assert notice["senderType"] == "system"
    assert notice["status"] == "delivered"
    assert thread["status"] == "paused"


async def test_owner_messages_are_idempotent_and_takeover_is_recorded(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    dana, _sam, _friendship, thread = await _pair_with_thread(
        gate_http, gate_redis, owned_emails
    )
    # The opening fallback pause has no owner cause, so no participant may
    # resume it (FEAT-004, C-001 revision 14). Owners still write while paused.
    refused = await gate_http.patch(
        f"/v1/threads/{thread['id']}",
        json={"status": "active"},
        headers=dana.headers,
    )
    assert refused.status_code == 403, refused.text
    assert refused.json()["detail"] == "Only the owner who paused this thread can resume it."

    key = f"gate-message-1-{thread['id']}"
    first = await gate_http.post(
        f"/v1/threads/{thread['id']}/messages",
        json={"body": "Can we meet Tuesday at 10?"},
        headers={**dana.headers, "Idempotency-Key": key},
    )
    assert first.status_code == 201, first.text
    replay = await gate_http.post(
        f"/v1/threads/{thread['id']}/messages",
        json={"body": "Can we meet Tuesday at 10?"},
        headers={**dana.headers, "Idempotency-Key": key},
    )
    assert replay.status_code == 201
    assert replay.json()["message"]["id"] == first.json()["message"]["id"]

    conflicting = await gate_http.post(
        f"/v1/threads/{thread['id']}/messages",
        json={"body": "A different message"},
        headers={**dana.headers, "Idempotency-Key": key},
    )
    assert conflicting.status_code == 409

    takeover = await gate_http.post(
        f"/v1/threads/{thread['id']}/takeover", headers=dana.headers
    )
    assert takeover.status_code == 200, takeover.text
    history = await gate_http.get(
        f"/v1/threads/{thread['id']}/messages", headers=dana.headers
    )
    bodies = [item["message"]["body"] for item in history.json()["items"]]
    assert any("took over" in body for body in bodies)

    second = await gate_http.post(
        f"/v1/threads/{thread['id']}/takeover", headers=dana.headers
    )
    assert second.status_code == 409


async def test_policy_rules_resolve_a_spend_limit_and_an_overnight_window(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    """FEAT-005, Screens 12 and 13: default, category, limit, and quiet-hours rules."""
    dana, _sam, friendship, thread = await _pair_with_thread(
        gate_http, gate_redis, owned_emails
    )
    shadow = (await gate_http.get("/v1/shadows/me", headers=dana.headers)).json()

    rule = await gate_http.post(
        "/v1/policy-rules",
        json={
            "scopeType": "category",
            "actionCategory": "purchases",
            "decision": "allow",
            "spendLimitCents": 5000,
            "approvalWindowMinutes": 120,
            "quietStart": "22:00",
            "quietEnd": "07:00",
        },
        headers=dana.headers,
    )
    assert rule.status_code == 201, rule.text
    body = rule.json()
    assert body["spendLimitCents"] == 5000
    assert body["quietStart"] == "22:00"
    assert body["quietEnd"] == "07:00"

    decision = await gate_http.post(
        "/internal/v1/policy-decisions",
        json={
            "ownerUserId": dana.user["id"],
            "actorShadowId": shadow["id"],
            "threadId": thread["id"],
            "scope": {"friendshipId": friendship["id"], "groupIds": []},
            "proposedAction": {
                "category": "purchase",
                "targetService": "none",
                "description": "Book the private room",
                "riskLevel": "medium",
                "costCents": 6500,
            },
        },
    )
    assert decision.status_code == 200, decision.text
    assert decision.json()["decision"] == "ask"
    assert decision.json()["matchedRuleId"] == body["id"]

    cleared = await gate_http.patch(
        f"/v1/policy-rules/{body['id']}",
        json={"spendLimitCents": None},
        headers=dana.headers,
    )
    assert cleared.status_code == 200, cleared.text
    assert "spendLimitCents" not in cleared.json()

    allowed = await gate_http.post(
        "/internal/v1/policy-decisions",
        json={
            "ownerUserId": dana.user["id"],
            "actorShadowId": shadow["id"],
            "threadId": thread["id"],
            "scope": {"friendshipId": friendship["id"], "groupIds": []},
            "proposedAction": {
                "category": "purchase",
                "targetService": "none",
                "description": "Book the private room",
                "riskLevel": "medium",
                "costCents": 6500,
            },
        },
    )
    assert allowed.status_code == 200, allowed.text
    assert allowed.json()["decision"] == "allow"

    duplicate = await gate_http.post(
        "/v1/policy-rules",
        json={"scopeType": "category", "actionCategory": "purchases", "decision": "block"},
        headers=dana.headers,
    )
    assert duplicate.status_code == 409

    deleted = await gate_http.delete(f"/v1/policy-rules/{body['id']}", headers=dana.headers)
    assert deleted.status_code == 204


async def test_memory_edits_keep_the_corrected_statement_and_activate_the_new_one(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    """FEAT-002, Screen 17: the owner corrects a memory and the shadow stops citing the old text."""
    owner = await gate.create_owner(gate_http, gate_redis, label="memory")
    owned_emails.append(owner.email)

    created = await gate_http.post(
        "/v1/shadow-memories",
        json={"kind": "preference", "content": "Prefers plans before 10 in the morning."},
        headers=owner.headers,
    )
    assert created.status_code == 201, created.text
    memory_id = created.json()["id"]

    corrected = await gate_http.patch(
        f"/v1/shadow-memories/{memory_id}",
        json={"content": "Prefers plans before 9 in the morning."},
        headers=owner.headers,
    )
    assert corrected.status_code == 200, corrected.text
    assert corrected.json()["content"] == "Prefers plans before 9 in the morning."
    assert corrected.json()["status"] == "active"

    listed = await gate_http.get("/v1/shadow-memories", headers=owner.headers)
    rows = listed.json()["items"]
    statuses = {row["status"] for row in rows}
    assert "corrected" in statuses
    assert any(row["id"] == memory_id and row["status"] == "corrected" for row in rows)

    deleted = await gate_http.delete(f"/v1/shadow-memories/{memory_id}", headers=owner.headers)
    assert deleted.status_code == 204
    after = await gate_http.get("/v1/shadow-memories", headers=owner.headers)
    assert all(row["id"] != memory_id for row in after.json()["items"])


async def test_first_message_page_reads_fifty_messages_within_the_nfr_002_budget(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    """NFR-002: the first page is the most recent 50-message window and stays inside the budget."""
    dana, _sam, _friendship, thread = await _pair_with_thread(
        gate_http, gate_redis, owned_emails
    )
    await gate_http.patch(
        f"/v1/threads/{thread['id']}", json={"status": "active"}, headers=dana.headers
    )

    # Seed the history directly: this test measures the read path (NFR-002), and
    # a human message would otherwise trigger the runtime's reply/fallback path.
    engine = create_async_engine(gate.database_url())
    try:
        async with engine.begin() as connection:
            for index in range(55):
                await connection.execute(
                    text(
                        "INSERT INTO messages "
                        "(id, thread_id, sender_type, sender_user_id, body, "
                        "disclosure_label, status, created_at) "
                        "VALUES (:id, :thread, 'human', :sender, :body, '', "
                        "'delivered', CURRENT_TIMESTAMP + (:offset * INTERVAL '1 second'))"
                    ),
                    {
                        "id": str(uuid.uuid4()),
                        "thread": thread["id"],
                        "sender": dana.user["id"],
                        "body": f"Message {index:02d}",
                        "offset": index,
                    },
                )
    finally:
        await engine.dispose()

    durations: list[float] = []
    for _ in range(10):
        started = time.perf_counter()
        response = await gate_http.get(
            f"/v1/threads/{thread['id']}/messages?limit=50", headers=dana.headers
        )
        durations.append(time.perf_counter() - started)
        assert response.status_code == 200, response.text
        assert len(response.json()["items"]) == 50
        assert response.json()["nextCursor"] is not None

    durations.sort()
    p95 = durations[max(int(len(durations) * 0.95) - 1, 0)]
    assert p95 < 0.8, f"NFR-002 p95 was {statistics.median(durations):.3f}s median / {p95:.3f}s p95"
