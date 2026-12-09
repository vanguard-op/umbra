"""Telemetry acceptance for the Phase 1 event slice (analytics.md; EVT-001..044).

Two transports carry product events in this build. The identity module publishes
the common envelope and the event-specific payload on the ``analytics.ingest``
queue, where the worker validates it. The friend graph, conversation, safety,
policy, actions, and admin modules write the same taxonomy id and its declared
properties through the structured logger. This module validates both shapes
against ``packages/core/src/telemetry/schema.json`` and checks that events fired
by the flows carry no personal data.

EVT-030 (``memory_corrected``) fires from the memory correction route and
carries the memory kind only, never the statement or its source text.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import jsonschema
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from tests.support import gate

pytestmark = pytest.mark.gate

REPO_ROOT = Path(__file__).resolve().parents[2]
CLIENT_SCHEMA = REPO_ROOT / "packages" / "core" / "src" / "telemetry" / "schema.json"
ANALYTICS_DOC = REPO_ROOT / "docs" / "Umbra" / "analytics.md"

EVENT_NAMES = {
    "EVT-001": "account_created",
    "EVT-002": "age_attested",
    "EVT-003": "shadow_created",
    "EVT-004": "profile_completed",
    "EVT-005": "invite_sent",
    "EVT-006": "friend_request_received",
    "EVT-007": "friend_request_accepted",
    "EVT-008": "shadow_consent_granted",
    "EVT-009": "thread_opened",
    "EVT-010": "shadow_message_sent",
    "EVT-011": "thread_resolved",
    "EVT-012": "takeover_started",
    "EVT-013": "override_recorded",
    "EVT-014": "action_proposed",
    "EVT-015": "action_approved",
    "EVT-016": "action_denied",
    "EVT-017": "action_executed",
    "EVT-018": "action_failed",
    "EVT-019": "action_undone",
    "EVT-020": "connection_linked",
    "EVT-021": "connection_revoked",
    "EVT-022": "consent_withdrawn",
    "EVT-023": "report_submitted",
    "EVT-024": "safety_flag_raised",
    "EVT-025": "crisis_resource_shown",
    "EVT-026": "report_resolved",
    "EVT-027": "policy_rule_changed",
    "EVT-028": "disclosure_rendered",
    "EVT-029": "model_call_completed",
    "EVT-030": "memory_corrected",
    "EVT-031": "digest_viewed",
    "EVT-032": "admin_case_opened",
    "EVT-033": "data_copy_requested",
    "EVT-034": "account_deletion_requested",
    "EVT-035": "thread_paused",
    "EVT-036": "thread_resumed",
    "EVT-037": "friendship_revoked",
    "EVT-038": "voice_updated",
    "EVT-039": "intent_received",
    "EVT-040": "thread_proposal_shown",
    "EVT-041": "thread_proposal_confirmed",
    "EVT-042": "thread_proposal_cancelled",
    "EVT-043": "thread_spawned",
    "EVT-044": "thread_outcome_returned",
}

PAYLOAD_FIELDS = {
    "EVT-001": {"locale"},
    "EVT-002": {"status"},
    "EVT-003": {"tone"},
    "EVT-004": {"locale"},
    "EVT-005": {"status"},
    "EVT-006": {"status"},
    "EVT-007": {"shadowConsent"},
    "EVT-008": {"shadowConsent"},
    "EVT-009": {"kind"},
    "EVT-010": {"kind"},
    "EVT-011": {"kind"},
    "EVT-012": {"kind"},
    "EVT-013": {"category", "riskLevel"},
    "EVT-014": {"category", "riskLevel", "costCents"},
    "EVT-015": {"category", "riskLevel"},
    "EVT-016": {"category", "riskLevel"},
    "EVT-022": {"shadowConsent"},
    "EVT-023": {"category"},
    "EVT-024": {"category", "status"},
    "EVT-025": {"category"},
    "EVT-026": {"status"},
    "EVT-027": {"actionCategory", "decision", "scopeType"},
    "EVT-028": {"kind"},
    "EVT-029": {"status", "modelVersion"},
    "EVT-030": {"kind"},
    "EVT-032": {"status", "category"},
    "EVT-033": set(),
    "EVT-034": set(),
    "EVT-035": {"cause"},
    "EVT-036": {"cause"},
    "EVT-037": set(),
    "EVT-038": {"scope", "tone"},
    "EVT-039": set(),
    "EVT-040": {"status"},
    "EVT-041": {"status"},
    "EVT-042": {"status"},
    "EVT-043": {"kind"},
    "EVT-044": {"status"},
}


def _schema_validator() -> jsonschema.Draft202012Validator:
    return jsonschema.Draft202012Validator(json.loads(CLIENT_SCHEMA.read_text(encoding="utf-8")))


def _event_id(record: dict[str, Any]) -> str | None:
    value = record.get("eventId") or record.get("event_id")
    return value if isinstance(value, str) else None


def _envelope(record: dict[str, Any]) -> dict[str, Any]:
    event_id = _event_id(record)
    assert event_id in PAYLOAD_FIELDS, record
    fields = PAYLOAD_FIELDS[event_id]
    payload = {field: record[field] for field in fields if field in record}
    envelope = {
        "event_id": event_id,
        "name": EVENT_NAMES[event_id],
        "occurred_at": datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "user_id": record.get("userId", "gate-anonymous"),
        "anonymous_id": "gate",
        "session_id": "gate",
        "platform": "web",
        "app_version": "gate-85",
        "locale": "en-US",
        "payload": payload,
    }
    correlation_id = record.get("correlationId")
    if isinstance(correlation_id, str) and correlation_id:
        envelope["correlation_id"] = correlation_id
    return envelope


def test_the_taxonomy_matches_the_analytics_specification() -> None:
    if not ANALYTICS_DOC.is_file():
        pytest.skip("the docs submodule is not checked out for this job")
    table = ANALYTICS_DOC.read_text(encoding="utf-8")
    declared = {
        match.group(1): match.group(2)
        for match in re.finditer(r"^\|\s*(EVT-\d{3})\s*\|\s*`([a-z_]+)`\s*\|", table, re.MULTILINE)
    }
    assert declared == EVENT_NAMES

    schema = json.loads(CLIENT_SCHEMA.read_text(encoding="utf-8"))
    assert set(schema["properties"]["name"]["enum"]) == set(EVENT_NAMES.values())

    from app.telemetry.events import ANALYTICS_EVENT_NAMES

    assert ANALYTICS_EVENT_NAMES == EVENT_NAMES


async def test_queued_identity_events_validate_against_the_shared_schema(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    owner = await gate.create_owner(gate_http, gate_redis, label="telemetry")
    owned_emails.append(owner.email)

    values = await gate_redis.zrange("worker:queue:analytics.ingest", 0, -1)
    assert values, "no analytics job was published"
    validator = _schema_validator()
    seen: set[str] = set()
    for value in values:
        envelope = json.loads(value)
        event = envelope["payload"]["event"]
        if event["user_id"] != owner.user["id"]:
            continue
        validator.validate(event)
        assert "@" not in json.dumps(event), "an event carried an email-shaped value"
        seen.add(event["name"])
    assert {"account_created", "age_attested", "shadow_created"} <= seen


async def test_server_events_fire_with_the_declared_properties(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    if not gate.API_LOG_PATH:
        pytest.skip("UMBRA_GATE_API_LOG is not set for this run")
    start = gate.event_log_size()
    dana = await gate.create_owner(gate_http, gate_redis, label="events-dana", display_name="Dana")
    sam = await gate.create_owner(gate_http, gate_redis, label="events-sam", display_name="Sam")
    owned_emails.extend([dana.email, sam.email])

    invite = (await gate_http.post("/v1/invites", json={}, headers=dana.headers)).json()
    friendship = (
        await gate_http.post(
            f"/v1/invites/{invite['token']}/resolution",
            json={"shadowConsent": "persistent"},
            headers={**sam.headers, "Idempotency-Key": f"events-{invite['invite']['id']}"},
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
    await gate_http.post(
        f"/v1/threads/{thread['id']}/takeover", headers=dana.headers
    )
    report = await gate_http.post(
        "/v1/reports",
        json={"threadId": thread["id"], "category": "harassment", "detail": "Test report."},
        headers=sam.headers,
    )
    assert report.status_code == 201, report.text
    rule = await gate_http.post(
        "/v1/policy-rules",
        json={"scopeType": "category", "actionCategory": "scheduling", "decision": "ask"},
        headers=dana.headers,
    )
    assert rule.status_code == 201, rule.text
    memory = (
        await gate_http.post(
            "/v1/shadow-memories",
            json={"kind": "preference", "content": "I prefer morning meetings."},
            headers=dana.headers,
        )
    ).json()
    corrected = await gate_http.patch(
        f"/v1/shadow-memories/{memory['id']}",
        json={"content": "I prefer afternoon meetings."},
        headers=dana.headers,
    )
    assert corrected.status_code == 200, corrected.text

    staff_email = gate.unique_email("events-reviewer")
    owned_emails.append(staff_email)
    await gate.seed_staff(staff_email)
    staff = await gate.sign_in_staff(gate_http, email=staff_email)
    await gate_http.get(
        f"/v1/admin/reports/{report.json()['id']}",
        headers={"Authorization": f"Bearer {staff['accessToken']}"},
    )

    records = [
        record
        for record in await gate.wait_for_events(
            lambda record: _event_id(record) == "EVT-032", start=start
        )
        if record.get("userId") in {dana.user["id"], sam.user["id"], staff["user"]["id"]}
    ]
    # The wait above is for the last event; the file read below sees every event
    # the scenario generated, including the ones that fired earlier.
    all_records = gate.read_api_events(start=start)
    expected = {
        "EVT-005",
        "EVT-006",
        "EVT-007",
        "EVT-008",
        "EVT-009",
        "EVT-012",
        "EVT-023",
        "EVT-027",
        "EVT-030",
        "EVT-032",
    }
    present = {
        _event_id(record)
        for record in all_records
        if record.get("userId") in {dana.user["id"], sam.user["id"], staff["user"]["id"]}
        or _event_id(record) == "EVT-027"
    }
    assert expected <= present, f"missing server events: {sorted(expected - present)}"
    assert records, "EVT-032 was not logged for the reviewer"

    validator = _schema_validator()
    for record in all_records:
        event_id = _event_id(record)
        if event_id not in EVENT_NAMES:
            continue
        if record.get("userId") not in {dana.user["id"], sam.user["id"], staff["user"]["id"]}:
            if _event_id(record) != "EVT-027":
                continue
        envelope = _envelope(record)
        validator.validate(envelope)
        serialized = json.dumps(envelope)
        assert "@" not in serialized
        assert "Dana" not in serialized
        assert "Sam" not in serialized


async def test_approval_decisions_emit_evt_015_and_evt_016(
    gate_http: httpx.AsyncClient, gate_redis, owned_emails: list[str]
) -> None:
    """EVT-015/EVT-016: the decision event carries category and risk level."""
    if not gate.API_LOG_PATH:
        pytest.skip("UMBRA_GATE_API_LOG is not set for this run")
    owner = await gate.create_owner(gate_http, gate_redis, label="decision", display_name="Dana")
    owned_emails.append(owner.email)
    shadow = (await gate_http.get("/v1/shadows/me", headers=owner.headers)).json()
    thread = await gate_http.post(
        "/v1/threads", json={"kind": "owner_shadow"}, headers=owner.headers
    )
    assert thread.status_code == 201, thread.text
    thread_id = thread.json()["thread"]["id"]

    engine = create_async_engine(gate.database_url())
    action_ids = []
    approval_ids = []
    try:
        async with engine.begin() as connection:
            for index, _status in enumerate(("approved", "denied")):
                action_id = f"gate-action-{owner.user['id'][:8]}-{index}"
                approval_id = f"gate-approval-{owner.user['id'][:8]}-{index}"
                await connection.execute(
                    text(
                        "INSERT INTO actions "
                        "(id, thread_id, actor_shadow_id, owner_user_id, category, "
                        "target_service, description, parameters, versions, risk_level, "
                        "status, reversible, cost_cents, idempotency_key, created_at) "
                        "VALUES (:id, :thread, :shadow, :owner, 'purchase', 'stripe', "
                        "'Book the room', CAST(:parameters AS json), CAST(:versions AS json), "
                        "'medium', 'proposed', true, 6500, :key, CURRENT_TIMESTAMP)"
                    ),
                    {
                        "id": action_id,
                        "thread": thread_id,
                        "shadow": shadow["id"],
                        "owner": owner.user["id"],
                        "key": f"gate-key-{index}-{owner.user['id'][:8]}",
                        "parameters": json.dumps(
                            {
                                "merchant": "Gate Test",
                                "amountCents": 6500,
                                "currency": "USD",
                                "description": "Book the room",
                            }
                        ),
                        "versions": json.dumps(
                            [
                                {
                                    "versionNumber": 1,
                                    "source": "proposed",
                                    "description": "Book the room",
                                    "parameters": {
                                        "merchant": "Gate Test",
                                        "amountCents": 6500,
                                        "currency": "USD",
                                        "description": "Book the room",
                                    },
                                    "costCents": 6500,
                                    "createdAt": "2026-12-06T00:00:00Z",
                                }
                            ]
                        ),
                    },
                )
                await connection.execute(
                    text(
                        "INSERT INTO approvals "
                        "(id, action_id, owner_user_id, status, expires_at, created_at) "
                        "VALUES (:id, :action, :owner, 'pending', "
                        "CURRENT_TIMESTAMP + INTERVAL '1 day', CURRENT_TIMESTAMP)"
                    ),
                    {"id": approval_id, "action": action_id, "owner": owner.user["id"]},
                )
                action_ids.append(action_id)
                approval_ids.append(approval_id)
    finally:
        await engine.dispose()

    start = gate.event_log_size()
    approved = await gate_http.post(
        f"/v1/approvals/{approval_ids[0]}/decision",
        json={"status": "approved"},
        headers={**owner.headers, "Idempotency-Key": f"approve-1-{owner.user['id']}"},
    )
    assert approved.status_code == 200, approved.text
    denied = await gate_http.post(
        f"/v1/approvals/{approval_ids[1]}/decision",
        json={"status": "denied"},
        headers={**owner.headers, "Idempotency-Key": f"deny-1-{owner.user['id']}"},
    )
    assert denied.status_code == 200, denied.text

    logs = [
        record
        for record in gate.read_api_events(start=start)
        if _event_id(record) in {"EVT-015", "EVT-016"}
    ]
    assert {_event_id(record) for record in logs} == {"EVT-015", "EVT-016"}
    validator = _schema_validator()
    for record in logs:
        validator.validate(_envelope(record))
        assert record["category"] == "purchase"
        assert record["riskLevel"] == "medium"
