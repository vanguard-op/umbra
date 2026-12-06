"""C-006 routes through FastAPI's test client (no live provider)."""

from __future__ import annotations

from datetime import UTC, datetime

from conftest import signed_webhook, state_from_url

CALLBACK = "http://localhost:3000/settings/connections"


def _start(harness, provider: str = "google", owner: str = "owner-1"):
    return harness.client.post(
        "/internal/v1/connections/authorizations",
        json={
            "ownerUserId": owner,
            "provider": provider,
            "callbackUrl": CALLBACK,
        },
    )


def _connect(harness, provider: str = "google", owner: str = "owner-1"):
    started = _start(harness, provider=provider, owner=owner)
    assert started.status_code == 201, started.text
    state = state_from_url(started.json()["authorizationUrl"])
    completed = harness.client.post(
        "/internal/v1/connections/oauth/callbacks",
        json={"state": state, "code": "authorization-code"},
    )
    assert completed.status_code == 200, completed.text
    return completed.json()


def test_authorization_start_returns_the_signed_handoff(harness):
    response = harness.client.post(
        "/internal/v1/connections/authorizations",
        headers={"X-Correlation-Id": "correlation-123"},
        json={
            "ownerUserId": "owner-1",
            "provider": "google",
            "callbackUrl": CALLBACK,
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["authorizationUrl"].startswith("https://provider.example/authorize?")
    assert body["expiresAt"]
    assert "access" not in body
    assert response.headers["X-Correlation-Id"] == "correlation-123"


def test_callback_returns_connection_metadata_without_a_token_reference(harness):
    body = _connect(harness)

    assert body["outcome"] == "connected"
    assert body["connection"]["status"] == "active"
    assert "tokenRef" not in body["connection"]
    assert "vault-ref" not in str(body)
    assert body["redirectUrl"].startswith(CALLBACK)
    assert "outcome=connected" in body["redirectUrl"]


def test_denied_consent_returns_denied_and_creates_no_grant(harness):
    started = _start(harness)
    state = state_from_url(started.json()["authorizationUrl"])

    response = harness.client.post(
        "/internal/v1/connections/oauth/callbacks",
        json={"state": state, "error": "access_denied"},
    )

    assert response.status_code == 200
    assert response.json()["outcome"] == "denied"
    assert "connection" not in response.json()
    assert harness.connections.records == {}


def test_unknown_state_is_a_problem_with_a_correlation_id(harness):
    response = harness.client.post(
        "/internal/v1/connections/oauth/callbacks",
        json={"state": "not-a-real-state", "code": "code"},
    )

    assert response.status_code == 409
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["code"] == "invalid_state"
    assert body["correlationId"]
    assert body["status"] == 409


def test_malformed_request_is_a_typed_problem(harness):
    response = harness.client.post(
        "/internal/v1/connections/authorizations", json={"ownerUserId": "owner-1"}
    )

    assert response.status_code == 400
    assert response.json()["code"] == "malformed_request"
    assert "owner-1" not in response.json()["detail"]


def test_grants_list_and_read(harness):
    body = _connect(harness)
    connection_id = body["connection"]["id"]

    listed = harness.client.get(
        "/internal/v1/connections", params={"userId": "owner-1"}
    )
    read = harness.client.get(f"/internal/v1/connections/{connection_id}")
    missing = harness.client.get("/internal/v1/connections/missing")

    assert listed.status_code == 200
    assert [item["id"] for item in listed.json()["items"]] == [connection_id]
    assert read.status_code == 200
    assert read.json()["id"] == connection_id
    assert missing.status_code == 404
    assert missing.json()["code"] == "not_found"


def test_provider_filter_and_owner_scoping(harness):
    _connect(harness, provider="google", owner="owner-1")
    _connect(harness, provider="microsoft", owner="owner-1")
    _connect(harness, provider="google", owner="owner-2")

    google = harness.client.get(
        "/internal/v1/connections",
        params={"userId": "owner-1", "provider": "google"},
    )
    other = harness.client.get(
        "/internal/v1/connections", params={"userId": "owner-2"}
    )

    assert len(google.json()["items"]) == 1
    assert google.json()["items"][0]["provider"] == "google"
    assert len(other.json()["items"]) == 1


def test_revoke_is_idempotent_and_hides_the_grant_from_future_use(harness):
    body = _connect(harness)
    connection_id = body["connection"]["id"]

    first = harness.client.delete(f"/internal/v1/connections/{connection_id}")
    second = harness.client.delete(f"/internal/v1/connections/{connection_id}")

    assert first.status_code == 204
    assert second.status_code == 204
    read = harness.client.get(f"/internal/v1/connections/{connection_id}")
    assert read.json()["status"] == "revoked"
    assert read.json()["revokedAt"] is not None
    assert harness.vault.deleted == ["vault-ref-1"]
    assert harness.connections.records[connection_id].token_ref is None
    listed = harness.client.get(
        "/internal/v1/connections", params={"userId": "owner-1"}
    )
    assert listed.json()["items"][0]["status"] == "revoked"


def test_health_reports_every_dependency(harness):
    response = harness.client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "process": "ready",
        "database": "reachable",
        "redis": "reachable",
        "vault": "reachable",
        "version": "test-build",
    }


def test_health_degrades_on_any_dependency_failure(harness):
    harness.database.reachable = False
    harness.redis.reachable = False
    harness.vault.reachable = False

    response = harness.client.get("/health")

    assert response.status_code == 503
    assert response.json()["status"] == "degraded"
    assert response.json()["database"] == "unreachable"
    assert response.json()["redis"] == "unreachable"
    assert response.json()["vault"] == "unreachable"


def test_webhook_rejects_a_bad_signature(harness):
    response = harness.client.post(
        "/internal/v1/provider-webhooks/google",
        json={
            "rawBody": '{"kind":"grant_revoked"}',
            "signature": "bad",
            "receivedAt": datetime.now(UTC).isoformat(),
        },
    )

    assert response.status_code == 401
    assert response.json()["code"] == "invalid_signature"


def test_webhook_accepts_once_and_reports_the_duplicate(harness):
    body = _connect(harness)
    connection_id = body["connection"]["id"]
    raw, signature = signed_webhook(
        "google-webhook-secret",
        {"kind": "grant_revoked", "connectionId": connection_id},
    )
    payload = {
        "rawBody": raw.decode(),
        "signature": signature,
        "contentType": "application/json",
        "receivedAt": datetime.now(UTC).isoformat(),
    }

    first = harness.client.post("/internal/v1/provider-webhooks/google", json=payload)
    second = harness.client.post("/internal/v1/provider-webhooks/google", json=payload)

    assert first.status_code == 200
    assert first.json()["duplicate"] is False
    assert first.json()["event"]["kind"] == "grant_revoked"
    assert second.status_code == 200
    assert second.json()["duplicate"] is True
    assert harness.connections.records[connection_id].status == "revoked"


def test_unknown_provider_path_is_a_problem(harness):
    response = harness.client.post(
        "/internal/v1/provider-webhooks/unknown",
        json={
            "rawBody": "{}",
            "signature": "sig",
            "receivedAt": datetime.now(UTC).isoformat(),
        },
    )

    assert response.status_code == 400
    assert response.json()["code"] == "malformed_request"


def test_openapi_exposes_the_contract_paths(harness):
    response = harness.client.get("/openapi.json")

    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/internal/v1/connections/authorizations" in paths
    assert "/internal/v1/connections/oauth/callbacks" in paths
    assert "/internal/v1/connections" in paths
    assert "/internal/v1/connections/{connectionId}" in paths
    assert "/internal/v1/provider-webhooks/{provider}" in paths
    assert "listConnections" in paths["/internal/v1/connections"]["get"]["operationId"]
