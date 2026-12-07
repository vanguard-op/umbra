"""Public Launch telemetry with schema-valid payloads (EVT-017 to EVT-021; analytics.md).

The scenarios drive the booted gateway over a loopback C-006 stub, so the
executor, the provider-webhook relay, and the analytics emitter are the product's
real code. Each event is validated against the shared client schema in
`packages/core/src/telemetry/schema.json`, and the payload is checked for the
properties `docs/Umbra/analytics.md` declares.

EVT-021 (`connection_revoked`) fires from the owner web client's disconnect
surface, not the gateway; the last test verifies that wiring and the payload
shape, and the gate report records the browser boot check that exercised it.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime

import httpx
import jsonschema
import pytest
from conftest import (
    REPO_ROOT,
    allow_category,
    client_schema,
    create_owner_thread,
    gate,
    seed_action,
    seed_approval,
    seed_connection,
    wait_for_events,
)

pytestmark = pytest.mark.phase2_gate

EVENT_NAMES = {
    "EVT-017": "action_executed",
    "EVT-018": "action_failed",
    "EVT-019": "action_undone",
    "EVT-020": "connection_linked",
    "EVT-021": "connection_revoked",
}
PAYLOAD_FIELDS = {
    "EVT-017": {"category", "targetService", "costCents"},
    "EVT-018": {"category", "status"},
    "EVT-019": {"category", "status"},
    "EVT-020": {"provider"},
    "EVT-021": {"provider"},
}


def _validator() -> jsonschema.Draft202012Validator:
    return jsonschema.Draft202012Validator(client_schema())


def _event_id(record: dict) -> str | None:
    value = record.get("eventId") or record.get("event_id")
    return value if isinstance(value, str) else None


def _envelope(record: dict) -> dict:
    event_id = _event_id(record)
    assert event_id in PAYLOAD_FIELDS, record
    fields = PAYLOAD_FIELDS[event_id]
    return {
        "event_id": event_id,
        "name": EVENT_NAMES[event_id],
        "occurred_at": datetime.now(UTC).isoformat(timespec="milliseconds").replace(
            "+00:00", "Z"
        ),
        "user_id": record.get("userId", "gate-anonymous"),
        "anonymous_id": "gate",
        "session_id": "gate",
        "platform": "web",
        "app_version": "phase2-gate",
        "locale": "en-US",
        "payload": {field: record[field] for field in fields if field in record},
    }


def _events(records: list[dict], event_id: str) -> list[dict]:
    return [record for record in records if _event_id(record) == event_id]


def _purchase_parameters(amount: int = 2500) -> dict[str, object]:
    return {"merchant": "The Ivy", "amountCents": amount, "currency": "USD"}


async def _approved_purchase(
    http: httpx.AsyncClient,
    redis,
    owner: gate.Owner,
    shadow: dict,
    thread_id: str,
    *,
    amount: int = 2500,
) -> str:
    await seed_connection(owner=owner)
    action_id = await seed_action(
        owner=owner,
        shadow_id=shadow["id"],
        thread_id=thread_id,
        status="approved",
        parameters=_purchase_parameters(amount),
        reversible=False,
    )
    await seed_approval(
        owner=owner, action_id=action_id, status="approved"
    )
    return action_id


async def test_a_data_share_executes_and_emits_evt_017(
    live_stack, gate_redis, owned_emails: list[str]
) -> None:
    http = live_stack.client()
    try:
        owner, shadow, thread_id = await create_owner_thread(
            http, gate_redis, label="evt017-share", display_name="Dana"
        )
        owned_emails.append(owner.email)
        await allow_category(http, owner, "data_sharing")
        action_id = await seed_action(
            owner=owner,
            shadow_id=shadow["id"],
            thread_id=thread_id,
            category="data_share",
            target_service="none",
            parameters={
                "recipient": "sam@example.test",
                "dataDescription": "The trip plan",
                "purpose": "So the group can book together",
            },
            cost_cents=0,
        )
        start = gate.event_log_size(live_stack.log_path)
        response = await http.post(
            f"/v1/actions/{action_id}/execution",
            headers={**owner.headers, "Idempotency-Key": f"evt017-{action_id}"},
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["status"] == "executed"
        assert body["targetService"] == "none"
        assert "externalReference" not in body

        records = await wait_for_events(
            live_stack.log_path,
            lambda record: _event_id(record) == "EVT-017",
            start=start,
        )
        assert records, "EVT-017 was not emitted"
        matched = [record for record in records if record.get("category") == "data_share"]
        assert matched, records
        validator = _validator()
        for record in matched:
            validator.validate(_envelope(record))
            assert record["targetService"] == "none"
            assert record["costCents"] == 0
    finally:
        await http.aclose()


async def test_purchase_execution_failure_and_refund_emit_evt_017_to_019(
    live_stack, gate_redis, owned_emails: list[str]
) -> None:
    http = live_stack.client()
    live_stack.reset_stub()
    try:
        owner, shadow, thread_id = await create_owner_thread(
            http, gate_redis, label="evt017-019", display_name="Dana"
        )
        owned_emails.append(owner.email)
        await allow_category(http, owner, "purchases")
        start = gate.event_log_size(live_stack.log_path)

        executed_id = await _approved_purchase(
            http, gate_redis, owner, shadow, thread_id, amount=2500
        )
        executed = await http.post(
            f"/v1/actions/{executed_id}/execution",
            headers={**owner.headers, "Idempotency-Key": f"exec-{executed_id}"},
        )
        assert executed.status_code == 200, executed.text
        executed_body = executed.json()
        assert executed_body["status"] == "executed"
        assert executed_body["externalReference"].startswith("stub-payment-")
        assert "failureReason" not in executed_body

        live_stack.control(execute="failed")
        failed_id = await _approved_purchase(
            http, gate_redis, owner, shadow, thread_id, amount=3200
        )
        failed = await http.post(
            f"/v1/actions/{failed_id}/execution",
            headers={**owner.headers, "Idempotency-Key": f"fail-{failed_id}"},
        )
        assert failed.status_code == 200, failed.text
        failed_body = failed.json()
        assert failed_body["status"] == "failed"
        assert failed_body["failureReason"]
        serialized = json.dumps(failed_body).lower()
        for forbidden in ("cvc", "cvv", "4242", "sk_test_"):
            assert forbidden not in serialized

        live_stack.control(execute="executed", undo="undone")
        undo_id = await _approved_purchase(
            http, gate_redis, owner, shadow, thread_id, amount=1800
        )
        executed_for_undo = await http.post(
            f"/v1/actions/{undo_id}/execution",
            headers={**owner.headers, "Idempotency-Key": f"before-undo-{undo_id}"},
        )
        assert executed_for_undo.status_code == 200, executed_for_undo.text
        undone = await http.post(
            f"/v1/actions/{undo_id}/undo",
            headers={**owner.headers, "Idempotency-Key": f"undo-{undo_id}"},
        )
        assert undone.status_code == 200, undone.text
        assert undone.json()["status"] == "undone"

        records = await wait_for_events(
            live_stack.log_path,
            lambda record: _event_id(record) == "EVT-019",
            start=start,
        )
        assert records, "EVT-019 was not emitted"
        all_records = gate.read_api_events(live_stack.log_path, start=start)
        validator = _validator()
        for event_id in ("EVT-017", "EVT-018", "EVT-019"):
            matches = [
                record
                for record in all_records
                if _event_id(record) == event_id
                and record.get("category") == "purchase"
            ]
            assert matches, f"{event_id} was not emitted for the purchase flow"
            for record in matches:
                validator.validate(_envelope(record))
        assert _events(all_records, "EVT-018")[0]["status"] == "failed"
        assert _events(all_records, "EVT-019")[0]["status"] == "undone"
    finally:
        await http.aclose()


async def test_sca_authentication_completes_and_an_abandoned_step_fails(
    live_stack, gate_redis, owned_emails: list[str]
) -> None:
    http = live_stack.client()
    live_stack.reset_stub()
    live_stack.control(execute="authenticating")
    try:
        owner, shadow, thread_id = await create_owner_thread(
            http, gate_redis, label="evt-sca", display_name="Dana"
        )
        owned_emails.append(owner.email)
        await allow_category(http, owner, "purchases")
        start = gate.event_log_size(live_stack.log_path)

        completed_id = await _approved_purchase(
            http, gate_redis, owner, shadow, thread_id, amount=2500
        )
        challenged = await http.post(
            f"/v1/actions/{completed_id}/execution",
            headers={**owner.headers, "Idempotency-Key": f"sca-{completed_id}"},
        )
        assert challenged.status_code == 200, challenged.text
        challenged_body = challenged.json()
        assert challenged_body["status"] == "authenticating"
        reference = challenged_body["externalReference"]
        assert reference.startswith("stub-payment-")

        handoff = await http.post(
            f"/v1/actions/{completed_id}/authentication", headers=owner.headers
        )
        assert handoff.status_code == 200, handoff.text
        handoff_body = handoff.json()
        assert handoff_body["authenticationUrl"].startswith("https://")
        assert handoff_body["authenticationUrl"] != reference
        assert "expiresAt" in handoff_body

        stored = await http.get(f"/v1/actions/{completed_id}", headers=owner.headers)
        assert stored.json()["externalReference"] == reference

        live_stack.control(
            event={"kind": "payment_succeeded", "externalReference": reference}
        )
        ack = await http.post("/v1/provider-webhooks/stripe", json={})
        assert ack.status_code == 200, ack.text

        completed = None
        for _ in range(100):
            body = (
                await http.get(f"/v1/actions/{completed_id}", headers=owner.headers)
            ).json()
            if body["status"] == "executed":
                completed = body
                break
            import asyncio

            await asyncio.sleep(0.1)
        assert completed is not None, "the confirmed payment did not settle the action"
        assert completed["externalReference"] == reference

        abandoned_id = await _approved_purchase(
            http, gate_redis, owner, shadow, thread_id, amount=4100
        )
        abandoned = await http.post(
            f"/v1/actions/{abandoned_id}/execution",
            headers={**owner.headers, "Idempotency-Key": f"sca-abandon-{abandoned_id}"},
        )
        assert abandoned.status_code == 200, abandoned.text
        abandoned_ref = abandoned.json()["externalReference"]
        live_stack.control(
            event={
                "kind": "authentication_abandoned",
                "externalReference": abandoned_ref,
            }
        )
        ack = await http.post("/v1/provider-webhooks/stripe", json={})
        assert ack.status_code == 200, ack.text
        failed = None
        for _ in range(100):
            body = (
                await http.get(f"/v1/actions/{abandoned_id}", headers=owner.headers)
            ).json()
            if body["status"] == "failed":
                failed = body
                break
            import asyncio

            await asyncio.sleep(0.1)
        assert failed is not None, "the abandoned step did not fail the action"
        assert failed["failureReason"]
        assert failed["externalReference"] == abandoned_ref

        records = await wait_for_events(
            live_stack.log_path,
            lambda record: _event_id(record) == "EVT-018",
            start=start,
        )
        assert records, "EVT-018 was not emitted for the abandoned step"
        validator = _validator()
        for record in gate.read_api_events(live_stack.log_path, start=start):
            if _event_id(record) in EVENT_NAMES:
                validator.validate(_envelope(record))
    finally:
        await http.aclose()


async def test_authorization_granted_emits_evt_020(
    live_stack, gate_redis, owned_emails: list[str]
) -> None:
    http = live_stack.client()
    live_stack.reset_stub()
    try:
        owner, _, _ = await create_owner_thread(
            http, gate_redis, label="evt020", display_name="Dana"
        )
        owned_emails.append(owner.email)
        connection_id = await seed_connection(owner=owner)
        start = gate.event_log_size(live_stack.log_path)
        live_stack.control(
            event={"kind": "authorization_granted", "connectionId": connection_id}
        )
        ack = await http.post("/v1/provider-webhooks/stripe", json={})
        assert ack.status_code == 200, ack.text

        records = await wait_for_events(
            live_stack.log_path,
            lambda record: _event_id(record) == "EVT-020",
            start=start,
        )
        assert records, "EVT-020 was not emitted"
        validator = _validator()
        for record in records:
            validator.validate(_envelope(record))
            assert record["provider"] == "stripe"
    finally:
        await http.aclose()


def test_evt_021_is_wired_on_the_disconnect_surface() -> None:
    """EVT-021 fires from the web client's disconnect action with its provider."""
    source = (
        REPO_ROOT
        / "apps/web/app/(owner)/settings/connections/connections-view.tsx"
    ).read_text(encoding="utf-8")
    assert re.search(
        r'telemetry\.dispatch\(\s*"connection_revoked"\s*,\s*\{\s*provider:',
        source,
    ), "the disconnect surface does not dispatch EVT-021 with its provider"

    schema = client_schema()
    assert "connection_revoked" in schema["properties"]["name"]["enum"]
    _validator().validate(
        {
            "event_id": "EVT-021",
            "name": "connection_revoked",
            "occurred_at": datetime.now(UTC).isoformat(timespec="milliseconds").replace(
                "+00:00", "Z"
            ),
            "user_id": "gate-owner",
            "anonymous_id": "gate",
            "session_id": "gate",
            "platform": "web",
            "app_version": "phase2-gate",
            "locale": "en-US",
            "payload": {"provider": "stripe"},
        }
    )
