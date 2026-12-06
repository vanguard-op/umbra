"""Approval listing, decisions, expiry, and rule-change withdrawal (FEAT-007; Screen 8)."""

from __future__ import annotations

import logging
from datetime import timedelta

import httpx
from action_helpers import NOW, create_thread, create_user, propose, set_rule
from sqlalchemy import select

from app.actions.service import ActionService
from app.audit.models import AuditEvent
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
    assert "previousAction" not in body["items"][0]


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
    body = response.json()
    approval = body["approval"]
    assert approval["status"] == "approved"
    assert approval["note"] == "Go ahead."
    assert approval["decidedAt"] is not None
    assert body["action"]["id"] == result.action.id
    assert body["action"]["status"] == "approved"
    assert "previousAction" not in body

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
    body = response.json()
    assert body["approval"]["status"] == "denied"
    assert body["action"]["status"] == "denied"
    assert "previousAction" not in body
    action = await client.get(f"/v1/actions/{result.action.id}", headers=headers)
    assert action.json()["status"] == "denied"
    events = [
        record for record in caplog.records if getattr(record, "eventId", None) == "EVT-016"
    ]
    assert len(events) == 1


async def _audit_events(database: Database) -> list[AuditEvent]:
    async with database.session() as session:
        return list(
            (
                await session.scalars(
                    select(AuditEvent).order_by(AuditEvent.created_at, AuditEvent.action)
                )
            ).all()
        )


async def test_an_approved_edit_replaces_the_action_and_returns_both_versions(
    database: Database,
    service: ActionService,
    client: httpx.AsyncClient,
    auth,
    caplog,
) -> None:
    dana, _thread, result = await _pending(database, service)
    headers = await auth(dana.id)
    caplog.set_level(logging.INFO, logger="app.actions.analytics")
    proposed_description = result.action.description
    edited_description = "Book a table for two on Friday at eight."

    response = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={
            "status": "approved",
            "note": "Moved it to Friday.",
            "edits": {
                "description": edited_description,
                "parameters": {"amountCents": 3000},
            },
        },
        headers={**headers, "Idempotency-Key": "edit-and-approve"},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["approval"]["status"] == "approved"
    assert body["approval"]["note"] == "Moved it to Friday."
    assert body["action"]["description"] == edited_description
    assert body["action"]["costCents"] == 3000
    assert body["action"]["parameters"]["amountCents"] == 3000
    assert len(body["action"]["versions"]) == 2
    proposed_version, approved_version = body["action"]["versions"]
    assert proposed_version["versionNumber"] == 1
    assert proposed_version["source"] == "proposed"
    assert proposed_version["description"] == proposed_description
    assert proposed_version["costCents"] == 2500
    assert approved_version["versionNumber"] == 2
    assert approved_version["source"] == "approved"
    assert approved_version["description"] == edited_description
    assert approved_version["costCents"] == 3000
    assert "previousAction" not in body

    action = await client.get(f"/v1/actions/{result.action.id}", headers=headers)
    assert action.json()["description"] == edited_description
    assert action.json()["costCents"] == 3000

    events = await _audit_events(database)
    assert [event.action for event in events] == ["approve_action", "edit_action"]
    edit = events[1]
    assert edit.actor_id == dana.id
    assert edit.target_type.value == "action"
    assert edit.target_id == result.action.id
    assert proposed_description in edit.reason
    assert "2500 cents" in edit.reason
    assert edited_description in edit.reason
    assert "3000 cents" in edit.reason
    analytics = [
        record for record in caplog.records if getattr(record, "eventId", None) == "EVT-015"
    ]
    assert len(analytics) == 1


async def test_an_edit_may_change_only_the_amount(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth
) -> None:
    dana, _thread, result = await _pending(database, service)
    headers = await auth(dana.id)

    response = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={"status": "approved", "edits": {"parameters": {"amountCents": 2400}}},
        headers={**headers, "Idempotency-Key": "edit-cost"},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["action"]["description"] == result.action.description
    assert body["action"]["costCents"] == 2400
    assert [version["costCents"] for version in body["action"]["versions"]] == [
        2500,
        2400,
    ]


async def test_an_edit_that_repeats_the_proposed_values_is_refused(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth
) -> None:
    dana, _thread, result = await _pending(database, service)
    headers = await auth(dana.id)

    repeated_both = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={
            "status": "approved",
            "edits": {
                "description": result.action.description,
                "parameters": {"amountCents": 2500},
            },
        },
        headers={**headers, "Idempotency-Key": "repeated-both"},
    )
    repeated_one = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={"status": "approved", "edits": {"parameters": {"amountCents": 2500}}},
        headers={**headers, "Idempotency-Key": "repeated-one"},
    )

    assert repeated_both.status_code == 422
    assert repeated_one.status_code == 422
    listed = await client.get("/v1/approvals", headers=headers)
    assert listed.json()["items"][0]["approval"]["status"] == "pending"
    assert await _audit_events(database) == []


async def test_an_empty_edit_is_refused(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth
) -> None:
    dana, _thread, result = await _pending(database, service)
    headers = await auth(dana.id)

    response = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={"status": "approved", "edits": {}},
        headers={**headers, "Idempotency-Key": "empty-edit"},
    )

    assert response.status_code == 422
    listed = await client.get("/v1/approvals", headers=headers)
    assert listed.json()["items"][0]["approval"]["status"] == "pending"


async def test_a_denied_decision_cannot_carry_edits(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth
) -> None:
    dana, _thread, result = await _pending(database, service)
    headers = await auth(dana.id)

    response = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={"status": "denied", "edits": {"parameters": {"amountCents": 2000}}},
        headers={**headers, "Idempotency-Key": "deny-with-edit"},
    )

    assert response.status_code == 422
    listed = await client.get("/v1/approvals", headers=headers)
    assert listed.json()["items"][0]["approval"]["status"] == "pending"
    assert await _audit_events(database) == []


async def test_an_edit_outside_the_action_schema_is_refused(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth
) -> None:
    dana, _thread, result = await _pending(database, service)
    headers = await auth(dana.id)

    response = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={"status": "approved", "edits": {"parameters": {"amountCents": -1}}},
        headers={**headers, "Idempotency-Key": "negative-cost"},
    )

    assert response.status_code == 422
    listed = await client.get("/v1/approvals", headers=headers)
    assert listed.json()["items"][0]["approval"]["status"] == "pending"


async def test_a_block_after_an_edit_withdraws_without_applying_the_edit(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth
) -> None:
    dana, _thread, result = await _pending(database, service)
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
        json={
            "status": "approved",
            "edits": {
                "description": "Book a cheaper table.",
                "parameters": {"amountCents": 1000},
            },
        },
        headers={**headers, "Idempotency-Key": "block-after-edit"},
    )

    assert response.status_code == 409
    action = await client.get(f"/v1/actions/{result.action.id}", headers=headers)
    body = action.json()
    assert body["status"] == "denied"
    assert body["description"] == result.action.description
    assert body["costCents"] == 2500
    listed = await client.get("/v1/approvals", headers=headers)
    assert listed.json()["items"][0]["approval"]["status"] == "expired"
    assert await _audit_events(database) == []


async def test_policy_re_evaluation_uses_the_edited_spend(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth
) -> None:
    dana, thread, result = await _pending(database, service)
    headers = await auth(dana.id)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.PURCHASES,
        decision=PolicyDecision.ALLOW,
        spend_limit_cents=2000,
        approval_window_minutes=120,
    )

    response = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={"status": "approved", "edits": {"parameters": {"amountCents": 1500}}},
        headers={**headers, "Idempotency-Key": "cheaper-edit"},
    )

    assert response.status_code == 200, response.text
    assert response.json()["action"]["costCents"] == 1500
    assert thread.id == result.action.threadId


async def test_the_idempotency_fingerprint_includes_the_edits(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth
) -> None:
    dana, _thread, result = await _pending(database, service)
    headers = await auth(dana.id)
    idempotent_headers = {**headers, "Idempotency-Key": "same-edit-key"}

    first = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={"status": "approved", "edits": {"parameters": {"amountCents": 2000}}},
        headers=idempotent_headers,
    )
    second = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={"status": "approved", "edits": {"parameters": {"amountCents": 2100}}},
        headers=idempotent_headers,
    )

    assert first.status_code == 200
    assert second.status_code == 409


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
    assert second.json()["approval"]["status"] == "approved"
    assert second.json()["approval"]["note"] == "Booked it."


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
