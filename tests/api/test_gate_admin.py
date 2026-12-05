"""Safety review and admin enforcement acceptance (FEAT-011, FEAT-014).

A safety hold seeded on a real thread message must appear in the Case Detail
projection with its identifier, risk class, score, reason, and state. A reviewer
signs in through the staff two-factor challenge, clears the hold, and resolves
the case; each privileged write leaves an append-only audit entry with actor,
role, action, target, reason, and time. A support role can read the case but not
enforce.
"""

from __future__ import annotations

import uuid

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from tests.support import gate

pytestmark = pytest.mark.gate


async def _seed_hold(*, report_id: str, message_id: str) -> str:
    engine = create_async_engine(gate.database_url())
    hold_id = str(uuid.uuid4())
    try:
        async with engine.begin() as connection:
            await connection.execute(
                text(
                    "INSERT INTO message_holds "
                    "(id, message_id, category, severity, reason, status, created_at) "
                    "VALUES (:id, :message_id, 'violence', 0.91, "
                    "'Threatens another person.', 'held', CURRENT_TIMESTAMP)"
                ),
                {"id": hold_id, "message_id": message_id},
            )
            await connection.execute(
                text("UPDATE reports SET hold_id = :hold_id WHERE id = :report_id"),
                {"hold_id": hold_id, "report_id": report_id},
            )
            await connection.execute(
                text("UPDATE messages SET status = 'held' WHERE id = :message_id"),
                {"message_id": message_id},
            )
    finally:
        await engine.dispose()
    return hold_id


async def _case_with_hold(gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]):
    dana = await gate.create_owner(gate_http, gate_redis, label="case-dana", display_name="Dana")
    sam = await gate.create_owner(gate_http, gate_redis, label="case-sam", display_name="Sam")
    owned_emails.extend([dana.email, sam.email])

    invite = (await gate_http.post("/v1/invites", json={}, headers=dana.headers)).json()
    friendship = (
        await gate_http.post(
            f"/v1/invites/{invite['token']}/resolution",
            json={"shadowConsent": "persistent"},
            headers={**sam.headers, "Idempotency-Key": f"case-{invite['invite']['id']}"},
        )
    ).json()
    await gate_http.post(
        f"/v1/friendships/{friendship['id']}/decision",
        json={"status": "accepted", "shadowConsent": "persistent"},
        headers=sam.headers,
    )
    thread = (
        await gate_http.post(
            "/v1/threads",
            json={"kind": "shadow_shadow", "friendshipId": friendship["id"]},
            headers=dana.headers,
        )
    ).json()["thread"]
    await gate_http.patch(
        f"/v1/threads/{thread['id']}", json={"status": "active"}, headers=dana.headers
    )
    posted = await gate_http.post(
        f"/v1/threads/{thread['id']}/messages",
        json={"body": "I will handle this myself."},
        headers={**dana.headers, "Idempotency-Key": f"case-message-{thread['id']}"},
    )
    assert posted.status_code == 201, posted.text
    message_id = posted.json()["message"]["id"]

    report = await gate_http.post(
        "/v1/reports",
        json={
            "threadId": thread["id"],
            "messageId": message_id,
            "category": "harassment",
            "detail": "The message threatens another person.",
        },
        headers=sam.headers,
    )
    assert report.status_code == 201, report.text
    report_id = report.json()["id"]
    hold_id = await _seed_hold(report_id=report_id, message_id=message_id)
    return dana, sam, report_id, hold_id


async def test_a_reviewer_reads_the_hold_and_resolves_the_case(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    _dana, _sam, report_id, hold_id = await _case_with_hold(
        gate_http, gate_redis, owned_emails
    )
    staff_email = gate.unique_email("reviewer")
    owned_emails.append(staff_email)
    await gate.seed_staff(staff_email)
    session = await gate.sign_in_staff(gate_http, email=staff_email)
    headers = {"Authorization": f"Bearer {session['accessToken']}"}

    case = await gate_http.get(f"/v1/admin/reports/{report_id}", headers=headers)
    assert case.status_code == 200, case.text
    detail = case.json()
    assert detail["report"]["id"] == report_id
    assert detail["thread"]["id"]
    assert detail["messages"]
    assert detail["owner"]["displayName"] == "Dana"
    assert detail["shadow"]["userId"] == detail["owner"]["id"]
    assert detail["hold"]["id"] == hold_id
    assert detail["hold"]["category"] == "violence"
    assert detail["hold"]["severity"] == pytest.approx(0.91)
    assert detail["hold"]["status"] == "held"
    assert detail["hold"]["reason"] == "Threatens another person."
    assert detail["reporter"]["displayName"] == "Sam"

    cleared = await gate_http.post(
        f"/v1/admin/holds/{hold_id}/decision",
        json={"status": "cleared", "reason": "False positive after review."},
        headers=headers,
    )
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["status"] == "cleared"
    assert cleared.json()["reviewedByUserId"] == session["user"]["id"]

    resolved = await gate_http.post(
        f"/v1/admin/reports/{report_id}/resolution",
        json={"status": "resolved", "reason": "Hold cleared and sender warned."},
        headers=headers,
    )
    assert resolved.status_code == 200, resolved.text
    assert resolved.json()["status"] == "resolved"

    repeated = await gate_http.post(
        f"/v1/admin/reports/{report_id}/resolution",
        json={"status": "dismissed", "reason": "Second decision."},
        headers=headers,
    )
    assert repeated.status_code == 409

    # The Phase 1 admin slice has no audit-log read route (Screen 22 is Phase 2);
    # NFR-021 is satisfied by the append-only row written with the decision.
    engine = create_async_engine(gate.database_url())
    try:
        async with engine.connect() as connection:
            result = await connection.execute(
                text(
                    "SELECT action, actor_id, actor_role, target_id, reason, created_at "
                    "FROM audit_events WHERE actor_id = :actor"
                ),
                {"actor": session["user"]["id"]},
            )
            entries = [
                {
                    "action": row[0],
                    "actorId": row[1],
                    "actorRole": row[2],
                    "targetId": row[3],
                    "reason": row[4],
                    "createdAt": row[5],
                }
                for row in result
            ]
    finally:
        await engine.dispose()
    assert any(
        entry["action"] == "clear_message_hold"
        and entry["targetId"] == detail["hold"]["messageId"]
        for entry in entries
    )
    assert any(
        entry["action"] == "resolve_report" and entry["targetId"] == report_id
        for entry in entries
    )
    for entry in entries:
        assert entry["actorId"] == session["user"]["id"]
        assert entry["actorRole"] == "trust_safety_lead"
        assert entry["reason"]
        assert entry["createdAt"]


async def test_a_support_role_can_read_but_not_enforce(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    _dana, _sam, report_id, hold_id = await _case_with_hold(
        gate_http, gate_redis, owned_emails
    )
    support_email = gate.unique_email("support")
    owned_emails.append(support_email)
    await gate.seed_staff(support_email, role="support")
    session = await gate.sign_in_staff(gate_http, email=support_email)
    headers = {"Authorization": f"Bearer {session['accessToken']}"}

    readable = await gate_http.get(f"/v1/admin/reports/{report_id}", headers=headers)
    assert readable.status_code == 200, readable.text

    resolve = await gate_http.post(
        f"/v1/admin/reports/{report_id}/resolution",
        json={"status": "resolved", "reason": "Support cannot do this."},
        headers=headers,
    )
    hold = await gate_http.post(
        f"/v1/admin/holds/{hold_id}/decision",
        json={"status": "blocked", "reason": "Support cannot do this."},
        headers=headers,
    )
    assert resolve.status_code == 403
    assert hold.status_code == 403


async def test_the_audit_store_has_no_edit_or_delete_route(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    staff_email = gate.unique_email("audit")
    owned_emails.append(staff_email)
    await gate.seed_staff(staff_email)
    session = await gate.sign_in_staff(gate_http, email=staff_email)
    headers = {"Authorization": f"Bearer {session['accessToken']}"}

    for method, path in (
        ("delete", "/v1/admin/audit-events"),
        ("patch", "/v1/admin/audit-events"),
        ("delete", "/v1/admin/audit-events/anything"),
    ):
        response = await getattr(gate_http, method)(path, headers=headers)
        assert response.status_code in {404, 405}, (method, path, response.status_code)
