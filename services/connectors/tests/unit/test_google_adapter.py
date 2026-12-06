"""Google adapter translation with a stubbed provider transport (C-006)."""

from __future__ import annotations

import base64
import json
import time
from urllib.parse import parse_qs, urlparse

import httpx
from conftest import credentials
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from app.providers.base import ProviderRuntime
from app.providers.google import GoogleAdapter

AUDIENCE = "https://connector.internal/internal/v1/provider-webhooks/google"
JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"
ISSUER = "https://accounts.google.com"

_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
_OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def adapter(handler, *, audience: str | None = AUDIENCE) -> GoogleAdapter:
    return GoogleAdapter(
        credentials("google"),
        audience=audience,
        issuer=ISSUER,
        jwks_url=JWKS_URL,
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


async def test_calendar_create_translates_the_contract_scheduling_parameters():
    calls: list[tuple[str, str]] = []
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path))
        if request.method == "POST":
            captured["payload"] = json.loads(request.content)
            return httpx.Response(200, json={"id": "event-1"})
        return httpx.Response(204)

    provider = adapter(handler)
    execution = await provider.execute(
        category="scheduling",
        parameters={
            "title": "Coffee",
            "startsAt": "2027-01-01T10:00:00Z",
            "endsAt": "2027-01-01T11:00:00Z",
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
    # Action.json names the scheduling values startsAt/endsAt; the provider
    # payload is the vendor shape the adapter owns.
    assert captured["payload"] == {
        "summary": "Coffee",
        "start": {"dateTime": "2027-01-01T10:00:00Z"},
        "end": {"dateTime": "2027-01-01T11:00:00Z"},
        "attendees": [{"email": "friend@example.com"}],
        "location": "Cafe",
    }
    assert undo.status == "undone"
    assert calls == [
        ("POST", "/calendar/v3/calendars/primary/events"),
        ("DELETE", "/calendar/v3/calendars/primary/events/event-1"),
    ]


def _b64(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _jwk(key, key_id: str = "test-key") -> dict[str, str]:
    numbers = key.public_key().public_numbers()
    return {
        "kty": "RSA",
        "kid": key_id,
        "alg": "RS256",
        "use": "sig",
        "n": _b64(numbers.n.to_bytes((numbers.n.bit_length() + 7) // 8, "big")),
        "e": _b64(numbers.e.to_bytes((numbers.e.bit_length() + 7) // 8, "big")),
    }


def _claims(**overrides) -> dict[str, object]:
    now = int(time.time())
    claims: dict[str, object] = {
        "iss": ISSUER,
        "aud": AUDIENCE,
        "sub": "pubsub-push",
        "iat": now - 10,
        "exp": now + 300,
    }
    claims.update(overrides)
    return claims


def _token(claims: dict[str, object], *, key=_KEY, key_id: str = "test-key") -> str:
    header = {"alg": "RS256", "kid": key_id, "typ": "JWT"}
    signing_input = (
        f"{_b64(json.dumps(header).encode())}.{_b64(json.dumps(claims).encode())}"
    )
    signature = key.sign(signing_input.encode(), padding.PKCS1v15(), hashes.SHA256())
    return f"{signing_input}.{_b64(signature)}"


def _webhook_handler(
    keys: list[dict[str, str]],
    *,
    calls: list[str] | None = None,
    status: int = 200,
):
    def handler(request: httpx.Request) -> httpx.Response:
        if str(request.url) == JWKS_URL:
            if calls is not None:
                calls.append(str(request.url))
            return httpx.Response(status, json={"keys": keys})
        return httpx.Response(404)

    return handler


async def test_valid_pubsub_oidc_token_is_accepted_and_cached():
    calls: list[str] = []
    provider = adapter(_webhook_handler([_jwk(_KEY)], calls=calls))
    token = _token(_claims())

    assert await provider.verify_webhook(raw_body=b"{}", signature=f"Bearer {token}")
    assert await provider.verify_webhook(raw_body=b"{}", signature=token)
    assert calls == [JWKS_URL]


async def test_wrong_audience_is_rejected():
    provider = adapter(_webhook_handler([_jwk(_KEY)]))
    token = _token(_claims(aud="https://someone-else.example"))

    assert not await provider.verify_webhook(raw_body=b"{}", signature=token)


async def test_expired_token_is_rejected():
    provider = adapter(_webhook_handler([_jwk(_KEY)]))
    token = _token(_claims(exp=int(time.time()) - 300))

    assert not await provider.verify_webhook(raw_body=b"{}", signature=token)


async def test_wrong_signing_key_is_rejected():
    provider = adapter(_webhook_handler([_jwk(_KEY)]))
    token = _token(_claims(), key=_OTHER_KEY)

    assert not await provider.verify_webhook(raw_body=b"{}", signature=token)


async def test_unknown_key_id_triggers_a_refresh_and_then_fails_closed():
    calls: list[str] = []
    provider = adapter(_webhook_handler([_jwk(_KEY)], calls=calls))
    token = _token(_claims(), key_id="unknown-key")

    assert not await provider.verify_webhook(raw_body=b"{}", signature=token)
    assert calls == [JWKS_URL, JWKS_URL]


async def test_key_set_failure_is_rejected():
    provider = adapter(_webhook_handler([], status=503))

    assert not await provider.verify_webhook(raw_body=b"{}", signature=_token(_claims()))


async def test_missing_or_malformed_signature_is_rejected():
    provider = adapter(_webhook_handler([_jwk(_KEY)]))

    assert not await provider.verify_webhook(raw_body=b"{}", signature=None)
    assert not await provider.verify_webhook(raw_body=b"{}", signature="not-a-jwt")


async def test_unconfigured_audience_is_rejected():
    provider = adapter(_webhook_handler([_jwk(_KEY)]), audience=None)

    assert not await provider.verify_webhook(raw_body=b"{}", signature=_token(_claims()))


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
