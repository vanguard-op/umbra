"""Unit checks for the local load doubles (#373, NFR-001, NFR-003).

These tests never open a socket: the FastAPI doubles run in-process and the
connector transport is called directly. The live load run is opt-in and needs
the local topology; this module protects the doubles the run depends on.
"""

from __future__ import annotations

import json

import httpx
import pytest
from fastapi.testclient import TestClient
from tests.phase2.load.local_stack import (
    CLASSIFIER_MODEL,
    PROVIDER_MODEL,
    api_pool_kwargs,
    create_provider_app,
    create_vault_app,
    local_google_transport,
    provider_capability_pins,
    shadow_capability_pins,
)


def _completion_body(**extra: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "model": PROVIDER_MODEL,
        "messages": [{"role": "user", "content": "Hello"}],
    }
    payload.update(extra)
    return payload


def test_provider_returns_a_schema_valid_conversation_draft() -> None:
    client = TestClient(create_provider_app())

    response = client.post("/v1/chat/completions", json=_completion_body())

    assert response.status_code == 200
    content = response.json()["choices"][0]["message"]["content"]
    draft = json.loads(content)
    assert draft["intent"] in {"question", "proposal", "confirmation", "handoff"}
    assert 0.0 <= draft["confidence"] <= 1.0
    assert draft["body"]


def test_provider_returns_a_benign_classification_for_a_json_request() -> None:
    client = TestClient(create_provider_app())

    response = client.post(
        "/v1/chat/completions",
        json=_completion_body(response_format={"type": "json_object"}),
    )

    assert response.status_code == 200
    classification = json.loads(response.json()["choices"][0]["message"]["content"])
    assert classification["label"] == "none"
    assert classification["score"] <= 0.5


def test_provider_usage_matches_the_model_gateway_contract() -> None:
    client = TestClient(create_provider_app())

    body = client.post("/v1/chat/completions", json=_completion_body()).json()

    assert body["usage"]["prompt_tokens"] >= 0
    assert body["usage"]["completion_tokens"] >= 1
    assert body["usage"]["total_tokens"] == (
        body["usage"]["prompt_tokens"] + body["usage"]["completion_tokens"]
    )


def test_vault_round_trip_keeps_only_opaque_references() -> None:
    client = TestClient(create_vault_app())
    token = {
        "accessToken": "local-access-token",
        "refreshToken": "local-refresh-token",
        "expiresAt": "2030-01-01T00:00:00Z",
        "scopes": ["https://www.googleapis.com/auth/calendar.events"],
        "tokenType": "Bearer",
    }

    stored = client.post(
        "/v1/secrets",
        json={"ownerUserId": "owner-1", "provider": "google", "token": token},
    )
    reference = stored.json()["reference"]
    loaded = client.get(f"/v1/secrets/{reference}")
    deleted = client.delete(f"/v1/secrets/{reference}")
    missing = client.get(f"/v1/secrets/{reference}")

    assert stored.status_code == 200
    assert reference.startswith("local-vault-")
    assert loaded.json()["token"] == token
    assert deleted.json() == {"deleted": True}
    assert missing.status_code == 404


async def test_google_transport_answers_calendar_with_a_reference() -> None:
    transport = local_google_transport()
    request = httpx.Request(
        "POST",
        "https://www.googleapis.com/calendar/v3/calendars/primary/events",
    )
    try:
        response = await transport.handle_async_request(request)
    finally:
        await transport.aclose()

    assert response.status_code == 200
    assert response.json()["id"] == "local-event-1"


async def test_google_transport_refuses_a_live_remote_host() -> None:
    transport = local_google_transport()
    request = httpx.Request("GET", "https://calendar.example.com/events")
    try:
        with pytest.raises(httpx.ConnectError):
            await transport.handle_async_request(request)
    finally:
        await transport.aclose()


def test_provider_pins_cover_generation_classification_and_embedding() -> None:
    pins = provider_capability_pins()

    assert set(pins) == {"generation", "classification", "embedding"}
    assert pins["classification"]["modelVersion"] == CLASSIFIER_MODEL
    assert all(pin["provider"] == "local-stub" for pin in pins.values())


def test_shadow_pins_cover_every_runtime_capability() -> None:
    pins = shadow_capability_pins()

    assert set(pins) == {
        "conversation",
        "memory_extraction",
        "action_planning",
        "tone",
    }
    assert all(pin["model_version"] == PROVIDER_MODEL for pin in pins.values())


def test_api_pool_override_applies_only_to_postgresql() -> None:
    assert api_pool_kwargs("postgresql+asyncpg://host/db") == {
        "pool_size": 80,
        "max_overflow": 20,
    }
    assert api_pool_kwargs("sqlite+aiosqlite:///tmp/db.sqlite") == {}
