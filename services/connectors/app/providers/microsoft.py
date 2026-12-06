"""Microsoft Graph mail and calendar adapter (C-006, FEAT-006).

The adapter knows Microsoft's OAuth endpoints, Graph sendMail, event create and
delete, and the clientState the API Gateway relays for a lifecycle notification.
Microsoft has no token-revocation endpoint: deleting the vault reference is the
revocation. The Graph API version is pinned in ``MICROSOFT_API_VERSION``.
"""

from __future__ import annotations

import hmac
import json
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlencode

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

MICROSOFT_API_VERSION = "graph-v1.0"

AUTHORIZATION_ENDPOINT = "https://login.microsoftonline.com/common/oauth2/v2.0/authorize"
TOKEN_ENDPOINT = "https://login.microsoftonline.com/common/oauth2/v2.0/token"
GRAPH_SEND_MAIL_ENDPOINT = "https://graph.microsoft.com/v1.0/me/sendMail"
GRAPH_EVENTS_ENDPOINT = "https://graph.microsoft.com/v1.0/me/events"

# ``offline_access`` is required for a refresh token; it is not a capability
# scope, so ``oauth/scopes.py`` adds it to the consent request explicitly.
CAPABILITIES: dict[str, CapabilitySpec] = {
    "messaging": CapabilitySpec(category="messaging", scopes=("Mail.Send",)),
    "scheduling": CapabilitySpec(category="scheduling", scopes=("Calendars.ReadWrite",)),
}
BASE_SCOPES = ("offline_access",)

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

_GRAPH_REVOCATION_CHANGES = {
    "deleted",
    "reauthorizationrequired",
    "subscriptionremoved",
    "missed",
}


class MicrosoftAdapter(HttpAdapter):
    """Microsoft consent and Graph mail/calendar calls."""

    provider = "microsoft"
    api_version = MICROSOFT_API_VERSION
    capabilities = CAPABILITIES

    def __init__(
        self,
        credentials: ProviderCredentials | None,
        *,
        client_state: SecretStr | None = None,
        runtime: ProviderRuntime | None = None,
    ) -> None:
        super().__init__(runtime)
        self._credentials = credentials
        self._client_state = client_state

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
            "response_mode": "query",
            "scope": " ".join((*BASE_SCOPES, *scopes)),
            "state": state,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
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
                "scope": " ".join((*BASE_SCOPES, *self._all_scopes())),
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
                "scope": " ".join((*BASE_SCOPES, *self._all_scopes())),
            },
        )
        return _token_bundle(_json(response), fallback_refresh=refresh_token)

    async def revoke(self, *, access_token: str, refresh_token: str | None) -> None:
        # Microsoft exposes no token-revocation endpoint. The vault deletion is
        # the revocation: without the token material the grant is unusable.
        return None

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
            await self._request(
                "POST",
                GRAPH_SEND_MAIL_ENDPOINT,
                headers=headers,
                json={
                    "message": {
                        "subject": subject,
                        "body": {"contentType": "Text", "content": body},
                        "toRecipients": [{"emailAddress": {"address": recipient}}],
                    },
                    "saveToSentItems": True,
                },
            )
            # Graph sendMail returns 202 with no message identifier.
            return ProviderExecution(status="executed", reversible=False)
        if category == "scheduling":
            payload = _event_payload(parameters)
            response = await self._request(
                "POST",
                GRAPH_EVENTS_ENDPOINT,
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
                f"{GRAPH_EVENTS_ENDPOINT}/{external_reference}",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            return ProviderUndo(status="undone")
        return ProviderUndo(
            status="failed",
            failure_code="unsupported_action",
            failure_reason="A sent message cannot be recalled.",
        )

    async def verify_webhook(self, *, raw_body: bytes, signature: str | None) -> bool:
        """Verify Microsoft Graph's native clientState check.

        Graph does not sign the notification body or send a signature header.
        It echoes the subscription's clientState in every change notification;
        the connector compares each value in constant time with the configured
        secret. The gateway only relays the body (C-006 change request).
        """
        if self._client_state is None or not raw_body:
            return False
        try:
            payload = _decode_body(raw_body)
        except ValueError:
            return False
        values = payload.get("value")
        if not isinstance(values, list) or not values:
            return False
        expected = self._client_state.get_secret_value()
        for item in values:
            if not isinstance(item, dict):
                return False
            state = item.get("clientState")
            if not isinstance(state, str) or not hmac.compare_digest(state, expected):
                return False
        return True

    def parse_webhook(self, *, raw_body: bytes) -> ProviderEvent:
        payload = _decode_body(raw_body)
        kind = payload.get("kind") or payload.get("eventType")
        occurred_at = _parse_time(payload.get("occurredAt")) or utcnow()
        connection_id = _optional_str(payload.get("connectionId"))
        reason = _optional_str(payload.get("reason"))
        if kind is None:
            values = payload.get("value")
            if isinstance(values, list) and values:
                first = values[0] if isinstance(values[0], dict) else {}
                change = str(first.get("changeType", "")).lower()
                lifecycle = str(first.get("lifecycleEvent", "")).lower()
                if change in _GRAPH_REVOCATION_CHANGES or lifecycle in _GRAPH_REVOCATION_CHANGES:
                    kind = "grant_revoked"
                connection_id = connection_id or _optional_str(first.get("connectionId"))
                reason = reason or _optional_str(first.get("lifecycleEvent"))
                occurred_at = _parse_time(first.get("occurredAt")) or occurred_at
        if kind not in _KNOWN_EVENT_KINDS:
            raise ValueError("The Microsoft notification has no known lifecycle kind.")
        return ProviderEvent(
            provider="microsoft",
            kind=kind,
            occurred_at=occurred_at,
            connection_id=connection_id,
            external_reference=_optional_str(payload.get("externalReference")),
            reason=reason[:300] if reason else None,
        )

    def _all_scopes(self) -> tuple[str, ...]:
        return tuple(
            scope for capability in self.capabilities.values() for scope in capability.scopes
        )

    def _require_credentials(self) -> ProviderCredentials:
        if self._credentials is None:
            raise ProviderCallError(
                code="provider_unavailable",
                detail="The Microsoft connection is not configured.",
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


def _event_payload(parameters: Mapping[str, Any]) -> dict[str, Any]:
    title = _required(parameters, "title")
    # The action carries the contract's scheduling names (Action.json).
    start = _required(parameters, "startsAt")
    end = _required(parameters, "endsAt")
    payload: dict[str, Any] = {
        "subject": title,
        "start": {"dateTime": start, "timeZone": "UTC"},
        "end": {"dateTime": end, "timeZone": "UTC"},
    }
    participants = parameters.get("participants")
    if isinstance(participants, list) and participants:
        payload["attendees"] = [
            {"emailAddress": {"address": str(item)}, "type": "required"} for item in participants
        ]
    location = parameters.get("location")
    if isinstance(location, str) and location:
        payload["location"] = {"displayName": location}
    return payload


def _required(parameters: Mapping[str, Any], key: str) -> str:
    value = parameters.get(key)
    if not isinstance(value, str) or not value:
        raise ProviderCallError(
            code="invalid_parameters",
            detail="The action is missing a required parameter.",
        )
    return value


def _decode_body(raw_body: bytes) -> dict[str, Any]:
    try:
        payload = json.loads(raw_body)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError("The Microsoft notification body is not JSON.") from exc
    if not isinstance(payload, dict):
        raise ValueError("The Microsoft notification body is not an object.")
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


__all__ = ["BASE_SCOPES", "CAPABILITIES", "MICROSOFT_API_VERSION", "MicrosoftAdapter"]
