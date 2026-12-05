"""HTTP surface: health, the internal turn route, and typed problem responses."""

from __future__ import annotations

from fastapi.testclient import TestClient

from shadow_runtime.app import create_app


def test_health_reports_the_session_cache(settings, services):
    with TestClient(create_app(settings, services=services)) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["redis"] == "reachable"
    assert response.json()["version"] == "test-build"


def test_health_is_degraded_when_redis_is_unreachable(settings, services, fake_redis):
    fake_redis.reachable = False

    with TestClient(create_app(settings, services=services)) as client:
        response = client.get("/health")

    assert response.status_code == 503
    assert response.json()["status"] == "degraded"


def test_turn_route_returns_the_typed_result(settings, services):
    payload = {
        "threadId": "thread_1",
        "triggeringMessageId": "msg_1",
        "senderType": "human",
        "context": {"memoryIds": ["mem_1"], "policyDecisionId": "decision_1"},
        "idempotencyKey": "idem_http_1",
    }

    with TestClient(create_app(settings, services=services)) as client:
        response = client.post("/internal/v1/turns", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["resultType"] == "reply"
    assert body["reply"]["disclosureLabel"] == "Dana's shadow · agent for Dana Whitfield"
    assert body["versionStamps"]["modelVersion"] == "gemini-2.5-pro-001"
    assert response.headers["x-correlation-id"]


def test_turn_route_returns_a_problem_for_an_inactive_thread(settings, services, conversation):
    conversation.thread = conversation.thread.model_copy(
        update={"thread": conversation.thread.thread.model_copy(update={"status": "paused"})}
    )
    payload = {
        "threadId": "thread_1",
        "triggeringMessageId": "msg_1",
        "senderType": "human",
        "context": {"memoryIds": []},
        "idempotencyKey": "idem_http_2",
    }

    with TestClient(create_app(settings, services=services)) as client:
        response = client.post("/internal/v1/turns", json=payload)

    assert response.status_code == 403
    assert response.headers["content-type"] == "application/problem+json"
    body = response.json()
    assert body["code"] == "consent_withdrawn"
    assert body["correlationId"] == response.headers["x-correlation-id"]


def test_malformed_request_returns_a_typed_problem(settings, services):
    with TestClient(create_app(settings, services=services)) as client:
        response = client.post("/internal/v1/turns", json={"threadId": "thread_1"})

    assert response.status_code == 422
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["code"] == "configuration_error"


def test_extra_fields_are_rejected(settings, services):
    payload = {
        "threadId": "thread_1",
        "triggeringMessageId": "msg_1",
        "senderType": "human",
        "context": {"memoryIds": []},
        "idempotencyKey": "idem_http_3",
        "unexpected": "value",
    }

    with TestClient(create_app(settings, services=services)) as client:
        response = client.post("/internal/v1/turns", json=payload)

    assert response.status_code == 422
