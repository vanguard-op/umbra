"""HTTP surface: health, the internal turn route, and typed problem responses."""

from __future__ import annotations

import json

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
        "capability": "conversation",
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


def test_tone_preview_route_generates_from_the_four_voice_values(settings, services, model_gateway):
    model_gateway.text = json.dumps({"body": "Sounds good.", "confidence": 0.88})
    payload = {
        "capability": "tone_preview",
        "voice": {
            "tone": "warm",
            "formality": "casual",
            "replyLength": "brief",
            "emojiUse": "frequent",
        },
    }

    with TestClient(create_app(settings, services=services)) as client:
        response = client.post("/internal/v1/turns", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["resultType"] == "reply"
    assert body["reply"]["body"] == "Sounds good."
    assert body["versionStamps"]["modelVersion"] == "gemini-2.5-pro-001"


def test_turn_response_omits_unpopulated_result_fields(settings, services):
    payload = {
        "capability": "conversation",
        "threadId": "thread_1",
        "triggeringMessageId": "msg_1",
        "senderType": "human",
        "context": {"memoryIds": []},
        "idempotencyKey": "idem_http_omit",
    }

    with TestClient(create_app(settings, services=services)) as client:
        response = client.post("/internal/v1/turns", json=payload)

    body = response.json()
    assert "handoff" not in body
    assert "memoryCandidates" not in body
    assert "policyDecisionId" not in body["versionStamps"]


def test_turn_route_returns_a_problem_for_an_inactive_thread(settings, services, conversation):
    conversation.context = conversation.context.model_copy(
        update={"thread": conversation.context.thread.model_copy(update={"status": "paused"})}
    )
    payload = {
        "capability": "conversation",
        "threadId": "thread_1",
        "triggeringMessageId": "msg_1",
        "senderType": "human",
        "context": {"memoryIds": []},
        "idempotencyKey": "idem_http_2",
    }

    with TestClient(create_app(settings, services=services)) as client:
        response = client.post("/internal/v1/turns", json=payload)

    assert response.status_code == 422
    assert response.headers["content-type"] == "application/problem+json"
    body = response.json()
    assert body["code"] == "inactive_thread"
    assert body["correlationId"] == response.headers["x-correlation-id"]


def test_malformed_request_returns_a_typed_problem(settings, services):
    with TestClient(create_app(settings, services=services)) as client:
        response = client.post("/internal/v1/turns", json={"threadId": "thread_1"})

    assert response.status_code == 400
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["code"] == "malformed_request"


def test_extra_fields_are_rejected(settings, services):
    payload = {
        "capability": "conversation",
        "threadId": "thread_1",
        "triggeringMessageId": "msg_1",
        "senderType": "human",
        "context": {"memoryIds": []},
        "idempotencyKey": "idem_http_3",
        "unexpected": "value",
    }

    with TestClient(create_app(settings, services=services)) as client:
        response = client.post("/internal/v1/turns", json=payload)

    assert response.status_code == 400
    assert response.json()["code"] == "malformed_request"


def test_domain_dependency_failure_is_a_typed_problem(settings, services, conversation):
    from shadow_runtime.clients import ServiceUnavailable

    async def unavailable(request):
        raise ServiceUnavailable()

    conversation.fetch_thread_context = unavailable
    payload = {
        "capability": "conversation",
        "threadId": "thread_1",
        "triggeringMessageId": "msg_1",
        "senderType": "human",
        "context": {"memoryIds": []},
        "idempotencyKey": "idem_http_4",
    }

    with TestClient(create_app(settings, services=services)) as client:
        response = client.post("/internal/v1/turns", json=payload)

    assert response.status_code == 503
    assert response.json()["code"] == "dependency_unavailable"


def test_model_rate_limit_is_a_typed_problem_with_retry_after(
    settings, services, model_gateway
):
    from shadow_runtime.clients import UpstreamRejected

    model_gateway.error = UpstreamRejected(429, "rate_limited", retry_after=9)
    payload = {
        "capability": "conversation",
        "threadId": "thread_1",
        "triggeringMessageId": "msg_1",
        "senderType": "human",
        "context": {"memoryIds": []},
        "idempotencyKey": "idem_http_5",
    }

    with TestClient(create_app(settings, services=services)) as client:
        response = client.post("/internal/v1/turns", json=payload)

    assert response.status_code == 429
    assert response.json()["code"] == "rate_limited"
    assert response.headers["retry-after"] == "9"
