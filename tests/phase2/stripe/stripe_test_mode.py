"""A local Stripe test-mode surface for the purchase lifecycle (FEAT-006, NFR-039, NFR-040).

The connector reaches Stripe through its adapter's injected transport, exactly
as the connector acceptance suite binds the provider edge (tests/AGENTS.md:
"every provider and model response comes from a local stub"). This module
implements only the Stripe objects the purchase rail uses, and it reproduces
the documented test-mode behaviour of the published test payment methods:

| Card | Stripe test behaviour | Here |
|---|---|---|
| 4242424242424242 | succeeds | one captured PaymentIntent |
| 4000000000000002 | declined, generic_decline | a 402 card error, no charge |
| 4000000000009995 | declined, insufficient_funds | a 402 card error, no charge |
| 4000000000003220 | 3D Secure required, succeeds | authenticating, then captured on completion |
| 4000000000000259 | charge succeeds, then disputed | a charge Stripe will not refund |

The simulator keeps Stripe's own idempotency semantics: a repeated
Idempotency-Key returns the first object and never creates a second charge or
refund. A 5xx creates nothing and is not recorded against the key, so the
connector's bounded retry can succeed with the same key.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Any
from urllib.parse import parse_qs

import httpx

# The pinned Stripe API version the adapter sends. A request with another value
# is a test wiring error, not a product behaviour.
API_VERSION = "2026-11-18.endive"


@dataclass(frozen=True, slots=True)
class TestCard:
    """One published Stripe test payment method and the behaviour it triggers."""

    number: str
    label: str
    behaviour: str
    error_code: str | None = None
    decline_code: str | None = None

    @property
    def last4(self) -> str:
        return self.number[-4:]


TEST_CARDS: dict[str, TestCard] = {
    "4242424242424242": TestCard(
        number="4242424242424242",
        label="Visa success",
        behaviour="success",
    ),
    "4000000000000002": TestCard(
        number="4000000000000002",
        label="Visa generic decline",
        behaviour="decline",
        error_code="card_declined",
        decline_code="generic_decline",
    ),
    "4000000000009995": TestCard(
        number="4000000000009995",
        label="Visa insufficient funds",
        behaviour="decline",
        error_code="card_declined",
        decline_code="insufficient_funds",
    ),
    "4000000000003220": TestCard(
        number="4000000000003220",
        label="3D Secure required, succeeds",
        behaviour="sca",
    ),
    "4000000000000259": TestCard(
        number="4000000000000259",
        label="Charge succeeds, disputed",
        behaviour="disputed",
    ),
}

DEFAULT_CARD = "4242424242424242"


class UnknownTestCard(KeyError):
    """A card number outside Stripe's published test set."""


class StripeTestMode:
    """An in-process Stripe test-mode account bound to the adapter transport."""

    def __init__(self, secret_key: str = "sk_test_acceptance") -> None:
        self._secret_key = secret_key
        self.reset()

    # -- Test control ------------------------------------------------------

    def reset(self) -> None:
        """Clear every object and counter between scenarios."""
        self._sessions: dict[str, dict[str, Any]] = {}
        self._customers: dict[str, dict[str, Any]] = {}
        self._payment_methods: dict[str, dict[str, Any]] = {}
        self._payment_intents: dict[str, dict[str, Any]] = {}
        self._refunds: dict[str, dict[str, Any]] = {}
        self._idempotency: dict[str, tuple[int, dict[str, Any]]] = {}
        self._next_card = DEFAULT_CARD
        self._fail_next = 0
        self._counter = 0
        self.payment_intent_attempts: list[dict[str, Any]] = []
        self.charges: list[dict[str, Any]] = []
        self.refund_attempts: list[dict[str, Any]] = []
        self.refund_objects: list[dict[str, Any]] = []
        self._events = 0

    def choose_card(self, number: str) -> None:
        """Pick the card the next hosted setup session saves."""
        if number not in TEST_CARDS:
            raise UnknownTestCard(number)
        self._next_card = number

    def fail_next_payment_intents(self, count: int) -> None:
        """Return a server error for the next `count` charge attempts."""
        self._fail_next = max(int(count), 0)

    # -- Inspection --------------------------------------------------------

    @property
    def charged_cents(self) -> int:
        return sum(int(item["amount"]) for item in self.charges)

    @property
    def refunded_cents(self) -> int:
        return sum(
            int(item["amount"])
            for item in self.refund_objects
            if item.get("status") == "succeeded"
        )

    def snapshot(self) -> dict[str, Any]:
        """Return the state the acceptance report reads."""
        return {
            "chargedCents": self.charged_cents,
            "refundedCents": self.refunded_cents,
            "chargesCreated": len(self.charges),
            "refundsCreated": len(self.refund_objects),
            "charges": [dict(item) for item in self.charges],
            "refunds": [dict(item) for item in self.refund_objects],
            "paymentIntentAttempts": [dict(item) for item in self.payment_intent_attempts],
            "refundAttempts": [dict(item) for item in self.refund_attempts],
            "sessions": [dict(item) for item in self._sessions.values()],
            "paymentIntents": [dict(item) for item in self._payment_intents.values()],
            "testCards": {
                number: {
                    "label": card.label,
                    "behaviour": card.behaviour,
                }
                for number, card in TEST_CARDS.items()
            },
        }

    def event_for(self, payment_intent_id: str, outcome: str) -> dict[str, Any]:
        """Complete or abandon a challenged payment and return Stripe's event."""
        payment = self._payment_intents.get(payment_intent_id)
        if payment is None:
            raise KeyError(payment_intent_id)
        if payment.get("status") != "requires_action":
            raise ValueError("the payment is not waiting on authentication")
        self._events += 1
        if outcome == "complete":
            payment["status"] = "succeeded"
            payment["amount_received"] = payment["amount"]
            self.charges.append(
                {
                    "id": payment["id"],
                    "amount": payment["amount"],
                    "currency": payment["currency"],
                    "card": payment["card"],
                    "status": "succeeded",
                }
            )
            return self._event("payment_intent.succeeded", payment)
        if outcome == "abandon":
            payment["status"] = "canceled"
            payment["cancellation_reason"] = "abandoned"
            payment["amount_received"] = 0
            return self._event("payment_intent.canceled", payment)
        raise ValueError(f"unknown authentication outcome: {outcome}")

    # -- Transport ---------------------------------------------------------

    def handle(self, request: httpx.Request) -> httpx.Response:
        """Answer one Stripe API call made by the connector adapter."""
        authorization = request.headers.get("Authorization", "")
        if authorization != f"Bearer {self._secret_key}":
            return _error(401, "authentication_error", "Invalid API key.")
        if request.headers.get("Stripe-Version") != API_VERSION:
            return _error(400, "invalid_request_error", "Wrong Stripe-Version.")
        path = request.url.path
        method = request.method
        if method == "POST" and path == "/v1/checkout/sessions":
            return self._create_session(request)
        if method == "GET" and path.startswith("/v1/checkout/sessions/"):
            return self._read_session(path.rsplit("/", 1)[-1])
        if method == "POST" and path.startswith("/v1/customers/"):
            return self._update_customer(request, path.rsplit("/", 1)[-1])
        if method == "GET" and path.startswith("/v1/customers/"):
            return self._read_customer(path.rsplit("/", 1)[-1])
        if method == "POST" and path == "/v1/payment_intents":
            return self._create_payment_intent(request)
        if method == "GET" and path.startswith("/v1/payment_intents/"):
            return self._read_payment_intent(path.rsplit("/", 1)[-1])
        if method == "POST" and path == "/v1/refunds":
            return self._create_refund(request)
        return _error(404, "invalid_request_error", f"No such route: {method} {path}")

    # -- Checkout setup ----------------------------------------------------

    def _create_session(self, request: httpx.Request) -> httpx.Response:
        form = _form(request)
        session_id = self._identifier("cs_test")
        self._sessions[session_id] = {
            "id": session_id,
            "status": "open",
            "card": self._next_card,
            "successUrl": form.get("success_url", [""])[0],
            "cancelUrl": form.get("cancel_url", [""])[0],
            "url": f"https://checkout.stripe.com/c/pay/{session_id}",
        }
        return httpx.Response(
            200,
            json={
                "id": session_id,
                "object": "checkout.session",
                "status": "open",
                "url": self._sessions[session_id]["url"],
            },
        )

    def _read_session(self, session_id: str) -> httpx.Response:
        session = self._sessions.get(session_id)
        if session is None:
            return _error(404, "invalid_request_error", "No such checkout session.")
        if session["status"] == "open":
            session["status"] = "complete"
            session["customerId"] = self._identifier("cus_test")
            payment_method = self._payment_method(session["card"])
            session["paymentMethodId"] = payment_method["id"]
            self._customers[session["customerId"]] = {
                "id": session["customerId"],
                "paymentMethodId": payment_method["id"],
            }
        payment_method = self._payment_methods.get(session["paymentMethodId"], {})
        return httpx.Response(
            200,
            json={
                "id": session_id,
                "object": "checkout.session",
                "status": "complete",
                "customer": session["customerId"],
                "setup_intent": {
                    "id": f"seti_test_{session_id.rsplit('_', 1)[-1]}",
                    "object": "setup_intent",
                    "status": "succeeded",
                    "customer": session["customerId"],
                    "payment_method": payment_method,
                },
            },
        )

    def _update_customer(self, request: httpx.Request, customer_id: str) -> httpx.Response:
        customer = self._customers.get(customer_id)
        if customer is None:
            return _error(404, "invalid_request_error", "No such customer.")
        form = _form(request)
        payment_method_id = form.get(
            "invoice_settings[default_payment_method]", [customer["paymentMethodId"]]
        )[0]
        customer["paymentMethodId"] = payment_method_id
        return httpx.Response(200, json={"id": customer_id, "object": "customer"})

    def _read_customer(self, customer_id: str) -> httpx.Response:
        customer = self._customers.get(customer_id)
        if customer is None:
            return _error(404, "invalid_request_error", "No such customer.")
        payment_method = self._payment_methods.get(customer["paymentMethodId"])
        return httpx.Response(
            200,
            json={
                "id": customer_id,
                "object": "customer",
                "invoice_settings": {"default_payment_method": payment_method},
            },
        )

    def _payment_method(self, number: str) -> dict[str, Any]:
        card = TEST_CARDS[number]
        payment_method_id = self._identifier("pm_test")
        payment_method = {
            "id": payment_method_id,
            "object": "payment_method",
            "type": "card",
            "card": {
                "brand": "visa",
                "last4": card.last4,
                "exp_month": 1,
                "exp_year": 2035,
                "number": number,
            },
        }
        self._payment_methods[payment_method_id] = payment_method
        return payment_method

    # -- Charges -----------------------------------------------------------

    def _create_payment_intent(self, request: httpx.Request) -> httpx.Response:
        key = request.headers.get("Idempotency-Key")
        if not key:
            return _error(400, "invalid_request_error", "Idempotency-Key is required.")
        if self._fail_next > 0:
            self._fail_next -= 1
            form = _form(request)
            self.payment_intent_attempts.append(
                {
                    "idempotencyKey": key,
                    "amount": int(form.get("amount", ["0"])[0]),
                    "card": None,
                    "outcome": "server_error",
                }
            )
            return _error(500, "api_error", "Stripe had a temporary problem.")
        recorded = self._idempotency.get(f"charge:{key}")
        if recorded is not None:
            status, body = recorded
            return httpx.Response(status, json=json.loads(json.dumps(body)))

        form = _form(request)
        amount = int(form.get("amount", ["0"])[0])
        currency = form.get("currency", ["usd"])[0]
        customer_id = form.get("customer", [""])[0]
        payment_method_id = form.get("payment_method", [""])[0]
        payment_method = self._payment_methods.get(payment_method_id)
        if payment_method is None:
            return _error(404, "invalid_request_error", "No such payment method.")
        card = TEST_CARDS[payment_method["card"]["number"]]
        attempt = {
            "idempotencyKey": key,
            "amount": amount,
            "currency": currency,
            "card": card.number,
            "customer": customer_id,
            "outcome": None,
        }
        self.payment_intent_attempts.append(attempt)

        if card.behaviour == "decline":
            attempt["outcome"] = "declined"
            attempt["declineCode"] = card.decline_code
            return httpx.Response(
                402,
                json={
                    "error": {
                        "type": "card_error",
                        "code": card.error_code,
                        "decline_code": card.decline_code,
                        "message": "Your card was declined.",
                    }
                },
            )

        payment_intent_id = self._identifier("pi_test")
        created = int(time.time())
        payment: dict[str, Any] = {
            "id": payment_intent_id,
            "object": "payment_intent",
            "amount": amount,
            "currency": currency,
            "customer": customer_id,
            "payment_method": payment_method_id,
            "card": card.number,
            "created": created,
            "metadata": {
                "merchant": form.get("metadata[merchant]", [""])[0],
                "umbraRail": "purchase",
            },
        }
        if card.behaviour == "sca":
            attempt["outcome"] = "requires_action"
            payment["status"] = "requires_action"
            payment["next_action"] = {
                "type": "redirect_to_url",
                "redirect_to_url": {
                    "url": f"https://hooks.stripe.com/3ds/authenticate/{payment_intent_id}",
                    "return_url": "http://localhost:3000/activity",
                },
            }
        else:
            attempt["outcome"] = "succeeded"
            payment["status"] = "succeeded"
            payment["amount_received"] = amount
            if card.behaviour == "disputed":
                payment["disputed"] = True
                payment["disputeReason"] = "fraudulent"
            self.charges.append(
                {
                    "id": payment_intent_id,
                    "amount": amount,
                    "currency": currency,
                    "card": card.number,
                    "status": "succeeded",
                }
            )
        self._payment_intents[payment_intent_id] = payment
        self._idempotency[f"charge:{key}"] = (200, payment)
        return httpx.Response(200, json=payment)

    def _read_payment_intent(self, payment_intent_id: str) -> httpx.Response:
        payment = self._payment_intents.get(payment_intent_id)
        if payment is None:
            return _error(404, "invalid_request_error", "No such payment intent.")
        return httpx.Response(200, json=payment)

    # -- Refunds -----------------------------------------------------------

    def _create_refund(self, request: httpx.Request) -> httpx.Response:
        key = request.headers.get("Idempotency-Key")
        if not key:
            return _error(400, "invalid_request_error", "Idempotency-Key is required.")
        recorded = self._idempotency.get(f"refund:{key}")
        if recorded is not None:
            status, body = recorded
            return httpx.Response(status, json=json.loads(json.dumps(body)))
        form = _form(request)
        payment_intent_id = form.get("payment_intent", [""])[0]
        attempt = {"idempotencyKey": key, "paymentIntent": payment_intent_id}
        self.refund_attempts.append(attempt)
        payment = self._payment_intents.get(payment_intent_id)
        if payment is None:
            attempt["outcome"] = "not_found"
            return _error(
                404,
                "invalid_request_error",
                "No such payment intent.",
                code="resource_missing",
            )
        if payment.get("disputed"):
            attempt["outcome"] = "charge_disputed"
            return _error(
                400,
                "invalid_request_error",
                "The charge is disputed.",
                code="charge_disputed",
            )
        if payment.get("refunded"):
            attempt["outcome"] = "charge_already_refunded"
            return _error(
                400,
                "invalid_request_error",
                "Charge has already been refunded.",
                code="charge_already_refunded",
            )
        refund = {
            "id": self._identifier("re_test"),
            "object": "refund",
            "status": "succeeded",
            "amount": payment["amount"],
            "currency": payment["currency"],
            "payment_intent": payment_intent_id,
        }
        attempt["outcome"] = "succeeded"
        payment["refunded"] = True
        self._refunds[refund["id"]] = refund
        self.refund_objects.append(refund)
        self._idempotency[f"refund:{key}"] = (200, refund)
        return httpx.Response(200, json=refund)

    # -- Helpers -----------------------------------------------------------

    def _identifier(self, prefix: str) -> str:
        self._counter += 1
        return f"{prefix}_{self._counter}"

    def _event(self, event_type: str, obj: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": f"evt_test_{self._events}",
            "object": "event",
            "type": event_type,
            "created": int(time.time()),
            "data": {"object": obj},
        }

    def close(self) -> None:
        """Keep the fixture's shape symmetrical; no resource is held."""


def _form(request: httpx.Request) -> dict[str, list[str]]:
    return parse_qs(request.content.decode("utf-8"), keep_blank_values=True)


def _error(
    status: int, kind: str, message: str, *, code: str | None = None
) -> httpx.Response:
    error: dict[str, Any] = {"type": kind, "message": message}
    if code is not None:
        error["code"] = code
    return httpx.Response(status, json={"error": error})


__all__ = [
    "API_VERSION",
    "DEFAULT_CARD",
    "TEST_CARDS",
    "StripeTestMode",
    "TestCard",
    "UnknownTestCard",
]
