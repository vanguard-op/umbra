"""Stripe adapter translation with a stubbed provider transport (C-006, NFR-039, NFR-040)."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from datetime import UTC, datetime
from urllib.parse import parse_qs

import httpx
import pytest
from conftest import credentials
from pydantic import SecretStr

from app.providers.base import ProviderCallError, ProviderRuntime
from app.providers.stripe import (
    AUTHENTICATION_WINDOW,
    CAPABILITY_SCOPES,
    STRIPE_API_VERSION,
    StripeAdapter,
)

WEBHOOK_SECRET = "whsec_test-secret"


RETURN_URL = "https://app.umbra.app/"


def adapter(
    handler,
    *,
    webhook_secret: str | None = WEBHOOK_SECRET,
    return_url: str | None = RETURN_URL,
) -> StripeAdapter:
    return StripeAdapter(
        credentials("stripe"),
        webhook_secret=SecretStr(webhook_secret) if webhook_secret else None,
        return_url=return_url,
        runtime=ProviderRuntime(transport=httpx.MockTransport(handler)),
    )


def form(request: httpx.Request) -> dict[str, list[str]]:
    return parse_qs(request.content.decode("utf-8"), keep_blank_values=True)


def customer_with(payment_method: dict[str, object] | str | None) -> dict[str, object]:
    return {
        "id": "cus_1",
        "object": "customer",
        "invoice_settings": {"default_payment_method": payment_method},
    }


def card_payment_method(*, year: int = 2030, month: int = 1) -> dict[str, object]:
    return {
        "id": "pm_1",
        "object": "payment_method",
        "type": "card",
        "card": {"exp_year": year, "exp_month": month},
    }


def signature(body: bytes, *, secret: str = WEBHOOK_SECRET, timestamp: int | None = None) -> str:
    moment = int(time.time()) if timestamp is None else timestamp
    digest = hmac.new(
        secret.encode("utf-8"), f"{moment}.".encode("ascii") + body, hashlib.sha256
    ).hexdigest()
    return f"t={moment},v1={digest}"


def event_body(event_type: str, obj: dict[str, object], *, created: int = 1_700_000_000) -> bytes:
    return json.dumps(
        {"id": "evt_1", "type": event_type, "created": created, "data": {"object": obj}},
        separators=(",", ":"),
    ).encode("utf-8")


def test_the_grant_declares_exactly_three_capabilities():
    declared = StripeAdapter.capabilities

    assert set(declared) == {"read_payment_method", "purchase", "refund"}
    assert {scope for capability in declared.values() for scope in capability.scopes} == set(
        CAPABILITY_SCOPES
    )


async def test_begin_authorization_creates_a_hosted_setup_session():
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["path"] = request.url.path
        captured["stripe_version"] = request.headers.get("Stripe-Version")
        captured["authorization"] = request.headers.get("Authorization")
        captured["idempotency_key"] = request.headers.get("Idempotency-Key")
        captured["form"] = form(request)
        return httpx.Response(
            200, json={"id": "cs_1", "url": "https://checkout.stripe.com/c/pay/cs_1"}
        )

    url = await adapter(handler).begin_authorization(
        state="signed.state",
        code_challenge="unused",
        redirect_uri="https://connector.internal/oauth/stripe/callback",
        scopes=CAPABILITY_SCOPES,
    )

    data = captured["form"]
    assert url == "https://checkout.stripe.com/c/pay/cs_1"
    assert captured["path"] == "/v1/checkout/sessions"
    assert data["mode"] == ["setup"]
    assert data["payment_method_types[0]"] == ["card"]
    assert data["customer_creation"] == ["always"]
    success = data["success_url"][0]
    assert "state=signed.state" in success
    assert "code={CHECKOUT_SESSION_ID}" in success
    assert data["cancel_url"][0].endswith("state=signed.state&error=access_denied")
    assert captured["stripe_version"] == STRIPE_API_VERSION
    assert captured["authorization"] == "Bearer stripe-secret"
    assert captured["idempotency_key"].startswith("umbra-")


async def test_begin_authorization_refuses_without_a_setup_page():
    with pytest.raises(ProviderCallError) as error:
        await adapter(lambda request: httpx.Response(200, json={"id": "cs_1"})).begin_authorization(
            state="state",
            code_challenge="unused",
            redirect_uri="https://connector.internal/oauth/stripe/callback",
            scopes=CAPABILITY_SCOPES,
        )

    assert error.value.code == "provider_rejected"
    assert error.value.retryable is False


async def test_exchange_code_records_the_default_payment_method():
    calls: list[tuple[str, str]] = []
    updates: list[dict[str, list[str]]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path))
        if request.method == "GET":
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
                        "payment_method": card_payment_method(),
                    },
                },
            )
        updates.append(form(request))
        return httpx.Response(200, json={"id": "cus_1"})

    token = await adapter(handler).exchange_code(
        code="cs_1", code_verifier="unused", redirect_uri="unused"
    )

    assert token.access_token == "cus_1"
    assert token.refresh_token == "pm_1"
    assert token.scopes == CAPABILITY_SCOPES
    assert token.token_type == "StripeCustomer"
    assert calls == [("GET", "/v1/checkout/sessions/cs_1"), ("POST", "/v1/customers/cus_1")]
    assert updates[0]["invoice_settings[default_payment_method]"] == ["pm_1"]


async def test_exchange_code_rejects_an_incomplete_setup():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"id": "cs_1", "status": "open", "customer": None, "setup_intent": None},
        )

    with pytest.raises(ProviderCallError) as error:
        await adapter(handler).exchange_code(
            code="cs_1", code_verifier="unused", redirect_uri="unused"
        )

    assert error.value.code == "provider_rejected"


def _purchase_handler(
    captured: dict[str, object],
    *,
    payment_intent: dict[str, object] | None = None,
    status_code: int = 200,
    customer: dict[str, object] | None = None,
):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, json=customer or customer_with(card_payment_method()))
        captured["idempotency_key"] = request.headers.get("Idempotency-Key")
        captured["form"] = form(request)
        return httpx.Response(status_code, json=payment_intent or {})

    return handler


async def test_purchase_charges_the_saved_method_once_with_the_native_key():
    captured: dict[str, object] = {}
    handler = _purchase_handler(
        captured,
        payment_intent={"id": "pi_1", "status": "succeeded", "amount": 2599, "currency": "usd"},
    )

    result = await adapter(handler).execute(
        category="purchase",
        parameters={"merchant": "Blue Bottle", "amountCents": 2599, "currency": "USD"},
        access_token="cus_1",
        idempotency_key="idem-1",
    )

    data = captured["form"]
    assert result.status == "executed"
    assert result.external_reference == "pi_1"
    assert result.reversible is True
    assert captured["idempotency_key"] == "idem-1"
    assert data["amount"] == ["2599"]
    assert data["currency"] == ["usd"]
    assert data["customer"] == ["cus_1"]
    assert data["payment_method"] == ["pm_1"]
    assert data["confirm"] == ["true"]
    assert data["metadata[merchant]"] == ["Blue Bottle"]
    assert data["return_url"] == [RETURN_URL]
    assert "off_session" not in data


async def test_a_decline_is_a_typed_failure_and_is_not_retried():
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, json=customer_with(card_payment_method()))
        calls.append(request.url.path)
        return httpx.Response(
            402,
            json={
                "error": {
                    "type": "card_error",
                    "code": "card_declined",
                    "decline_code": "insufficient_funds",
                    "message": "Your card has insufficient funds.",
                }
            },
        )

    result = await adapter(handler).execute(
        category="purchase",
        parameters={"merchant": "Blue Bottle", "amountCents": 2599, "currency": "USD"},
        access_token="cus_1",
        idempotency_key="idem-1",
    )

    assert result.status == "failed"
    assert result.failure_code == "insufficient_funds"
    assert "insufficient funds" in result.failure_reason.lower()
    assert "Your card has insufficient funds." not in (result.failure_reason or "")
    assert calls == ["/v1/payment_intents"]


async def test_an_expired_card_is_a_typed_failure():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, json=customer_with(card_payment_method()))
        return httpx.Response(
            402, json={"error": {"type": "card_error", "code": "expired_card"}}
        )

    result = await adapter(handler).execute(
        category="purchase",
        parameters={"merchant": "Blue Bottle", "amountCents": 100, "currency": "USD"},
        access_token="cus_1",
        idempotency_key="idem-1",
    )

    assert result.status == "failed"
    assert result.failure_code == "payment_method_expired"


async def test_a_challenged_payment_returns_the_hosted_step_and_no_capture():
    captured: dict[str, object] = {}
    created = 1_700_000_000
    handler = _purchase_handler(
        captured,
        payment_intent={
            "id": "pi_2",
            "status": "requires_action",
            "created": created,
            "next_action": {
                "type": "redirect_to_url",
                "redirect_to_url": {"url": "https://hooks.stripe.com/3ds/authenticate"},
            },
        },
    )

    result = await adapter(handler).execute(
        category="purchase",
        parameters={"merchant": "Blue Bottle", "amountCents": 2599, "currency": "USD"},
        access_token="cus_1",
        idempotency_key="idem-2",
    )

    assert result.status == "authenticating"
    assert result.external_reference == "pi_2"
    assert result.authentication_url == "https://hooks.stripe.com/3ds/authenticate"
    assert result.authentication_expires_at == (
        datetime.fromtimestamp(created, tz=UTC) + AUTHENTICATION_WINDOW
    )


async def test_a_missing_or_expired_saved_method_never_charges():
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        return httpx.Response(
            200, json=customer_with(card_payment_method(year=2020, month=1))
        )

    result = await adapter(handler).execute(
        category="purchase",
        parameters={"merchant": "Blue Bottle", "amountCents": 2599, "currency": "USD"},
        access_token="cus_1",
        idempotency_key="idem-1",
    )

    assert result.status == "failed"
    assert result.failure_code == "payment_method_expired"
    assert calls == ["/v1/customers/cus_1"]


async def test_missing_payment_method_never_charges():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=customer_with(None))

    result = await adapter(handler).execute(
        category="purchase",
        parameters={"merchant": "Blue Bottle", "amountCents": 2599, "currency": "USD"},
        access_token="cus_1",
        idempotency_key="idem-1",
    )

    assert result.status == "failed"
    assert result.failure_code == "payment_method_expired"


@pytest.mark.parametrize(
    "parameters",
    [
        {"amountCents": 2599, "currency": "USD"},
        {"merchant": "Blue Bottle", "amountCents": 0, "currency": "USD"},
        {"merchant": "Blue Bottle", "amountCents": 2599, "currency": "usd"},
        {"merchant": "Blue Bottle", "amountCents": 2599, "currency": "US"},
    ],
)
async def test_invalid_purchase_parameters_make_no_provider_call(parameters):
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("a provider call must not happen")

    with pytest.raises(ProviderCallError) as error:
        await adapter(handler).execute(
            category="purchase",
            parameters=parameters,
            access_token="cus_1",
            idempotency_key="idem-1",
        )

    assert error.value.code == "invalid_parameters"


async def test_a_missing_idempotency_key_makes_no_provider_call():
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("a provider call must not happen")

    with pytest.raises(ProviderCallError) as error:
        await adapter(handler).execute(
            category="purchase",
            parameters={"merchant": "Blue Bottle", "amountCents": 2599, "currency": "USD"},
            access_token="cus_1",
        )

    assert error.value.code == "invalid_parameters"


async def test_an_unsupported_category_never_calls_the_provider():
    def handler(request: httpx.Request) -> httpx.Response:
        raise AssertionError("a provider call must not happen")

    result = await adapter(handler).execute(
        category="messaging",
        parameters={},
        access_token="cus_1",
        idempotency_key="idem-1",
    )

    assert result.status == "failed"
    assert result.failure_code == "unsupported_action"


async def test_refund_is_full_and_reports_undone_only_after_stripe_confirms():
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["idempotency_key"] = request.headers.get("Idempotency-Key")
        captured["form"] = form(request)
        return httpx.Response(200, json={"id": "re_1", "status": "succeeded"})

    result = await adapter(handler).undo(
        category="purchase",
        external_reference="pi_1",
        access_token="cus_1",
        idempotency_key="undo-1",
    )

    assert result.status == "undone"
    assert result.undo_reference == "re_1"
    assert captured["form"] == {"payment_intent": ["pi_1"]}
    assert captured["idempotency_key"] == "undo-1"


async def test_a_pending_refund_is_not_reported_undone():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"id": "re_1", "status": "pending"})

    result = await adapter(handler).undo(
        category="purchase",
        external_reference="pi_1",
        access_token="cus_1",
        idempotency_key="undo-1",
    )

    assert result.status == "failed"
    assert result.failure_code == "refund_rejected"


async def test_a_payment_stripe_will_not_refund_is_not_refundable():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            400,
            json={
                "error": {
                    "type": "invalid_request_error",
                    "code": "charge_already_refunded",
                    "message": "Charge has already been refunded.",
                }
            },
        )

    result = await adapter(handler).undo(
        category="purchase",
        external_reference="pi_1",
        access_token="cus_1",
        idempotency_key="undo-1",
    )

    assert result.status == "failed"
    assert result.failure_code == "not_refundable"


async def test_a_missing_payment_is_not_refundable():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            404, json={"error": {"type": "invalid_request_error", "code": "resource_missing"}}
        )

    result = await adapter(handler).undo(
        category="purchase",
        external_reference="pi_missing",
        access_token="cus_1",
        idempotency_key="undo-1",
    )

    assert result.status == "failed"
    assert result.failure_code == "not_refundable"


async def test_revocation_deletes_the_saved_customer():
    calls: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, request.url.path))
        return httpx.Response(200, json={"id": "cus_1", "deleted": True})

    await adapter(handler).revoke(access_token="cus_1", refresh_token="pm_1")

    assert calls == [("DELETE", "/v1/customers/cus_1")]


async def test_revoking_an_already_deleted_customer_is_a_no_op():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"error": {"code": "resource_missing"}})

    await adapter(handler).revoke(access_token="cus_gone", refresh_token=None)


async def test_resuming_authentication_returns_the_hosted_step():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "id": "pi_2",
                "status": "requires_action",
                "created": 1_700_000_000,
                "next_action": {
                    "redirect_to_url": {"url": "https://hooks.stripe.com/3ds/again"}
                },
            },
        )

    result = await adapter(handler).authentication_handoff(
        external_reference="pi_2", access_token="cus_1"
    )

    assert result.status == "authenticating"
    assert result.authentication_url == "https://hooks.stripe.com/3ds/again"


async def test_resuming_a_confirmed_payment_is_a_typed_refusal():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"id": "pi_2", "status": "succeeded"})

    with pytest.raises(ProviderCallError) as error:
        await adapter(handler).authentication_handoff(
            external_reference="pi_2", access_token="cus_1"
        )

    assert error.value.code == "not_authenticating"


async def test_a_valid_webhook_signature_is_accepted_and_cached_candidates_are_honoured():
    body = event_body("payment_intent.succeeded", {"id": "pi_1"})
    moment = int(time.time())
    good = signature(body, timestamp=moment)
    digest = good.split("v1=")[1]
    provider = adapter(lambda request: httpx.Response(500))

    assert await provider.verify_webhook(raw_body=body, signature=good)
    assert await provider.verify_webhook(
        raw_body=body, signature=f"t={moment},v1=deadbeef,v1={digest}"
    )


async def test_a_tampered_webhook_body_is_rejected():
    body = event_body("payment_intent.succeeded", {"id": "pi_1"})
    tampered = event_body("payment_intent.succeeded", {"id": "pi_2"})
    provider = adapter(lambda request: httpx.Response(500))

    assert not await provider.verify_webhook(raw_body=tampered, signature=signature(body))


async def test_a_stale_webhook_timestamp_is_rejected():
    body = event_body("payment_intent.succeeded", {"id": "pi_1"})
    provider = adapter(lambda request: httpx.Response(500))

    assert not await provider.verify_webhook(
        raw_body=body, signature=signature(body, timestamp=int(time.time()) - 301)
    )


async def test_a_wrong_or_missing_webhook_secret_is_rejected():
    body = event_body("payment_intent.succeeded", {"id": "pi_1"})
    provider = adapter(lambda request: httpx.Response(500))

    assert not await provider.verify_webhook(
        raw_body=body, signature=signature(body, secret="whsec_other")
    )
    assert not await adapter(
        lambda request: httpx.Response(500), webhook_secret=None
    ).verify_webhook(raw_body=body, signature=signature(body))
    assert not await provider.verify_webhook(raw_body=body, signature=None)


async def test_a_malformed_webhook_signature_is_rejected():
    body = b"{}"
    provider = adapter(lambda request: httpx.Response(500))

    assert not await provider.verify_webhook(raw_body=body, signature="nonsense")
    assert not await provider.verify_webhook(raw_body=body, signature="t=abc,v1=def")
    assert not await provider.verify_webhook(raw_body=body, signature="t=1")
    assert not await provider.verify_webhook(raw_body=b"", signature=signature(body))


def test_payment_succeeded_is_normalized():
    provider = adapter(lambda request: httpx.Response(500))
    raw = event_body("payment_intent.succeeded", {"id": "pi_1"})

    event = provider.parse_webhook(raw_body=raw)

    assert event.provider == "stripe"
    assert event.kind == "payment_succeeded"
    assert event.external_reference == "pi_1"
    assert event.occurred_at == datetime.fromtimestamp(1_700_000_000, tz=UTC)
    assert event.reason == "Stripe confirmed the payment."


def test_a_failed_payment_carries_a_plain_language_decline_reason():
    provider = adapter(lambda request: httpx.Response(500))
    raw = event_body(
        "payment_intent.payment_failed",
        {"id": "pi_1", "last_payment_error": {"code": "card_declined"}},
    )

    event = provider.parse_webhook(raw_body=raw)

    assert event.kind == "payment_failed"
    assert event.reason == "The card issuer declined the payment."


def test_an_abandoned_challenge_is_normalized():
    provider = adapter(lambda request: httpx.Response(500))
    raw = event_body(
        "payment_intent.canceled", {"id": "pi_1", "cancellation_reason": "abandoned"}
    )

    event = provider.parse_webhook(raw_body=raw)

    assert event.kind == "authentication_abandoned"
    assert event.reason == "Authentication was not completed."


def test_an_authentication_failure_is_normalized_as_abandoned():
    provider = adapter(lambda request: httpx.Response(500))
    raw = event_body(
        "payment_intent.payment_failed",
        {
            "id": "pi_1",
            "last_payment_error": {"code": "payment_intent_authentication_failure"},
        },
    )

    assert provider.parse_webhook(raw_body=raw).kind == "authentication_abandoned"


def test_other_lifecycle_events_are_normalized():
    provider = adapter(lambda request: httpx.Response(500))

    authorized = provider.parse_webhook(
        raw_body=event_body("setup_intent.succeeded", {"id": "seti_1"})
    )
    detached = provider.parse_webhook(
        raw_body=event_body("payment_method.detached", {"id": "pm_1"})
    )
    deleted = provider.parse_webhook(
        raw_body=event_body("customer.deleted", {"id": "cus_1"})
    )
    refunded = provider.parse_webhook(
        raw_body=event_body(
            "charge.refunded", {"id": "ch_1", "payment_intent": "pi_1"}
        )
    )
    failed_refund = provider.parse_webhook(
        raw_body=event_body("refund.failed", {"id": "re_1", "payment_intent": "pi_1"})
    )
    updated = provider.parse_webhook(
        raw_body=event_body(
            "refund.updated", {"id": "re_1", "payment_intent": "pi_1", "status": "succeeded"}
        )
    )
    disputed = provider.parse_webhook(
        raw_body=event_body("charge.dispute.created", {"id": "dp_1", "payment_intent": "pi_1"})
    )

    assert authorized.kind == "authorization_granted"
    assert detached.kind == "payment_method_expired"
    assert deleted.kind == "grant_revoked"
    assert refunded.kind == "refund_succeeded"
    assert refunded.external_reference == "pi_1"
    assert failed_refund.kind == "refund_failed"
    assert updated.kind == "refund_succeeded"
    assert disputed.kind == "dispute_opened"


def test_a_webhook_event_can_name_its_connection():
    provider = adapter(lambda request: httpx.Response(500))
    raw = event_body(
        "payment_intent.succeeded", {"id": "pi_1", "metadata": {"connectionId": "connection-1"}}
    )

    event = provider.parse_webhook(raw_body=raw)

    assert event.connection_id == "connection-1"


@pytest.mark.parametrize(
    "event_type",
    ["payment_intent.requires_action", "payment_intent.processing", "invoice.paid"],
)
def test_an_unknown_lifecycle_event_is_rejected(event_type):
    provider = adapter(lambda request: httpx.Response(500))

    with pytest.raises(ValueError):
        provider.parse_webhook(raw_body=event_body(event_type, {"id": "obj_1"}))


def test_a_pending_refund_update_has_no_lifecycle_kind():
    provider = adapter(lambda request: httpx.Response(500))

    with pytest.raises(ValueError):
        provider.parse_webhook(
            raw_body=event_body(
                "refund.updated", {"id": "re_1", "payment_intent": "pi_1", "status": "pending"}
            )
        )