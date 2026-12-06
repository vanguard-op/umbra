"""Google adapter translation with a stubbed provider transport (C-006)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
from urllib.parse import parse_qs, urlparse

import httpx
from conftest import credentials

from app.providers.base import ProviderRuntime
from app.providers.google import GoogleAdapter


def adapter(handler) -> GoogleAdapter:
    return GoogleAdapter(
        credentials("google"),
        runtime=ProviderRuntime(transport=httpx.MockTransport(handler)),
    )


def test_authorization_url_carries_state_pkce_and_offline_access():
    url = adapter(lambda request: httpx.Response(500)).authorization_url(
        state="signed-state",
        code_challenge="challenge",
        redirect_uri="https://connector.internal/oauth/google/callback",
        scopes=("https://www.googleapis.com/auth/gmail.send",),
    )
    query = parse_qs(urlparse(url).query)

    assert query["state"] == ["signed-state"]
    assert query["code_challenge"] == ["challenge"]
    assert query["code_challenge_method"] == ["S256"]
    assert query["access_type"] == ["offline"]
    assert query["scope"] == ["https://www.googleapis.com/auth/gmail.send"]


async def test_exchange_code_posts_the_verifier_and_parses_the_bundle():
    captured: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["body"] = request.content.decode()
        return httpx.Response(
            200,
            json={
                "access_token": "access",
                "refresh_token": "refresh",
                "expires_in": 3600,
                "scope": "https://www.googleapis.com/auth/gmail.send",
            },
        )

    token = await adapter(handler).exchange_code(
        code="code-1",
        code_verifier="verifier-1",
        redirect_uri="https://connector.internal/oauth/google/callback",
    )

    assert captured["url"] == "https://oauth2.googleapis.com/token"
    assert "code_verifier=verifier-1" in captured["body"]
    assert "grant_type=authorization_code" in captured["body"]
    assert token.access_token == "access"
    assert token.refresh_token == "refresh"
    assert token.scopes == ("https://www.googleapis.com/auth/gmail.send",)


async def test_refresh_keeps_the_refresh_token_when_google_omits_it():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"access_token": "new", "expires_in": 3600})

    token = await adapter(handler).refresh(refresh_token="old-refresh")

    assert token.access_token == "new"
    assert token.refresh_token == "old-refresh"


async def test_gmail_send_builds_a_raw_message():
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["authorization"] = request.headers.get("Authorization")
        captured["payload"] = json.loads(request.content)
        return httpx.Response(200, json={"id": "message-1"})

    result = await adapter(handler).execute(
        category="messaging",
        parameters={"recipient": "friend@example.com", "subject": "Hello", "body": "Body"},
        access_token="access",
    )

    raw = base64.urlsafe_b64decode(str(captured["payload"]["raw"]))
    assert captured["authorization"] == "Bearer access"
    assert b"To: friend@example.com" in raw
    assert b"Subject: Hello" in raw
    assert result.status == "executed"
    assert result.external_reference == "message-1"
    assert result.reversible is False


async def test_calendar_create_and_undo_use_the_provider_reference():
    calls: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path))
        if request.method == "POST":
            return httpx.Response(200, json={"id": "event-1"})
        return httpx.Response(204)

    provider = adapter(handler)
    execution = await provider.execute(
        category="scheduling",
        parameters={
            "title": "Coffee",
            "start": "2027-01-01T10:00:00Z",
            "end": "2027-01-01T11:00:00Z",
            "participants": ["friend@example.com"],
            "location": "Cafe",
        },
        access_token="access",
    )
    undo = await provider.undo(
        category="scheduling",
        external_reference="event-1",
        access_token="access",
    )

    assert execution.external_reference == "event-1"
    assert execution.reversible is True
    assert undo.status == "undone"
    assert calls == [
        ("POST", "/calendar/v3/calendars/primary/events"),
        ("DELETE", "/calendar/v3/calendars/primary/events/event-1"),
    ]


def test_webhook_signature_is_verified_over_the_raw_body():
    provider = adapter(lambda request: httpx.Response(500))
    raw = json.dumps({"kind": "grant_revoked"}).encode()
    secret = credentials("google").webhook_secret.get_secret_value()
    signature = hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()

    assert provider.verify_webhook(raw_body=raw, signature=signature)
    assert provider.verify_webhook(raw_body=raw, signature=f"sha256={signature}")
    assert not provider.verify_webhook(raw_body=raw, signature="0" * 64)
    assert not provider.verify_webhook(raw_body=raw, signature=None)


def test_pubsub_wrapped_notification_is_normalized():
    provider = adapter(lambda request: httpx.Response(500))
    inner = json.dumps({"kind": "grant_revoked", "connectionId": "connection-1"}).encode()
    raw = json.dumps(
        {"message": {"data": base64.b64encode(inner).decode()}}
    ).encode()

    event = provider.parse_webhook(raw_body=raw)

    assert event.provider == "google"
    assert event.kind == "grant_revoked"
    assert event.connection_id == "connection-1"
