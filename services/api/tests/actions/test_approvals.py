"""Approval listing, decisions, expiry, and rule-change withdrawal (FEAT-007; Screen 8)."""

from __future__ import annotations

import logging
from datetime import timedelta

import httpx
from action_helpers import NOW, create_thread, create_user, propose, set_rule

from app.actions.service import ActionService
from app.persistence.database import Database
from app.persistence.models.enums import (
    ActionCategory,
    ActionClass,
    ActionStatus,
    ApprovalStatus,
    PolicyDecision,
)


async def _pending(
    database: Database, service: ActionService, *, window_minutes: int = 120
):
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.PURCHASES,
        decision=PolicyDecision.ASK,
        approval_window_minutes=window_minutes,
    )
    result = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.PURCHASE,
        cost_cents=2500,
    )
    assert result.approval is not None
    return dana, thread, result


async def test_list_approvals_returns_the_approval_and_its_action(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth
) -> None:
    dana, _thread, result = await _pending(database, service)
    headers = await auth(dana.id)

    response = await client.get("/v1/approvals?status=pending", headers=headers)

    assert response.status_code == 200
    body = response.json()
    assert body["nextCursor"] is None
    assert len(body["items"]) == 1
    assert body["items"][0]["approval"]["id"] == result.approval.id
    assert body["items"][0]["approval"]["status"] == "pending"
    assert body["items"][0]["action"]["id"] == result.action.id
    assert body["items"][0]["action"]["costCents"] == 2500


async def test_list_approvals_filters_by_action_and_pages(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth
) -> None:
    dana, thread, first = await _pending(database, service)
    second = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.PURCHASE,
        description="Buy the second deposit.",
        cost_cents=4000,
    )
    headers = await auth(dana.id)

    filtered = await client.get(
        f"/v1/approvals?actionId={first.action.id}", headers=headers
    )
    assert [item["approval"]["id"] for item in filtered.json()["items"]] == [
        first.approval.id
    ]

    page = await client.get("/v1/approvals?limit=1", headers=headers)
    assert page.status_code == 200
    assert len(page.json()["items"]) == 1
    cursor = page.json()["nextCursor"]
    assert cursor is not None
    next_page = await client.get(
        f"/v1/approvals?limit=1&cursor={cursor}", headers=headers
    )
    assert next_page.status_code == 200
    assert len(next_page.json()["items"]) == 1
    assert next_page.json()["nextCursor"] is None
    assert {
        page.json()["items"][0]["approval"]["id"],
        next_page.json()["items"][0]["approval"]["id"],
    } == {first.approval.id, second.approval.id}


async def test_approving_records_the_decision_and_emits_evt_015(
    database: Database,
    service: ActionService,
    client: httpx.AsyncClient,
    auth,
    caplog,
) -> None:
    dana, _thread, result = await _pending(database, service)
    headers = await auth(dana.id)
    caplog.set_level(logging.INFO, logger="app.actions.analytics")

    response = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={"status": "approved", "note": "Go ahead."},
        headers={**headers, "Idempotency-Key": "approve-1"},
    )

    assert response.status_code == 200
    approval = response.json()
    assert approval["status"] == "approved"
    assert approval["note"] == "Go ahead."
    assert approval["decidedAt"] is not None

    action = await client.get(f"/v1/actions/{result.action.id}", headers=headers)
    assert action.json()["status"] == "approved"
    events = [
        record for record in caplog.records if getattr(record, "eventId", None) == "EVT-015"
    ]
    assert len(events) == 1
    assert events[0].category == "purchase"


async def test_denying_records_the_decision_and_emits_evt_016(
    database: Database,
    service: ActionService,
    client: httpx.AsyncClient,
    auth,
    caplog,
) -> None:
    dana, _thread, result = await _pending(database, service)
    headers = await auth(dana.id)
    caplog.set_level(logging.INFO, logger="app.actions.analytics")

    response = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={"status": "denied", "note": "Too expensive."},
        headers={**headers, "Idempotency-Key": "deny-1"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "denied"
    action = await client.get(f"/v1/actions/{result.action.id}", headers=headers)
    assert action.json()["status"] == "denied"
    events = [
        record for record in caplog.records if getattr(record, "eventId", None) == "EVT-016"
    ]
    assert len(events) == 1


async def test_the_first_decision_wins(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth
) -> None:
    dana, _thread, result = await _pending(database, service)
    headers = await auth(dana.id)

    first = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={"status": "approved", "note": "Booked it."},
        headers={**headers, "Idempotency-Key": "first"},
    )
    second = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={"status": "denied", "note": "Changed my mind."},
        headers={**headers, "Idempotency-Key": "second"},
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json()["status"] == "approved"
    assert second.json()["note"] == "Booked it."


async def test_a_replayed_decision_returns_the_first_result_once(
    database: Database,
    service: ActionService,
    client: httpx.AsyncClient,
    auth,
    caplog,
) -> None:
    dana, _thread, result = await _pending(database, service)
    headers = await auth(dana.id)
    caplog.set_level(logging.INFO, logger="app.actions.analytics")
    request = {
        "status": "approved",
        "note": "Go ahead.",
    }
    idempotent_headers = {**headers, "Idempotency-Key": "same-key"}

    first = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json=request,
        headers=idempotent_headers,
    )
    second = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json=request,
        headers=idempotent_headers,
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json() == first.json()
    events = [
        record for record in caplog.records if getattr(record, "eventId", None) == "EVT-015"
    ]
    assert len(events) == 1


async def test_a_decision_after_expiry_is_refused_and_the_approval_expires(
    database: Database,
    service: ActionService,
    client: httpx.AsyncClient,
    auth,
    clock,
) -> None:
    dana, _thread, result = await _pending(database, service, window_minutes=120)
    headers = await auth(dana.id)
    clock.now = NOW + timedelta(minutes=120)

    response = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={"status": "approved"},
        headers={**headers, "Idempotency-Key": "late"},
    )

    assert response.status_code == 409
    listed = await client.get("/v1/approvals", headers=headers)
    assert listed.json()["items"][0]["approval"]["status"] == "expired"
    action = await client.get(f"/v1/actions/{result.action.id}", headers=headers)
    assert action.json()["status"] == "proposed"


async def test_a_pending_approval_past_its_window_lists_as_expired(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth, clock
) -> None:
    dana, _thread, _result = await _pending(database, service, window_minutes=120)
    headers = await auth(dana.id)
    clock.now = NOW + timedelta(minutes=121)

    pending = await client.get("/v1/approvals?status=pending", headers=headers)
    expired = await client.get("/v1/approvals?status=expired", headers=headers)

    assert pending.json()["items"] == []
    assert expired.json()["items"][0]["approval"]["status"] == "expired"


async def test_a_rule_change_to_block_withdraws_the_approval(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth
) -> None:
    dana, _thread, result = await _pending(database, service, window_minutes=120)
    headers = await auth(dana.id)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.PURCHASES,
        decision=PolicyDecision.BLOCK,
        approval_window_minutes=120,
    )

    response = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={"status": "approved"},
        headers={**headers, "Idempotency-Key": "after-rule-change"},
    )

    assert response.status_code == 409
    listed = await client.get("/v1/approvals", headers=headers)
    assert listed.json()["items"][0]["approval"]["status"] == "expired"
    action = await client.get(f"/v1/actions/{result.action.id}", headers=headers)
    assert action.json()["status"] == "denied"


async def test_an_owner_cannot_decide_another_owners_approval(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth
) -> None:
    _dana, _thread, result = await _pending(database, service)
    intruder = await create_user(database, display_name="Jonas Weber")
    headers = await auth(intruder.id)

    response = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={"status": "approved"},
        headers={**headers, "Idempotency-Key": "intruder"},
    )

    assert response.status_code == 404


async def test_a_decision_rejects_a_non_decidable_status(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth
) -> None:
    dana, _thread, result = await _pending(database, service)
    headers = await auth(dana.id)

    response = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={"status": "pending"},
        headers={**headers, "Idempotency-Key": "bad-status"},
    )

    assert response.status_code == 422


async def test_a_decision_requires_the_idempotency_key(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth
) -> None:
    dana, _thread, result = await _pending(database, service)
    headers = await auth(dana.id)

    response = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={"status": "approved"},
        headers=headers,
    )

    assert response.status_code == 422


async def test_a_decision_for_a_missing_approval_is_refused(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database)
    headers = await auth(dana.id)

    response = await client.post(
        "/v1/approvals/missing/decision",
        json={"status": "approved"},
        headers={**headers, "Idempotency-Key": "missing"},
    )

    assert response.status_code == 404


async def test_the_service_expires_due_approvals(
    database: Database, service: ActionService, clock
) -> None:
    _dana, _thread, result = await _pending(database, service, window_minutes=120)
    clock.now = NOW + timedelta(hours=3)

    assert await service.expire_due() == 1

    listed = await service.list_approvals(owner_user_id=result.action.ownerUserId)
    assert listed.items[0].approval.status is ApprovalStatus.EXPIRED
    assert listed.items[0].action.status is ActionStatus.PROPOSED
