"""Inbound provider lifecycle relay (C-006; FEAT-006, NFR-040).

Providers post their lifecycle notifications here and the gateway relays the
exact body to the connector service, which verifies the provider's native
authentication before it accepts anything: Google Pub/Sub's OIDC bearer token,
Microsoft Graph's ``clientState`` body field, or Stripe's signature header. The
gateway is never the author of an event; it only carries bytes to the verifier
and routes the normalized result afterwards (C-006).

Two local updates follow a verified event. A provider-reported revocation or
payment-method invalidation marks the mirror of the connected grant unusable so
Connections offers a reconnect, and a payment or refund outcome settles the
action the executor started — a confirmed charge completes a challenged
purchase and an abandoned or expired challenge ends it failed with no charge
(NFR-035, NFR-040).

This is a platform endpoint, not a client contract surface: it has no
``operationId`` in C-001 and is deliberately absent from the generated client
OpenAPI document, exactly like the two association documents the gateway serves.
The raw provider body, the authentication value, and the handoff URL never enter
a log line or an error payload.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from app.actions.dependencies import ActionExecutionService, ActionExecutionServiceDep
from app.connections.dependencies import ConnectionServiceDep
from app.connections.service import ConnectionService
from app.errors import problem_response
from app.gateway.connector_client import (
    ConnectorProblem,
    ConnectorUnavailable,
    HttpConnectorClient,
)
from app.gateway.connector_contract import ProviderEventModel, ProviderWebhookModel
from app.gateway.dependencies import get_connector_client

router = APIRouter()

# A provider notification is a small JSON document. Anything larger is refused
# at the gateway so it never reaches the connector or a domain service.
_MAX_BODY_BYTES = 1_048_576

_SUPPORTED_PROVIDERS = frozenset({"google", "microsoft", "stripe"})

# The events that leave a connected grant unusable until the owner reconnects
# (C-006, FEAT-006).
_UNUSABLE_GRANT_EVENTS = frozenset({"grant_revoked", "payment_method_expired"})


class ProviderWebhookAck(BaseModel):
    """The gateway's answer to a provider: accepted once, or already applied."""

    model_config = ConfigDict(extra="forbid")

    accepted: bool
    duplicate: bool


ProviderWebhookConnectorDep = Annotated[
    HttpConnectorClient, Depends(get_connector_client)
]


@router.post(
    "/provider-webhooks/{provider}",
    response_model=ProviderWebhookAck,
    include_in_schema=False,
)
async def receive_provider_webhook(
    provider: Annotated[str, Path(min_length=1, max_length=32)],
    request: Request,
    connector: ProviderWebhookConnectorDep,
    actions: ActionExecutionServiceDep,
    connections: ConnectionServiceDep,
) -> ProviderWebhookAck | JSONResponse:
    """Relay one provider notification and route its verified event."""
    if provider not in _SUPPORTED_PROVIDERS:
        return problem_response(request, status=404)
    raw_body = await _raw_body(request)
    if raw_body is None:
        return problem_response(request, status=413)
    try:
        payload = raw_body.decode("utf-8")
    except UnicodeDecodeError:
        return problem_response(
            request, status=400, detail="The notification body is not UTF-8."
        )
    try:
        ack = await connector.receive_provider_webhook(
            provider,
            ProviderWebhookModel(
                rawBody=payload,
                signature=_signature_for(provider, request),
                contentType=request.headers.get("content-type"),
                receivedAt=datetime.now(UTC),
            ),
        )
    except ConnectorUnavailable:
        # The provider retries; nothing local changed.
        return problem_response(
            request,
            status=503,
            detail="The connector service could not verify the notification.",
        )
    except ConnectorProblem as problem:
        status = 401 if problem.status == 401 else 400
        if problem.status >= 500:
            status = 503
        return problem_response(request, status=status)

    if ack.event is not None:
        await _route(ack.event, actions=actions, connections=connections)
    return ProviderWebhookAck(accepted=ack.accepted, duplicate=ack.duplicate)


async def _raw_body(request: Request) -> bytes | None:
    """Read the exact body the provider signed, bounded by the gateway limit."""
    chunks: list[bytes] = []
    size = 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > _MAX_BODY_BYTES:
            return None
        chunks.append(chunk)
    return b"".join(chunks)


def _signature_for(provider: str, request: Request) -> str | None:
    """The authentication value the connector verifies for this provider.

    Google Pub/Sub authenticates the push request with an OIDC bearer token in
    ``Authorization`` and Stripe signs the raw body in ``Stripe-Signature``.
    Microsoft Graph authenticates through ``clientState`` inside the body, so no
    header is relayed (C-006 revision 1).
    """
    if provider == "google":
        return request.headers.get("authorization")
    if provider == "stripe":
        return request.headers.get("stripe-signature")
    return None


async def _route(
    event: ProviderEventModel,
    *,
    actions: ActionExecutionService,
    connections: ConnectionService,
) -> None:
    """Apply one verified event to the grant mirror and the action it settles."""
    if event.kind in _UNUSABLE_GRANT_EVENTS and event.connection_id is not None:
        await connections.mark_provider_unusable(event.connection_id)
    await actions.apply_provider_event(event)


__all__ = ["ProviderWebhookAck", "router"]