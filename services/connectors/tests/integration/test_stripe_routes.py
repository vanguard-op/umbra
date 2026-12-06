"""Stripe consent, callback, and webhook routes through the app (C-006)."""

from __future__ import annotations

import hashlib
import hmac
import time
from urllib.parse import parse_qs

import httpx
from conftest import (
    FakeDatabase,
    FakeRedis,
    FakeVault,
    connection_record,
    webhook_body,
)
from fastapi.testclient import TestClient

from app.config import Settings
from app.db.repository import MemoryConnectionStore
from app.main import create_app
from app.oauth.flow import OAuthFlow
from app.oauth.state import OAuthStateStore
from app.providers.registry import ProviderRegistry
from app.revocation import RevocationService
from app.webhooks.lifecycle import LifecycleWebhooks

CALLBACK = "http://localhost:3000/settings/connections"


def build_app(settings: Settings, transport: httpx.MockTransport):
    redis = FakeRedis()
    vault = FakeVault()
    database = FakeDatabase()
    connections = MemoryConnectionStore()
    registry = ProviderRegistry(settings, transport=transport)
    state_store = OAuthStateStore(
        redis,
        secret=settings.oauth_state_secret.get_secret_value(),
        ttl_seconds=settings.oauth_state_ttl_seconds,
    )
    flow = OAuthFlow(
        settings=settings,
        registry=registry,
        state_store=state_store,
        vault=vault,
        connections=connections,
    )
    revocation = RevocationService(
        connections=connections,
        vault=vault,
        redis=redis,
        deletion_queue=settings.vault_deletion_queue,
    )
    webhooks = LifecycleWebhooks(
        registry=registry,
        redis=redis,
        revocation=revocation,
        replay_ttl_seconds=settings.webhook_replay_ttl_seconds,
    )
    app = create_app(settings)
    app.state.database = database
    app.state.redis = redis
    app.state.vault = vault
    app.state.registry = registry
    app.state.connections = connections
    app.state.oauth_flow = flow
    app.state.lifecycle_webhooks = webhooks
    app.state.revocation = revocation
    return TestClient(app), vault, connections


def stripe_handler(captured: dict[str, object]):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "POST" and request.url.path == "/v1/checkout/sessions":
            captured["form"] = parse_qs(request.content.decode(), keep_blank_values=True)
            return httpx.Response(
                200, json={"id": "cs_1", "url": "https://checkout.stripe.com/c/pay/cs_1"}
            )
        if request.method == "GET" and request.url.path == "/v1/checkout/sessions/cs_1":
            return httpx.Response(
                200,
                json={
                    "id": "cs_1",
                    "status": "complete",
                    "customer": "cus_1",
                    "setup_intent": {
                        "id": "seti_1",
                        "status": "succeeded",
                        "customer": "cus_1",
                        "payment_method": {
                            "id": "pm_1",
                            "object": "payment_method",
                            "type": "card",
                            "card": {"exp_year": 2030, "exp_month": 1},
                        },
                    },
                },
            )
        if request.method == "POST" and request.url.path == "/v1/customers/cus_1":
            return httpx.Response(200, json={"id": "cus_1"})
        return httpx.Response(404, json={"error": {"code": "resource_missing"}})

    return handler


def signed(settings: Settings, body: bytes) -> str:
    moment = int(time.time())
    digest = hmac.new(
        settings.stripe_webhook_secret.get_secret_value().encode("utf-8"),
        f"{moment}.".encode("ascii") + body,
        hashlib.sha256,
    ).hexdigest()
    return f"t={moment},v1={digest}"


def test_stripe_consent_and_callback_record_the_saved_method(settings):
    captured: dict[str, object] = {}
    client, vault, _connections = build_app(
        settings, httpx.MockTransport(stripe_handler(captured))
    )
    try:
        started = client.post(
            "/internal/v1/connections/authorizations",
            json={
                "ownerUserId": "owner-1",
                "provider": "stripe",
                "callbackUrl": CALLBACK,
            },
        )

        assert started.status_code == 201
        assert started.json()["authorizationUrl"] == "https://checkout.stripe.com/c/pay/cs_1"
        success_url = captured["form"]["success_url"][0]
        query = parse_qs(success_url.split("?", 1)[1])
        state = query["state"][0]
        assert query["code"] == ["{CHECKOUT_SESSION_ID}"]

        completed = client.post(
            "/internal/v1/connections/oauth/callbacks",
            json={"state": state, "code": "cs_1"},
        )

        assert completed.status_code == 200
        body = completed.json()
        assert body["outcome"] == "connected"
        assert body["connection"]["provider"] == "stripe"
        assert body["connection"]["status"] == "active"
        scopes = body["connection"]["scopes"].split()
        assert scopes == ["stripe.payment_method.read", "stripe.charge", "stripe.refund"]
        stored = next(iter(vault.secrets.values()))
        assert stored.access_token == "cus_1"
        assert stored.refresh_token == "pm_1"

        repeated = client.post(
            "/internal/v1/connections/oauth/callbacks",
            json={"state": state, "code": "cs_1"},
        )
        assert repeated.status_code == 409
        assert repeated.json()["code"] == "invalid_state"
    finally:
        client.close()


def test_a_cancelled_stripe_setup_creates_no_grant(settings):
    captured: dict[str, object] = {}
    client, vault, connections = build_app(
        settings, httpx.MockTransport(stripe_handler(captured))
    )
    try:
        client.post(
            "/internal/v1/connections/authorizations",
            json={
                "ownerUserId": "owner-1",
                "provider": "stripe",
                "callbackUrl": CALLBACK,
            },
        )
        success_url = captured["form"]["success_url"][0]
        state = parse_qs(success_url.split("?", 1)[1])["state"][0]

        cancelled = client.post(
            "/internal/v1/connections/oauth/callbacks",
            json={"state": state, "error": "access_denied"},
        )

        assert cancelled.status_code == 200
        assert cancelled.json()["outcome"] == "denied"
        assert "connection" not in cancelled.json()
        assert vault.secrets == {}
        assert connections.records == {}
    finally:
        client.close()


def test_an_unconfigured_stripe_provider_is_reported_unavailable():
    unconfigured = Settings(
        _env_file=None,
        stripe_secret_key=None,
        stripe_redirect_uri=None,
    )
    client, _, _ = build_app(unconfigured, httpx.MockTransport(stripe_handler({})))
    try:
        response = client.post(
            "/internal/v1/connections/authorizations",
            json={
                "ownerUserId": "owner-1",
                "provider": "stripe",
                "callbackUrl": CALLBACK,
            },
        )
        assert response.status_code == 503
        assert response.json()["code"] == "provider_unavailable"
    finally:
        client.close()


def test_a_stripe_webhook_is_verified_before_any_state_change(settings):
    captured: dict[str, object] = {}
    client, vault, connections = build_app(
        settings, httpx.MockTransport(stripe_handler(captured))
    )
    try:
        record = connection_record(
            identifier="connection-1",
            provider="stripe",
            scopes="stripe.charge",
            token_ref="vault-ref-1",
        )
        connections.records[record.id] = record
        body = webhook_body(
            {
                "id": "evt_1",
                "type": "payment_method.detached",
                "created": int(time.time()),
                "data": {
                    "object": {
                        "id": "pm_1",
                        "object": "payment_method",
                        "metadata": {"connectionId": record.id},
                    }
                },
            }
        )

        rejected = client.post(
            "/internal/v1/provider-webhooks/stripe",
            json={
                "rawBody": body.decode("utf-8"),
                "signature": "t=1,v1=deadbeef",
                "receivedAt": "2026-12-07T10:00:00+00:00",
            },
        )
        assert rejected.status_code == 401
        assert rejected.json()["code"] == "invalid_signature"
        assert connections.records[record.id].status == "active"

        accepted = client.post(
            "/internal/v1/provider-webhooks/stripe",
            json={
                "rawBody": body.decode("utf-8"),
                "signature": signed(settings, body),
                "receivedAt": "2026-12-07T10:00:00+00:00",
            },
        )

        assert accepted.status_code == 200
        assert accepted.json()["accepted"] is True
        assert accepted.json()["duplicate"] is False
        assert accepted.json()["event"]["kind"] == "payment_method_expired"
        assert accepted.json()["event"]["connectionId"] == record.id
        assert connections.records[record.id].status == "error"
        assert vault.deleted == ["vault-ref-1"]

        repeated = client.post(
            "/internal/v1/provider-webhooks/stripe",
            json={
                "rawBody": body.decode("utf-8"),
                "signature": signed(settings, body),
                "receivedAt": "2026-12-07T10:00:00+00:00",
            },
        )
        assert repeated.status_code == 200
        assert repeated.json()["duplicate"] is True
        assert len(vault.deleted) == 1
    finally:
        client.close()