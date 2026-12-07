"""C-006 consent start and callback acceptance (FEAT-006, Flow 3, Screen 14).

Exercises the signed single-use state, PKCE, the server-side code exchange, and
grant persistence through the product's own routes against PostgreSQL, Redis,
and the stub vault. Every provider response comes from the local stub edge, so
no test reaches Google or Microsoft.
"""

from __future__ import annotations

import base64
import hashlib
import json
from datetime import UTC, datetime
from urllib.parse import parse_qs, urlsplit

import pytest

from connector_harness import (
    CALENDAR_EVENTS_SCOPE,
    CALLBACK_URL,
    GMAIL_SEND_SCOPE,
    GOOGLE_ACCESS_TOKEN,
    GOOGLE_REDIRECT_URI,
    GOOGLE_REFRESH_TOKEN,
    MICROSOFT_CALENDAR_SCOPE,
    MICROSOFT_MAIL_SCOPE,
    MICROSOFT_REDIRECT_URI,
    b64url,
    connection_columns,
    redis_get,
    redis_keys,
    redis_ttl,
)

pytestmark = pytest.mark.connector_acceptance

AUTHORIZATIONS = "/internal/v1/connections/authorizations"
CALLBACKS = "/internal/v1/connections/oauth/callbacks"


def decode_state(state: str) -> tuple[dict[str, object], str]:
    payload, signature = state.split(".", 1)
    padded = payload + "=" * (-len(payload) % 4)
    return json.loads(base64.urlsafe_b64decode(padded)), signature


def start(stack, owner_id: str, provider: str = "google", callback_url: str = CALLBACK_URL):
    return stack.client.post(
        AUTHORIZATIONS,
        json={
            "ownerUserId": owner_id,
            "provider": provider,
            "callbackUrl": callback_url,
        },
    )


def test_authorization_start_binds_a_signed_state_owner_provider_and_pkce(stack, owners):
    owner_id = owners.new()

    response = start(stack, owner_id)

    assert response.status_code == 201, response.text
    body = response.json()
    assert set(body) == {"authorizationUrl", "expiresAt"}
    url = urlsplit(body["authorizationUrl"])
    assert url.scheme == "https" and url.netloc == "accounts.google.com"
    parameters = parse_qs(url.query)
    state = parameters["state"][0]
    envelope, signature = decode_state(state)

    assert signature
    assert envelope["ownerUserId"] == owner_id
    assert envelope["provider"] == "google"
    assert envelope["callbackUrl"] == CALLBACK_URL
    assert parameters["code_challenge_method"] == ["S256"]
    assert parameters["redirect_uri"] == [GOOGLE_REDIRECT_URI]
    assert set(parameters["scope"][0].split()) == {
        GMAIL_SEND_SCOPE,
        CALENDAR_EVENTS_SCOPE,
    }

    # The verifier lives only in Redis; the challenge in the URL is its S256
    # digest, so the provider can prove the exchange came from this process.
    key = f"connector:oauth:state:{envelope['sid']}"
    pending = json.loads(redis_get(key) or "{}")
    verifier = pending["codeVerifier"]
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    assert b64url(digest) == parameters["code_challenge"][0]
    assert redis_ttl(key) > 0

    expires_at = datetime.fromisoformat(body["expiresAt"].replace("Z", "+00:00"))
    remaining = (expires_at - datetime.now(UTC)).total_seconds()
    assert 60 <= remaining <= 1800


def test_microsoft_consent_requests_only_its_declared_capability_scopes(stack, owners):
    owner_id = owners.new()

    response = start(stack, owner_id, provider="microsoft")

    assert response.status_code == 201, response.text
    parameters = parse_qs(urlsplit(response.json()["authorizationUrl"]).query)
    assert urlsplit(response.json()["authorizationUrl"]).netloc == "login.microsoftonline.com"
    assert parameters["code_challenge_method"] == ["S256"]
    assert parameters["redirect_uri"] == [MICROSOFT_REDIRECT_URI]
    assert set(parameters["scope"][0].split()) == {
        "offline_access",
        MICROSOFT_MAIL_SCOPE,
        MICROSOFT_CALENDAR_SCOPE,
    }
    envelope, _ = decode_state(parameters["state"][0])
    pending = json.loads(redis_get(f"connector:oauth:state:{envelope['sid']}") or "{}")
    challenge = parameters["code_challenge"][0]
    assert b64url(hashlib.sha256(pending["codeVerifier"].encode("ascii")).digest()) == challenge


def test_callback_verifies_pkce_stores_the_token_and_persists_the_grant(stack, owners):
    owner_id = owners.new()
    started = start(stack, owner_id)
    assert started.status_code == 201, started.text
    parameters = parse_qs(urlsplit(started.json()["authorizationUrl"]).query)
    state = parameters["state"][0]
    challenge = parameters["code_challenge"][0]

    response = stack.client.post(
        CALLBACKS, json={"state": state, "code": "acceptance-authorization-code"}
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["outcome"] == "connected"
    connection = body["connection"]
    assert set(connection) == {"id", "userId", "provider", "scopes", "status", "connectedAt"}
    assert connection["userId"] == owner_id
    assert connection["provider"] == "google"
    assert connection["status"] == "active"
    assert set(connection["scopes"].split()) == {GMAIL_SEND_SCOPE, CALENDAR_EVENTS_SCOPE}
    assert body["redirectUrl"].startswith(CALLBACK_URL)
    assert "outcome=connected" in body["redirectUrl"]
    assert f"connectionId={connection['id']}" in body["redirectUrl"]

    # The code exchange ran server-side with the PKCE verifier bound to the state.
    token_call = stack.providers.last_call_to("oauth2.googleapis.com")
    form = token_call.form
    assert form["grant_type"] == ["authorization_code"]
    assert form["code"] == ["acceptance-authorization-code"]
    assert form["redirect_uri"] == [GOOGLE_REDIRECT_URI]
    verifier = form["code_verifier"][0]
    assert b64url(hashlib.sha256(verifier.encode("ascii")).digest()) == challenge

    # PostgreSQL holds the metadata and the opaque reference only.
    row = stack.connection_row(connection["id"])
    assert row is not None
    assert row["user_id"] == owner_id
    assert row["provider"] == "google"
    assert row["status"] == "active"
    assert row["revoked_at"] is None
    assert row["token_ref"]
    sensitive = {
        column
        for column in connection_columns()
        if any(
            word in column
            for word in ("token", "secret", "cipher", "access", "refresh", "code")
        )
    }
    assert sensitive == {"token_ref"}

    # The token material reached only the vault.
    stored = stack.vault.secret(row["token_ref"])
    assert stored.owner_user_id == owner_id
    assert stored.provider == "google"
    assert stored.token["accessToken"] == GOOGLE_ACCESS_TOKEN
    assert GOOGLE_ACCESS_TOKEN not in response.text
    assert GOOGLE_REFRESH_TOKEN not in response.text
    assert row["token_ref"] not in response.text


def test_callback_consumes_its_state_once_and_never_creates_a_second_grant(stack, owners):
    owner_id = owners.new()
    started = start(stack, owner_id)
    state = parse_qs(urlsplit(started.json()["authorizationUrl"]).query)["state"][0]

    first = stack.client.post(CALLBACKS, json={"state": state, "code": "one-time-code"})

    assert first.status_code == 200, first.text
    exchanges = len(stack.providers.calls_to("oauth2.googleapis.com"))

    replay = stack.client.post(CALLBACKS, json={"state": state, "code": "one-time-code"})

    assert replay.status_code == 409
    assert replay.headers["content-type"].startswith("application/problem+json")
    problem = replay.json()
    assert problem["code"] == "invalid_state"
    assert problem["status"] == 409
    assert problem["correlationId"]
    assert len(stack.providers.calls_to("oauth2.googleapis.com")) == exchanges == 1
    assert len(stack.owner_rows(owner_id)) == 1
    envelope, _ = decode_state(state)
    assert redis_get(f"connector:oauth:state:{envelope['sid']}") is None


def test_tampered_state_is_refused_before_any_provider_call(stack, owners):
    owner_id = owners.new()
    started = start(stack, owner_id)
    state = parse_qs(urlsplit(started.json()["authorizationUrl"]).query)["state"][0]
    payload, signature = state.split(".", 1)
    replacement = "A" if signature[-1] != "A" else "B"
    tampered = f"{payload}.{signature[:-1]}{replacement}"

    response = stack.client.post(CALLBACKS, json={"state": tampered, "code": "code"})

    assert response.status_code == 409
    assert response.json()["code"] == "invalid_state"
    assert stack.providers.call_count() == 0
    assert stack.vault.store_calls == 0
    assert stack.owner_rows(owner_id) == []


def test_denied_consent_returns_denied_and_creates_no_grant(stack, owners):
    owner_id = owners.new()
    started = start(stack, owner_id)
    state = parse_qs(urlsplit(started.json()["authorizationUrl"]).query)["state"][0]

    response = stack.client.post(
        CALLBACKS,
        json={
            "state": state,
            "error": "access_denied",
            "errorDescription": "The owner declined the Google consent.",
        },
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["outcome"] == "denied"
    assert "connection" not in body
    assert "outcome=denied" in body["redirectUrl"]
    assert stack.owner_rows(owner_id) == []
    assert stack.vault.store_calls == 0
    assert stack.providers.call_count() == 0


def test_a_return_url_outside_the_allowlist_is_refused(stack, owners):
    owner_id = owners.new()

    response = start(stack, owner_id, callback_url="https://attacker.example/collect")

    assert response.status_code == 422
    assert response.json()["code"] == "invalid_parameters"
    assert stack.providers.call_count() == 0
    assert redis_keys("connector:oauth:state:*") == []
