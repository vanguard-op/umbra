"""Action parameters, approval binding, and connection projection (FEAT-006..FEAT-008, FEAT-010).

Every scenario runs through the booted gateway's own routes. A purchase plan is
seeded because the action proposal path belongs to the Shadow Runtime; the
approval, binding, execution refusal, action log, and connection routes are the
product's real code.
"""

from __future__ import annotations

import uuid

import httpx
import pytest
from conftest import (
    create_owner_thread,
    gate,
    seed_action,
    seed_approval,
    seed_grant,
    stub_grants,
)
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

pytestmark = pytest.mark.phase2_gate


def _purchase_parameters(amount: int = 6500) -> dict[str, object]:
    return {"merchant": "The Ivy", "amountCents": amount, "currency": "USD"}


async def _decide(
    http: httpx.AsyncClient,
    owner: gate.Owner,
    approval_id: str,
    payload: dict[str, object],
) -> httpx.Response:
    return await http.post(
        f"/v1/approvals/{approval_id}/decision",
        json=payload,
        headers={**owner.headers, "Idempotency-Key": f"gate-{uuid.uuid4().hex}"},
    )


async def test_an_approved_edit_appends_the_approved_version(
    stack_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    owner, shadow, thread_id = await create_owner_thread(
        stack_http, gate_redis, label="edit", display_name="Dana"
    )
    owned_emails.append(owner.email)
    action_id = await seed_action(
        owner=owner,
        shadow_id=shadow["id"],
        thread_id=thread_id,
        parameters=_purchase_parameters(6500),
    )
    approval_id = await seed_approval(owner=owner, action_id=action_id)

    response = await _decide(
        stack_http,
        owner,
        approval_id,
        {"status": "approved", "edits": {"parameters": {"amountCents": 6750}}},
    )
    assert response.status_code == 200, response.text
    decision = response.json()
    action = decision["action"]
    assert decision["approval"]["status"] == "approved"
    assert action["status"] == "approved"
    assert action["parameters"]["amountCents"] == 6750
    assert action["costCents"] == 6750
    assert [version["source"] for version in action["versions"]] == [
        "proposed",
        "approved",
    ]
    assert action["versions"][0]["parameters"]["amountCents"] == 6500
    assert action["versions"][1]["parameters"]["amountCents"] == 6750

    detail = await stack_http.get(f"/v1/actions/{action_id}", headers=owner.headers)
    assert detail.status_code == 200, detail.text
    assert len(detail.json()["versions"]) == 2

    page = await stack_http.get(
        "/v1/actions", params={"limit": 100}, headers=owner.headers
    )
    assert page.status_code == 200, page.text
    listed = {item["id"]: item for item in page.json()["items"]}
    assert listed[action_id]["versions"][-1]["source"] == "approved"


async def test_a_plan_changed_after_approval_executes_nothing(
    stack_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    owner, shadow, thread_id = await create_owner_thread(
        stack_http, gate_redis, label="binding", display_name="Dana"
    )
    owned_emails.append(owner.email)
    action_id = await seed_action(
        owner=owner,
        shadow_id=shadow["id"],
        thread_id=thread_id,
        parameters=_purchase_parameters(6500),
    )
    approval_id = await seed_approval(owner=owner, action_id=action_id)
    approved = await _decide(stack_http, owner, approval_id, {"status": "approved"})
    assert approved.status_code == 200, approved.text

    engine = create_async_engine(gate.database_url())
    try:
        async with engine.begin() as connection:
            await connection.execute(
                text(
                    "UPDATE actions SET cost_cents = 2999, "
                    "parameters = CAST(:parameters AS json) WHERE id = :id"
                ),
                {
                    "id": action_id,
                    "parameters": '{"merchant":"The Ivy","amountCents":2999,"currency":"USD"}',
                },
            )
    finally:
        await engine.dispose()

    refused = await stack_http.post(
        f"/v1/actions/{action_id}/execution",
        headers={**owner.headers, "Idempotency-Key": f"gate-{uuid.uuid4().hex}"},
    )
    assert refused.status_code == 409, refused.text
    assert "changed" in refused.json()["detail"].lower()

    detail = await stack_http.get(f"/v1/actions/{action_id}", headers=owner.headers)
    assert detail.json()["status"] == "approved"


async def test_the_first_decision_wins(
    stack_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    owner, shadow, thread_id = await create_owner_thread(
        stack_http, gate_redis, label="single-use", display_name="Dana"
    )
    owned_emails.append(owner.email)
    action_id = await seed_action(
        owner=owner,
        shadow_id=shadow["id"],
        thread_id=thread_id,
        parameters=_purchase_parameters(),
    )
    approval_id = await seed_approval(owner=owner, action_id=action_id)

    first = await _decide(stack_http, owner, approval_id, {"status": "approved"})
    assert first.status_code == 200, first.text
    second = await _decide(stack_http, owner, approval_id, {"status": "denied"})
    assert second.status_code == 200, second.text
    assert second.json()["approval"]["status"] == "approved"
    assert second.json()["action"]["status"] == "approved"


async def test_an_expired_approval_is_refused(
    stack_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    from datetime import timedelta

    owner, shadow, thread_id = await create_owner_thread(
        stack_http, gate_redis, label="expired", display_name="Dana"
    )
    owned_emails.append(owner.email)
    action_id = await seed_action(
        owner=owner,
        shadow_id=shadow["id"],
        thread_id=thread_id,
        parameters=_purchase_parameters(),
    )
    approval_id = await seed_approval(
        owner=owner, action_id=action_id, expires_in=timedelta(minutes=-1)
    )

    response = await _decide(stack_http, owner, approval_id, {"status": "approved"})
    assert response.status_code == 409, response.text
    assert "expired" in response.json()["detail"].lower()


@pytest.mark.parametrize(
    "edits",
    [
        {"parameters": {"title": "Not a purchase field"}},
        {"parameters": {}},
        None,
    ],
)
async def test_an_invalid_edit_is_refused_and_the_approval_stays_pending(
    stack_http: httpx.AsyncClient,
    gate_redis,
    owned_emails: list[str],
    edits: dict[str, object] | None,
) -> None:
    owner, shadow, thread_id = await create_owner_thread(
        stack_http, gate_redis, label="edit-invalid", display_name="Dana"
    )
    owned_emails.append(owner.email)
    action_id = await seed_action(
        owner=owner,
        shadow_id=shadow["id"],
        thread_id=thread_id,
        parameters=_purchase_parameters(),
    )
    approval_id = await seed_approval(owner=owner, action_id=action_id)

    payload: dict[str, object] = {"status": "approved"}
    if edits is not None:
        payload["edits"] = edits
    else:
        payload["edits"] = {"parameters": {"amountCents": 6500}}

    response = await _decide(stack_http, owner, approval_id, payload)
    assert response.status_code == 422, response.text

    pending = await stack_http.get(
        "/v1/approvals",
        params={"status": "pending", "actionId": action_id},
        headers=owner.headers,
    )
    assert pending.status_code == 200, pending.text
    assert [item["approval"]["id"] for item in pending.json()["items"]] == [approval_id]


async def test_failure_reason_is_present_only_on_a_failed_action(
    stack_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    owner, shadow, thread_id = await create_owner_thread(
        stack_http, gate_redis, label="reason", display_name="Dana"
    )
    owned_emails.append(owner.email)
    failed = await seed_action(
        owner=owner,
        shadow_id=shadow["id"],
        thread_id=thread_id,
        status="failed",
        failure_reason="The payment was declined, so nothing was charged.",
        parameters=_purchase_parameters(),
    )
    executed = await seed_action(
        owner=owner,
        shadow_id=shadow["id"],
        thread_id=thread_id,
        status="executed",
        reversible=False,
        parameters=_purchase_parameters(),
    )

    failed_body = (
        await stack_http.get(f"/v1/actions/{failed}", headers=owner.headers)
    ).json()
    assert failed_body["failureReason"] == (
        "The payment was declined, so nothing was charged."
    )
    executed_body = (
        await stack_http.get(f"/v1/actions/{executed}", headers=owner.headers)
    ).json()
    assert "failureReason" not in executed_body


async def test_the_failed_filter_returns_failed_and_cancelled_only(
    stack_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    owner, shadow, thread_id = await create_owner_thread(
        stack_http, gate_redis, label="filter", display_name="Dana"
    )
    owned_emails.append(owner.email)
    failed = await seed_action(
        owner=owner, shadow_id=shadow["id"], thread_id=thread_id, status="failed",
        failure_reason="The connected service rejected the action, so nothing changed.",
        parameters=_purchase_parameters(),
    )
    cancelled = await seed_action(
        owner=owner, shadow_id=shadow["id"], thread_id=thread_id, status="cancelled",
        parameters=_purchase_parameters(),
    )
    executed = await seed_action(
        owner=owner, shadow_id=shadow["id"], thread_id=thread_id, status="executed",
        parameters=_purchase_parameters(),
    )

    response = await stack_http.get(
        "/v1/actions",
        params=[("status", "failed"), ("status", "cancelled"), ("limit", "100")],
        headers=owner.headers,
    )
    assert response.status_code == 200, response.text
    returned = {item["id"]: item["status"] for item in response.json()["items"]}
    assert returned.get(failed) == "failed"
    assert returned.get(cancelled) == "cancelled"
    assert executed not in returned


async def test_stripe_consent_can_start(
    live_stack, stack_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    """C-001 revision 10 / FEAT-006: Stripe is a provider a client can connect."""
    owner, _, _ = await create_owner_thread(
        stack_http, gate_redis, label="stripe-consent", display_name="Dana"
    )
    owned_emails.append(owner.email)
    response = await stack_http.post(
        "/v1/connections/authorizations",
        json={"provider": "stripe"},
        headers=owner.headers,
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["authorizationUrl"].startswith("https://")
    assert "expiresAt" in body


async def test_connections_never_return_the_vault_reference_and_revoke_clears_it(
    live_stack, stack_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    owner, _, _ = await create_owner_thread(
        stack_http, gate_redis, label="connections", display_name="Dana"
    )
    owned_emails.append(owner.email)
    connection_id = seed_grant(live_stack, owner_id=owner.user["id"])

    listed = await stack_http.get("/v1/connections", headers=owner.headers)
    assert listed.status_code == 200, listed.text
    items = {item["id"]: item for item in listed.json()["items"]}
    assert connection_id in items
    connection = items[connection_id]
    assert connection["provider"] == "stripe"
    assert connection["status"] == "active"
    assert "tokenRef" not in connection
    assert connection["scopes"].split() == [
        "stripe.payment_method.read",
        "stripe.charge",
        "stripe.refund",
    ]

    revoked = await stack_http.delete(
        f"/v1/connections/{connection_id}", headers=owner.headers
    )
    assert revoked.status_code == 204, revoked.text
    grants = {grant["id"]: grant for grant in stub_grants(live_stack)}
    assert grants[connection_id]["status"] == "revoked"
    assert grants[connection_id]["revokedAt"]

    repeated = await stack_http.delete(
        f"/v1/connections/{connection_id}", headers=owner.headers
    )
    assert repeated.status_code == 204, repeated.text


async def test_a_connection_belongs_to_one_owner(
    live_stack, stack_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    first = await gate.create_owner(stack_http, gate_redis, label="owner-a")
    second = await gate.create_owner(stack_http, gate_redis, label="owner-b")
    owned_emails.extend([first.email, second.email])
    connection_id = seed_grant(live_stack, owner_id=second.user["id"])

    listed = await stack_http.get("/v1/connections", headers=first.headers)
    assert listed.status_code == 200, listed.text
    assert connection_id not in {item["id"] for item in listed.json()["items"]}

    refused = await stack_http.delete(
        f"/v1/connections/{connection_id}", headers=first.headers
    )
    assert refused.status_code == 404, refused.text
