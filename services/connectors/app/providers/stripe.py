"""Stripe purchase and refund adapter (C-006, FEAT-006, NFR-039, NFR-040).

Stripe is the purchase rail only. Consent is Stripe's hosted payment-method
setup: the adapter creates a Checkout Session in setup mode, the owner saves a
card at Stripe, and the callback records the Customer and PaymentMethod ids as
the grant. Card data never enters this process, so the connector holds only the
saved-method reference in the vault (SAQ A, NFR-039).

The adapter declares exactly three capabilities: read the saved payment method,
charge an allowed amount, and refund a charge. A declined charge is a typed
failed result and is never retried. A challenged charge returns ``authenticating``
with Stripe's hosted step and no captured charge; only Stripe's confirmation
(``payment_intent.succeeded``) makes it executed (NFR-040). A refund reports
``undone`` only after Stripe's own object says it succeeded.

Webhook signatures are verified over the exact raw body with the account's
signing secret before the payload is parsed. The provider API version is pinned
in ``STRIPE_API_VERSION``.
"""

from __future__ import annotations

import hashlib
import hmac
import json
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import quote, urlsplit

import httpx
from pydantic import SecretStr

from app.config import ProviderCredentials
from app.providers.base import (
    CapabilitySpec,
    HttpAdapter,
    ProviderCallError,
    ProviderEvent,
    ProviderExecution,
    ProviderRuntime,
    ProviderUndo,
    TokenBundle,
    utcnow,
)

# Pinned Stripe API version; every request carries it in Stripe-Version.
STRIPE_API_VERSION = "2026-11-18.endive"

API_BASE = "https://api.stripe.com/v1"
CHECKOUT_SESSIONS_ENDPOINT = f"{API_BASE}/checkout/sessions"
CUSTOMERS_ENDPOINT = f"{API_BASE}/customers"
PAYMENT_INTENTS_ENDPOINT = f"{API_BASE}/payment_intents"
REFUNDS_ENDPOINT = f"{API_BASE}/refunds"

# Capability scope tokens recorded on the Connection. A Stripe grant carries
# these three and no others (FEAT-006).
PAYMENT_METHOD_SCOPE = "stripe.payment_method.read"
CHARGE_SCOPE = "stripe.charge"
REFUND_SCOPE = "stripe.refund"
CAPABILITY_SCOPES = (PAYMENT_METHOD_SCOPE, CHARGE_SCOPE, REFUND_SCOPE)

CAPABILITIES: dict[str, CapabilitySpec] = {
    "read_payment_method": CapabilitySpec(
        category="read_payment_method", scopes=(PAYMENT_METHOD_SCOPE,)
    ),
    "purchase": CapabilitySpec(category="purchase", scopes=(CHARGE_SCOPE,)),
    "refund": CapabilitySpec(category="refund", scopes=(REFUND_SCOPE,)),
}

# A saved card is a durable grant with no access-token lifetime to refresh.
# Reconnect replaces it when the card expires or the owner revokes it.
GRANT_LIFETIME = timedelta(days=3650)

# Stripe cancels an uncaptured PaymentIntent seven days after creation, so a
# challenge cannot be completed after that point.
AUTHENTICATION_WINDOW = timedelta(days=7)

# The tolerance Stripe documents for a webhook timestamp, in seconds.
WEBHOOK_TOLERANCE_SECONDS = 300

_AUTHENTICATION_CODES = {
    "authentication_failure",
    "payment_intent_authentication_failure",
}

_REFUND_ERROR_CODES = {
    "charge_already_refunded",
    "charge_disputed",
    "payment_intent_unexpected_state",
}

_KIND_REASONS = {
    "authorization_granted": "The payment method was saved.",
    "grant_revoked": "The Stripe customer was removed.",
    "payment_method_expired": "The saved payment method is no longer available.",
    "payment_succeeded": "Stripe confirmed the payment.",
    "payment_failed": "The payment did not complete.",
    "authentication_abandoned": "Authentication was not completed.",
    "authentication_expired": "The authentication step expired.",
    "refund_succeeded": "Stripe confirmed the refund.",
    "refund_failed": "Stripe did not complete the refund.",
    "dispute_opened": "The card issuer opened a dispute.",
}


class StripeAdapter(HttpAdapter):
    """Stripe hosted consent, charge, refund, and webhook verification."""

    provider = "stripe"
    api_version = STRIPE_API_VERSION
    capabilities = CAPABILITIES

    def __init__(
        self,
        credentials: ProviderCredentials | None,
        *,
        webhook_secret: SecretStr | None = None,
        return_url: str | None = None,
        runtime: ProviderRuntime | None = None,
        webhook_tolerance_seconds: int = WEBHOOK_TOLERANCE_SECONDS,
    ) -> None:
        super().__init__(runtime)
        self._credentials = credentials
        self._webhook_secret = webhook_secret
        # Where the owner's browser returns after Stripe's hosted step. It is a
        # deployment client origin, never a provider credential.
        self._return_url = return_url
        self._webhook_tolerance_seconds = webhook_tolerance_seconds

    def configured(self) -> bool:
        return self._credentials is not None

    def authorization_url(
        self,
        *,
        state: str,
        code_challenge: str,
        redirect_uri: str,
        scopes: tuple[str, ...],
    ) -> str:
        # Stripe consent is a server-created hosted session, not a URL that can
        # be built from the request; ``begin_authorization`` performs the call.
        raise ProviderCallError(
            code="unsupported_action",
            detail="Stripe consent is started through a hosted setup session.",
            retryable=False,
        )

    async def begin_authorization(
        self,
        *,
        state: str,
        code_challenge: str,
        redirect_uri: str,
        scopes: tuple[str, ...],
    ) -> str:
        """Create the Stripe-hosted payment-method setup session."""
        credentials = self._require_credentials()
        success_url = _with_query(
            credentials.redirect_uri,
            f"state={quote(state, safe='')}&code={{CHECKOUT_SESSION_ID}}",
        )
        cancel_url = _with_query(
            credentials.redirect_uri,
            f"state={quote(state, safe='')}&error=access_denied",
        )
        response = await self._request(
            "POST",
            CHECKOUT_SESSIONS_ENDPOINT,
            headers=self._headers(_internal_key("setup-session", state)),
            data={
                "mode": "setup",
                "payment_method_types[0]": "card",
                "customer_creation": "always",
                "success_url": success_url,
                "cancel_url": cancel_url,
            },
        )
        payload = _json(response)
        url = payload.get("url")
        if not isinstance(url, str) or not url:
            raise ProviderCallError(
                code="provider_rejected",
                detail="Stripe did not return a setup page.",
                retryable=False,
            )
        return url

    async def exchange_code(
        self,
        *,
        code: str,
        code_verifier: str,
        redirect_uri: str,
    ) -> TokenBundle:
        """Resolve a completed setup session into the saved-method grant.

        Stripe has no authorization code or PKCE verifier; the callback carries
        the Checkout Session id, and the session's completed SetupIntent names
        the Customer and PaymentMethod that become the grant.
        """
        response = await self._request(
            "GET",
            f"{CHECKOUT_SESSIONS_ENDPOINT}/{quote(code, safe='')}"
            "?expand%5B%5D=setup_intent.payment_method",
            headers=self._headers(),
            accept_statuses=frozenset({404}),
        )
        if response.status_code == 404:
            raise ProviderCallError(
                code="provider_rejected",
                detail="Stripe did not recognise the setup session.",
                retryable=False,
            )
        payload = _json(response)
        if payload.get("status") != "complete":
            raise ProviderCallError(
                code="provider_rejected",
                detail="The payment method setup did not complete.",
                retryable=False,
            )
        setup_intent = payload.get("setup_intent")
        if not isinstance(setup_intent, dict) or setup_intent.get("status") != "succeeded":
            raise ProviderCallError(
                code="provider_rejected",
                detail="The payment method setup did not complete.",
                retryable=False,
            )
        customer_id = _reference(payload.get("customer")) or _reference(
            setup_intent.get("customer")
        )
        payment_method_id = _reference(setup_intent.get("payment_method"))
        if customer_id is None or payment_method_id is None:
            raise ProviderCallError(
                code="provider_rejected",
                detail="Stripe did not return the saved payment method.",
                retryable=False,
            )
        await self._set_default_payment_method(customer_id, payment_method_id, code=code)
        return TokenBundle(
            access_token=customer_id,
            refresh_token=payment_method_id,
            expires_at=utcnow() + GRANT_LIFETIME,
            scopes=CAPABILITY_SCOPES,
            token_type="StripeCustomer",
        )

    async def refresh(self, *, refresh_token: str) -> TokenBundle:
        # A saved card is not refreshed. A payment method Stripe reports as
        # expired or detached marks the grant unusable and the owner reconnects.
        raise ProviderCallError(
            code="provider_rejected",
            detail="A saved Stripe payment method is not refreshed; reconnect to replace it.",
            retryable=False,
        )

    async def revoke(self, *, access_token: str, refresh_token: str | None) -> None:
        """Remove the saved customer and every payment method attached to it."""
        await self._request(
            "DELETE",
            f"{CUSTOMERS_ENDPOINT}/{quote(access_token, safe='')}",
            headers=self._headers(_internal_key("revoke", access_token)),
            accept_statuses=frozenset({404}),
        )

    async def execute(
        self,
        *,
        category: str,
        parameters: Mapping[str, Any],
        access_token: str,
        idempotency_key: str | None = None,
    ) -> ProviderExecution:
        if category != "purchase":
            return ProviderExecution(
                status="failed",
                reversible=False,
                failure_code="unsupported_action",
                failure_reason="This provider only charges purchases.",
            )
        merchant = _required_text(parameters, "merchant")
        amount_cents = _required_amount(parameters, "amountCents")
        currency = _required_currency(parameters, "currency")
        key = _require_idempotency_key(idempotency_key)

        payment_method_id = await self._default_payment_method(access_token)
        if payment_method_id is None:
            return ProviderExecution(
                status="failed",
                reversible=False,
                failure_code="payment_method_expired",
                failure_reason="The saved payment method is no longer available.",
            )

        data = {
            "amount": str(amount_cents),
            "currency": currency.lower(),
            "customer": access_token,
            "payment_method": payment_method_id,
            "confirm": "true",
            "metadata[merchant]": merchant,
            "metadata[umbraRail]": "purchase",
        }
        if self._return_url:
            # Stripe needs a browser return target to produce a hosted
            # authentication step; without one a challenge has no redirect.
            data["return_url"] = self._return_url
        response = await self._request(
            "POST",
            PAYMENT_INTENTS_ENDPOINT,
            headers=self._headers(key),
            data=data,
            accept_statuses=frozenset({402}),
        )
        if response.status_code == 402:
            return _declined(response)

        payload = _json(response)
        status = payload.get("status")
        reference = _reference(payload.get("id"))
        if status in {"succeeded", "requires_capture"}:
            return ProviderExecution(
                status="executed",
                external_reference=reference,
                reversible=True,
            )
        if status == "requires_action":
            handoff = _authentication_step(payload)
            if handoff is None:
                return ProviderExecution(
                    status="failed",
                    reversible=False,
                    failure_code="provider_rejected",
                    failure_reason="Stripe did not return an authentication step.",
                )
            authentication_url, expires_at = handoff
            return ProviderExecution(
                status="authenticating",
                external_reference=reference,
                reversible=False,
                authentication_url=authentication_url,
                authentication_expires_at=expires_at,
            )
        if status == "requires_payment_method":
            error = payload.get("last_payment_error")
            if isinstance(error, dict):
                return _declined_payload(error)
            return _payment_failure("provider_rejected")
        if status == "processing":
            # Not captured and not confirmed; the payment_succeeded webhook is
            # the only event that may report success (NFR-040).
            return ProviderExecution(
                status="failed",
                reversible=False,
                failure_code="provider_rejected",
                failure_reason="Stripe is still processing the payment.",
            )
        return _payment_failure("provider_rejected")

    async def undo(
        self,
        *,
        category: str,
        external_reference: str,
        access_token: str,
        idempotency_key: str | None = None,
    ) -> ProviderUndo:
        if category != "purchase":
            return ProviderUndo(
                status="failed",
                failure_code="unsupported_action",
                failure_reason="A Stripe grant only reverses a purchase.",
            )
        if not external_reference:
            raise ProviderCallError(
                code="invalid_parameters",
                detail="A refund needs the payment it reverses.",
                retryable=False,
            )
        key = _require_idempotency_key(idempotency_key)
        response = await self._request(
            "POST",
            REFUNDS_ENDPOINT,
            headers=self._headers(key),
            data={"payment_intent": external_reference},
            accept_statuses=frozenset({400, 404}),
        )
        if response.status_code in {400, 404}:
            return _refund_failure(response)
        payload = _json(response)
        status = payload.get("status")
        if status == "succeeded":
            return ProviderUndo(
                status="undone",
                undo_reference=_reference(payload.get("id")),
            )
        if status in {"pending", "requires_action"}:
            # Stripe has not confirmed; the action stays executed until it does.
            return ProviderUndo(
                status="failed",
                failure_code="refund_rejected",
                failure_reason="Stripe has not confirmed the refund yet.",
            )
        return ProviderUndo(
            status="failed",
            failure_code="refund_rejected",
            failure_reason="Stripe did not complete the refund.",
        )

    async def authentication_handoff(
        self,
        *,
        external_reference: str,
        access_token: str,
    ) -> ProviderExecution:
        """Resume the Stripe-hosted step for a challenged payment."""
        response = await self._request(
            "GET",
            f"{PAYMENT_INTENTS_ENDPOINT}/{quote(external_reference, safe='')}",
            headers=self._headers(),
            accept_statuses=frozenset({404}),
        )
        if response.status_code == 404:
            raise ProviderCallError(
                code="provider_rejected",
                detail="Stripe no longer holds this payment.",
                retryable=False,
            )
        payload = _json(response)
        handoff = (
            _authentication_step(payload)
            if payload.get("status") == "requires_action"
            else None
        )
        if handoff is None:
            raise ProviderCallError(
                code="not_authenticating",
                detail="The payment does not require authentication.",
                retryable=False,
            )
        authentication_url, expires_at = handoff
        return ProviderExecution(
            status="authenticating",
            external_reference=_reference(payload.get("id")),
            reversible=False,
            authentication_url=authentication_url,
            authentication_expires_at=expires_at,
        )

    async def verify_webhook(self, *, raw_body: bytes, signature: str | None) -> bool:
        """Verify Stripe-Signature over the exact raw body (C-006).

        The header is ``t=<unix>,v1=<hex>[,v1=<hex>]``. Every ``v1`` value is
        compared in constant time so a rotated signing secret is accepted while
        the old one is still valid; the timestamp must be inside the tolerance.
        """
        secret = self._webhook_secret
        if secret is None or not signature or not raw_body:
            return False
        timestamp, candidates = _parse_signature(signature)
        if timestamp is None or not candidates:
            return False
        if abs(int(utcnow().timestamp()) - timestamp) > self._webhook_tolerance_seconds:
            return False
        expected = hmac.new(
            secret.get_secret_value().encode("utf-8"),
            f"{timestamp}.".encode("ascii") + raw_body,
            hashlib.sha256,
        ).hexdigest()
        return any(hmac.compare_digest(expected, candidate) for candidate in candidates)

    def parse_webhook(self, *, raw_body: bytes) -> ProviderEvent:
        payload = _decode_body(raw_body)
        event_type = payload.get("type")
        data = payload.get("data")
        obj = data.get("object") if isinstance(data, dict) else None
        if not isinstance(event_type, str) or not isinstance(obj, dict):
            raise ValueError("The Stripe notification has no event type or object.")
        kind = _event_kind(event_type, obj)
        return ProviderEvent(
            provider="stripe",
            kind=kind,
            occurred_at=_event_time(payload.get("created")),
            connection_id=_metadata_connection(obj),
            external_reference=_event_reference(event_type, obj),
            reason=_event_reason(kind, obj)[:300],
        )

    async def _set_default_payment_method(
        self, customer_id: str, payment_method_id: str, *, code: str
    ) -> None:
        await self._request(
            "POST",
            f"{CUSTOMERS_ENDPOINT}/{quote(customer_id, safe='')}",
            headers=self._headers(
                _internal_key("default-payment-method", customer_id, payment_method_id)
            ),
            data={"invoice_settings[default_payment_method]": payment_method_id},
        )

    async def _default_payment_method(self, customer_id: str) -> str | None:
        """Read the saved payment method and prove it can still be charged."""
        response = await self._request(
            "GET",
            f"{CUSTOMERS_ENDPOINT}/{quote(customer_id, safe='')}"
            "?expand%5B%5D=invoice_settings.default_payment_method",
            headers=self._headers(),
            accept_statuses=frozenset({404}),
        )
        if response.status_code == 404:
            return None
        payload = _json(response)
        invoice_settings = payload.get("invoice_settings")
        default = (
            invoice_settings.get("default_payment_method")
            if isinstance(invoice_settings, dict)
            else None
        )
        if isinstance(default, dict):
            if default.get("object") == "payment_method" and default.get("type") not in {
                None,
                "card",
            }:
                return None
            if _card_expired(default.get("card")):
                return None
            return _reference(default.get("id"))
        return _reference(default)

    def _headers(self, idempotency_key: str | None = None) -> dict[str, str]:
        credentials = self._require_credentials()
        headers = {
            "Authorization": f"Bearer {credentials.client_secret.get_secret_value()}",
            "Stripe-Version": STRIPE_API_VERSION,
        }
        if idempotency_key is not None:
            headers["Idempotency-Key"] = idempotency_key
        return headers

    def _require_credentials(self) -> ProviderCredentials:
        if self._credentials is None:
            raise ProviderCallError(
                code="provider_unavailable",
                detail="The Stripe connection is not configured.",
                retryable=False,
            )
        return self._credentials


def _json(response: httpx.Response) -> Mapping[str, Any]:
    try:
        payload = response.json()
    except ValueError as exc:
        raise ProviderCallError(
            code="provider_rejected",
            detail="Stripe returned a malformed response.",
            retryable=False,
        ) from exc
    if not isinstance(payload, dict):
        raise ProviderCallError(
            code="provider_rejected",
            detail="Stripe returned a malformed response.",
            retryable=False,
        )
    return payload


def _with_query(url: str, query: str) -> str:
    parts = urlsplit(url)
    joiner = "&" if parts.query else "?"
    return f"{url}{joiner}{query}"


def _parse_signature(header: str) -> tuple[int | None, list[str]]:
    timestamp: int | None = None
    candidates: list[str] = []
    for item in header.split(","):
        key, _, value = item.partition("=")
        key = key.strip()
        value = value.strip()
        if key == "t":
            try:
                timestamp = int(value)
            except ValueError:
                return None, []
        elif key == "v1" and value:
            candidates.append(value)
    return timestamp, candidates


def _decode_body(raw_body: bytes) -> dict[str, Any]:
    try:
        payload = json.loads(raw_body)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError("The Stripe notification body is not JSON.") from exc
    if not isinstance(payload, dict):
        raise ValueError("The Stripe notification body is not an object.")
    return payload


def _event_kind(event_type: str, obj: Mapping[str, Any]) -> str:
    if event_type == "payment_intent.succeeded":
        return "payment_succeeded"
    if event_type == "payment_intent.payment_failed":
        error = obj.get("last_payment_error")
        code = str(error.get("code") or "") if isinstance(error, dict) else ""
        if code in _AUTHENTICATION_CODES:
            return "authentication_abandoned"
        return "payment_failed"
    if event_type == "payment_intent.canceled":
        if obj.get("cancellation_reason") == "abandoned":
            return "authentication_abandoned"
        return "payment_failed"
    if event_type == "setup_intent.succeeded":
        return "authorization_granted"
    if event_type == "setup_intent.setup_failed":
        return "payment_failed"
    if event_type == "payment_method.detached":
        return "payment_method_expired"
    if event_type == "customer.deleted":
        return "grant_revoked"
    if event_type == "charge.refunded":
        return "refund_succeeded"
    if event_type == "refund.failed":
        return "refund_failed"
    if event_type in {"refund.updated", "charge.refund.updated"}:
        status = obj.get("status")
        if status == "succeeded":
            return "refund_succeeded"
        if status in {"failed", "canceled"}:
            return "refund_failed"
        raise ValueError("The Stripe refund notification has no final state.")
    if event_type == "charge.dispute.created":
        return "dispute_opened"
    raise ValueError("The Stripe notification has no known lifecycle kind.")


def _event_reference(event_type: str, obj: Mapping[str, Any]) -> str | None:
    if event_type == "charge.refunded" or event_type.startswith("refund."):
        return (
            _reference(obj.get("payment_intent"))
            or _reference(obj.get("charge"))
            or _reference(obj.get("id"))
        )
    if event_type == "charge.refund.updated":
        return _reference(obj.get("payment_intent")) or _reference(obj.get("charge"))
    return _reference(obj.get("id"))


def _event_time(value: Any) -> datetime:
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(float(value), tz=UTC)
    return utcnow()


def _metadata_connection(obj: Mapping[str, Any]) -> str | None:
    metadata = obj.get("metadata")
    if not isinstance(metadata, dict):
        return None
    return _reference(metadata.get("connectionId"))


def _event_reason(kind: str, obj: Mapping[str, Any]) -> str:
    if kind == "payment_failed":
        error = obj.get("last_payment_error")
        if isinstance(error, dict):
            return _decline_reason(
                str(error.get("code") or ""), str(error.get("decline_code") or "")
            )[1]
    return _KIND_REASONS[kind]


def _authentication_step(
    payload: Mapping[str, Any],
) -> tuple[str, datetime] | None:
    next_action = payload.get("next_action")
    if not isinstance(next_action, dict):
        return None
    redirect = next_action.get("redirect_to_url")
    if not isinstance(redirect, dict):
        return None
    url = redirect.get("url")
    if not isinstance(url, str) or not url:
        return None
    created = payload.get("created")
    started = (
        datetime.fromtimestamp(float(created), tz=UTC)
        if isinstance(created, (int, float))
        else utcnow()
    )
    return url, started + AUTHENTICATION_WINDOW


def _declined(response: httpx.Response) -> ProviderExecution:
    try:
        payload = response.json()
    except ValueError:
        return _payment_failure("provider_rejected")
    error = payload.get("error") if isinstance(payload, dict) else None
    if not isinstance(error, dict):
        return _payment_failure("provider_rejected")
    return _declined_payload(error)


def _declined_payload(error: Mapping[str, Any]) -> ProviderExecution:
    code = str(error.get("code") or "")
    decline_code = str(error.get("decline_code") or "")
    failure_code, reason = _decline_reason(code, decline_code)
    return _payment_failure(failure_code, reason)


def _payment_failure(
    failure_code: str, failure_reason: str | None = None
) -> ProviderExecution:
    return ProviderExecution(
        status="failed",
        reversible=False,
        failure_code=failure_code,
        failure_reason=failure_reason or _failure_reason(failure_code),
    )


def _failure_reason(failure_code: str) -> str:
    if failure_code == "insufficient_funds":
        return "The payment method has insufficient funds."
    if failure_code == "payment_method_expired":
        return "The saved payment method has expired."
    if failure_code == "authentication_abandoned":
        return "Authentication was not completed."
    if failure_code == "declined":
        return "The card issuer declined the payment."
    if failure_code == "invalid_parameters":
        return "Stripe rejected the payment details."
    return "Stripe could not complete the payment."


def _decline_reason(code: str, decline_code: str) -> tuple[str, str]:
    effective = decline_code or code
    if code in _AUTHENTICATION_CODES or effective in _AUTHENTICATION_CODES:
        return "authentication_abandoned", _failure_reason("authentication_abandoned")
    if effective == "expired_card":
        return "payment_method_expired", _failure_reason("payment_method_expired")
    if effective == "insufficient_funds":
        return "insufficient_funds", _failure_reason("insufficient_funds")
    if code == "card_declined" or effective in {
        "card_declined",
        "do_not_honor",
        "fraudulent",
        "generic_decline",
        "incorrect_cvc",
        "incorrect_number",
        "invalid_cvc",
        "invalid_number",
        "lost_card",
        "not_permitted",
        "pickup_card",
        "restricted_card",
        "security_violation",
        "stolen_card",
        "transaction_not_allowed",
    }:
        return "declined", _failure_reason("declined")
    if code == "rate_limit":
        return "provider_unavailable", "Stripe could not complete the payment."
    if code.startswith("invalid_") or code in {
        "parameter_invalid_empty",
        "parameter_unknown",
    }:
        return "invalid_parameters", _failure_reason("invalid_parameters")
    return "provider_rejected", _failure_reason("provider_rejected")


def _refund_failure(response: httpx.Response) -> ProviderUndo:
    try:
        payload = response.json()
    except ValueError:
        return ProviderUndo(
            status="failed",
            failure_code="refund_rejected",
            failure_reason="Stripe rejected the refund.",
        )
    error = payload.get("error") if isinstance(payload, dict) else None
    code = str(error.get("code") or "") if isinstance(error, dict) else ""
    if response.status_code == 404 or code in _REFUND_ERROR_CODES:
        return ProviderUndo(
            status="failed",
            failure_code="not_refundable",
            failure_reason="Stripe will not refund this payment.",
        )
    return ProviderUndo(
        status="failed",
        failure_code="refund_rejected",
        failure_reason="Stripe rejected the refund.",
    )


def _require_idempotency_key(value: str | None) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ProviderCallError(
            code="invalid_parameters",
            detail="The action is missing its idempotency key.",
            retryable=False,
        )
    key = value.strip()
    if len(key) <= 255:
        return key
    return _internal_key("execution", key)


def _internal_key(*parts: str) -> str:
    digest = hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()
    return f"umbra-{digest}"


def _required_text(parameters: Mapping[str, Any], key: str) -> str:
    value = parameters.get(key)
    if (
        not isinstance(value, str)
        or not value.strip()
        or len(value.strip()) > 120
    ):
        raise ProviderCallError(
            code="invalid_parameters",
            detail="The action is missing a required parameter.",
            retryable=False,
        )
    return value.strip()


def _required_amount(parameters: Mapping[str, Any], key: str) -> int:
    value = parameters.get(key)
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ProviderCallError(
            code="invalid_parameters",
            detail="The action amount is not a positive integer.",
            retryable=False,
        )
    return value


def _required_currency(parameters: Mapping[str, Any], key: str) -> str:
    value = parameters.get(key)
    if (
        not isinstance(value, str)
        or len(value) != 3
        or not value.isalpha()
        or not value.isupper()
    ):
        raise ProviderCallError(
            code="invalid_parameters",
            detail="The action currency is not an ISO 4217 code.",
            retryable=False,
        )
    return value


def _card_expired(card: Any) -> bool:
    if not isinstance(card, dict):
        return False
    year = card.get("exp_year")
    month = card.get("exp_month")
    if not isinstance(year, int) or not isinstance(month, int):
        return False
    now = utcnow()
    return (year, month) < (now.year, now.month)


def _reference(value: Any) -> str | None:
    if isinstance(value, dict):
        identifier = value.get("id")
        return str(identifier) if isinstance(identifier, str) and identifier else None
    if isinstance(value, str) and value:
        return value
    return None


__all__ = [
    "AUTHENTICATION_WINDOW",
    "CAPABILITIES",
    "CAPABILITY_SCOPES",
    "STRIPE_API_VERSION",
    "StripeAdapter",
]