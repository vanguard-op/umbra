"""Google Gmail and Calendar adapter (C-006, FEAT-006).

The adapter knows Google's OAuth endpoints, Gmail send, Calendar event create
and delete, and the Pub/Sub OIDC JWT the API Gateway relays for a lifecycle
notification. Only this module names a Google request or response shape. The
provider API version is pinned in ``GOOGLE_API_VERSION``.
"""

from __future__ import annotations

import asyncio
import base64
import json
import time
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from email.message import EmailMessage
from typing import Any
from urllib.parse import urlencode

import httpx
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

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

GOOGLE_API_VERSION = "gmail-v1/calendar-v3"
GOOGLE_ISSUER = "https://accounts.google.com"
GOOGLE_JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"

AUTHORIZATION_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_ENDPOINT = "https://oauth2.googleapis.com/token"
REVOCATION_ENDPOINT = "https://oauth2.googleapis.com/revoke"
GMAIL_SEND_ENDPOINT = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"
CALENDAR_EVENTS_ENDPOINT = "https://www.googleapis.com/calendar/v3/calendars/primary/events"

# Minimum scopes per capability. ``oauth/scopes.py`` requests exactly the union
# of these values, never a provider default or another adapter's list.
CAPABILITIES: dict[str, CapabilitySpec] = {
    "messaging": CapabilitySpec(
        category="messaging",
        scopes=("https://www.googleapis.com/auth/gmail.send",),
    ),
    "scheduling": CapabilitySpec(
        category="scheduling",
        scopes=("https://www.googleapis.com/auth/calendar.events",),
    ),
}

_KNOWN_EVENT_KINDS = {
    "authorization_granted",
    "grant_revoked",
    "payment_method_expired",
    "payment_succeeded",
    "payment_failed",
    "authentication_completed",
    "authentication_abandoned",
    "authentication_expired",
    "refund_succeeded",
    "refund_failed",
    "dispute_opened",
}


class GoogleAdapter(HttpAdapter):
    """Google consent and Gmail/Calendar calls."""

    provider = "google"
    api_version = GOOGLE_API_VERSION
    capabilities = CAPABILITIES

    def __init__(
        self,
        credentials: ProviderCredentials | None,
        *,
        audience: str | None = None,
        issuer: str = GOOGLE_ISSUER,
        jwks_url: str = GOOGLE_JWKS_URL,
        jwks_cache_seconds: int = 3600,
        clock_skew_seconds: int = 60,
        runtime: ProviderRuntime | None = None,
    ) -> None:
        super().__init__(runtime)
        self._credentials = credentials
        self._audience = audience
        self._issuer = issuer
        self._jwks_url = jwks_url
        self._jwks_cache_seconds = jwks_cache_seconds
        self._clock_skew_seconds = clock_skew_seconds
        self._keys: dict[str, rsa.RSAPublicKey] = {}
        self._keys_expire_at = 0.0
        self._keys_lock = asyncio.Lock()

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
        credentials = self._require_credentials()
        parameters = {
            "response_type": "code",
            "client_id": credentials.client_id,
            "redirect_uri": redirect_uri,
            "scope": " ".join(scopes),
            "state": state,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
            "access_type": "offline",
            "prompt": "consent",
        }
        return f"{AUTHORIZATION_ENDPOINT}?{urlencode(parameters)}"

    async def exchange_code(
        self,
        *,
        code: str,
        code_verifier: str,
        redirect_uri: str,
    ) -> TokenBundle:
        credentials = self._require_credentials()
        response = await self._request(
            "POST",
            TOKEN_ENDPOINT,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "code_verifier": code_verifier,
                "client_id": credentials.client_id,
                "client_secret": credentials.client_secret.get_secret_value(),
                "redirect_uri": redirect_uri,
            },
        )
        return _token_bundle(_json(response))

    async def refresh(self, *, refresh_token: str) -> TokenBundle:
        credentials = self._require_credentials()
        response = await self._request(
            "POST",
            TOKEN_ENDPOINT,
            data={
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": credentials.client_id,
                "client_secret": credentials.client_secret.get_secret_value(),
            },
        )
        return _token_bundle(_json(response), fallback_refresh=refresh_token)

    async def revoke(self, *, access_token: str, refresh_token: str | None) -> None:
        # Google revokes either the access token or the refresh token; revoking
        # the refresh token removes the whole grant.
        token = refresh_token or access_token
        await self._request("POST", REVOCATION_ENDPOINT, data={"token": token})

    async def execute(
        self,
        *,
        category: str,
        parameters: Mapping[str, Any],
        access_token: str,
        idempotency_key: str | None = None,
    ) -> ProviderExecution:
        headers = {"Authorization": f"Bearer {access_token}"}
        if category == "messaging":
            recipient = _required(parameters, "recipient")
            subject = _required(parameters, "subject")
            body = _required(parameters, "body")
            message = EmailMessage()
            message["To"] = recipient
            message["Subject"] = subject
            message.set_content(body)
            raw = base64.urlsafe_b64encode(message.as_bytes()).decode("ascii")
            response = await self._request(
                "POST",
                GMAIL_SEND_ENDPOINT,
                headers=headers,
                json={"raw": raw},
            )
            message_id = _json(response).get("id")
            return ProviderExecution(
                status="executed",
                external_reference=str(message_id) if message_id else None,
                reversible=False,
            )
        if category == "scheduling":
            payload = _calendar_payload(parameters)
            response = await self._request(
                "POST",
                CALENDAR_EVENTS_ENDPOINT,
                headers=headers,
                json=payload,
            )
            event_id = _json(response).get("id")
            return ProviderExecution(
                status="executed",
                external_reference=str(event_id) if event_id else None,
                reversible=True,
            )
        return ProviderExecution(
            status="failed",
            reversible=False,
            failure_code="unsupported_action",
            failure_reason="This provider does not support the requested action.",
        )

    async def undo(
        self,
        *,
        category: str,
        external_reference: str,
        access_token: str,
        idempotency_key: str | None = None,
    ) -> ProviderUndo:
        if category == "scheduling":
            await self._request(
                "DELETE",
                f"{CALENDAR_EVENTS_ENDPOINT}/{external_reference}",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            return ProviderUndo(status="undone")
        return ProviderUndo(
            status="failed",
            failure_code="unsupported_action",
            failure_reason="A sent message cannot be recalled.",
        )

    async def verify_webhook(self, *, raw_body: bytes, signature: str | None) -> bool:
        """Verify the Pub/Sub push OIDC JWT (issuer, audience, expiry, RS256).

        Pub/Sub authenticates the push request with a Google-signed JWT in the
        Authorization header; the gateway only relays it. The body is not part
        of the signature, so this check proves the sender, not the payload's
        bytes (C-006 change request).
        """
        if not self._audience or not signature:
            return False
        token = _bearer_token(signature)
        if token is None:
            return False
        try:
            header, claims, signing_input, token_signature = _decode_jwt(token)
        except ValueError:
            return False
        if header.get("alg") != "RS256":
            return False
        key_id = header.get("kid")
        if not isinstance(key_id, str) or not key_id:
            return False
        if not self._claims_valid(claims):
            return False
        key = await self._key_for(key_id)
        if key is None:
            key = await self._key_for(key_id, force_refresh=True)
        if key is None:
            return False
        try:
            key.verify(token_signature, signing_input, padding.PKCS1v15(), hashes.SHA256())
        except InvalidSignature:
            return False
        return True

    def _claims_valid(self, claims: Mapping[str, Any]) -> bool:
        now = time.time()
        skew = self._clock_skew_seconds
        expires = claims.get("exp")
        if not isinstance(expires, (int, float)) or expires <= now - skew:
            return False
        issued = claims.get("iat")
        if isinstance(issued, (int, float)) and issued > now + skew:
            return False
        not_before = claims.get("nbf")
        if isinstance(not_before, (int, float)) and not_before > now + skew:
            return False
        issuers = {self._issuer, self._issuer.removeprefix("https://")}
        if claims.get("iss") not in issuers:
            return False
        audience = claims.get("aud")
        if isinstance(audience, list):
            return self._audience in audience
        return audience == self._audience

    async def _key_for(
        self, key_id: str, *, force_refresh: bool = False
    ) -> rsa.RSAPublicKey | None:
        async with self._keys_lock:
            if force_refresh or time.time() >= self._keys_expire_at or key_id not in self._keys:
                try:
                    await self._refresh_keys()
                except (ProviderCallError, ValueError):
                    return None
            return self._keys.get(key_id)

    async def _refresh_keys(self) -> None:
        response = await self._request("GET", self._jwks_url)
        payload = _json(response)
        keys = payload.get("keys")
        if not isinstance(keys, list):
            raise ValueError("The Google key set has no keys.")
        parsed: dict[str, rsa.RSAPublicKey] = {}
        for item in keys:
            if not isinstance(item, dict):
                continue
            key_id = item.get("kid")
            key = _public_key(item)
            if isinstance(key_id, str) and key is not None:
                parsed[key_id] = key
        if not parsed:
            raise ValueError("The Google key set has no usable keys.")
        self._keys = parsed
        self._keys_expire_at = time.time() + self._jwks_cache_seconds

    def parse_webhook(self, *, raw_body: bytes) -> ProviderEvent:
        payload = _decode_google_body(raw_body)
        kind = payload.get("kind") or payload.get("eventType") or payload.get("type")
        if kind not in _KNOWN_EVENT_KINDS:
            raise ValueError("The Google notification has no known lifecycle kind.")
        occurred_at = _parse_time(payload.get("occurredAt")) or utcnow()
        reason = _optional_str(payload.get("reason"))
        return ProviderEvent(
            provider="google",
            kind=kind,
            occurred_at=occurred_at,
            connection_id=_optional_str(payload.get("connectionId")),
            external_reference=_optional_str(payload.get("externalReference")),
            reason=reason[:300] if reason else None,
        )

    def _require_credentials(self) -> ProviderCredentials:
        if self._credentials is None:
            raise ProviderCallError(
                code="provider_unavailable",
                detail="The Google connection is not configured.",
                retryable=False,
            )
        return self._credentials


def _json(response: httpx.Response) -> Mapping[str, Any]:
    try:
        payload = response.json()
    except ValueError as exc:
        raise ProviderCallError(
            code="provider_rejected",
            detail="The provider returned a malformed response.",
        ) from exc
    if not isinstance(payload, dict):
        raise ProviderCallError(
            code="provider_rejected",
            detail="The provider returned a malformed response.",
        )
    return payload


def _token_bundle(
    payload: Mapping[str, Any], *, fallback_refresh: str | None = None
) -> TokenBundle:
    access_token = payload.get("access_token")
    if not isinstance(access_token, str) or not access_token:
        raise ProviderCallError(
            code="provider_rejected",
            detail="The provider did not return an access token.",
        )
    expires_in = payload.get("expires_in")
    seconds = int(expires_in) if isinstance(expires_in, (int, float, str)) else 3600
    scopes = tuple(str(payload.get("scope", "")).split())
    refresh_token = payload.get("refresh_token")
    return TokenBundle(
        access_token=access_token,
        refresh_token=refresh_token if isinstance(refresh_token, str) else fallback_refresh,
        expires_at=datetime.now(UTC) + timedelta(seconds=seconds),
        scopes=scopes,
    )


def _calendar_payload(parameters: Mapping[str, Any]) -> dict[str, Any]:
    title = _required(parameters, "title")
    # The action carries the contract's scheduling names (Action.json).
    start = _required(parameters, "startsAt")
    end = _required(parameters, "endsAt")
    payload: dict[str, Any] = {
        "summary": title,
        "start": {"dateTime": start},
        "end": {"dateTime": end},
    }
    participants = parameters.get("participants")
    if isinstance(participants, list) and participants:
        payload["attendees"] = [{"email": str(item)} for item in participants]
    location = parameters.get("location")
    if isinstance(location, str) and location:
        payload["location"] = location
    return payload


def _required(parameters: Mapping[str, Any], key: str) -> str:
    value = parameters.get(key)
    if not isinstance(value, str) or not value:
        raise ProviderCallError(
            code="invalid_parameters",
            detail="The action is missing a required parameter.",
        )
    return value


def _decode_google_body(raw_body: bytes) -> dict[str, Any]:
    try:
        payload = json.loads(raw_body)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError("The Google notification body is not JSON.") from exc
    if not isinstance(payload, dict):
        raise ValueError("The Google notification body is not an object.")
    # A Pub/Sub push envelope carries the provider payload as base64 text.
    message = payload.get("message")
    if isinstance(message, dict) and isinstance(message.get("data"), str):
        try:
            decoded = base64.b64decode(message["data"]).decode("utf-8")
            inner = json.loads(decoded)
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("The Pub/Sub notification data is not JSON.") from exc
        if isinstance(inner, dict):
            return inner
    return payload


def _parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _optional_str(value: Any) -> str | None:
    return str(value) if isinstance(value, (str, int)) and str(value) else None


def _bearer_token(value: str) -> str | None:
    token = value.strip()
    if token.lower().startswith("bearer "):
        token = token[7:].strip()
    return token or None


def _decode_jwt(token: str) -> tuple[dict[str, Any], dict[str, Any], bytes, bytes]:
    parts = token.split(".")
    if len(parts) != 3 or not all(parts):
        raise ValueError("The OIDC token is not a JWT.")
    header = json.loads(_b64decode(parts[0]))
    claims = json.loads(_b64decode(parts[1]))
    if not isinstance(header, dict) or not isinstance(claims, dict):
        raise ValueError("The OIDC token is malformed.")
    try:
        signature = _b64decode_bytes(parts[2])
    except ValueError as exc:
        raise ValueError("The OIDC token signature is malformed.") from exc
    return header, claims, f"{parts[0]}.{parts[1]}".encode("ascii"), signature


def _public_key(jwk: Mapping[str, Any]) -> rsa.RSAPublicKey | None:
    if jwk.get("kty") != "RSA":
        return None
    modulus = jwk.get("n")
    exponent = jwk.get("e")
    if not isinstance(modulus, str) or not isinstance(exponent, str):
        return None
    try:
        numbers = rsa.RSAPublicNumbers(
            _b64_to_int(exponent),
            _b64_to_int(modulus),
        )
        return numbers.public_key()
    except ValueError:
        return None


def _b64_to_int(value: str) -> int:
    return int.from_bytes(_b64decode_bytes(value), "big")


def _b64decode(value: str) -> str:
    return _b64decode_bytes(value).decode("utf-8")


def _b64decode_bytes(value: str) -> bytes:
    padding_length = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding_length)


__all__ = ["CAPABILITIES", "GOOGLE_API_VERSION", "GoogleAdapter"]
