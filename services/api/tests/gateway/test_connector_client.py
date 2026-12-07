"""The C-006 HTTP client (FEAT-006, NFR-040).

The client is the only code that speaks the connector's wire shape. These tests
prove it sends the contract's camelCase payload to the declared path, maps a
typed problem and a transport failure apart, and refuses a body the contract does
not define — all through a mock transport, so no socket is opened.
"""

from __future__ import annotations

import json

import httpx
import pytest

from app.gateway.connector_client import (
    ConnectorConnection,
    ConnectorProblem,
    ConnectorUnavailable,
    HttpConnectorClient,
)
from app.gateway.connector_contract import (
    AuthenticationRequestModel,
    ConnectionAuthorizationRequestModel,
    ExecutionRequestModel,
    UndoRequestModel,
)
from app.persistence.models.enums import ActionClass, TargetService

_CONNECTION = ConnectorConnection(base_url="http://connector.test", timeout_seconds=2.0)

_REQUEST = ExecutionRequestModel(
    actionId="action-1",
    ownerUserId="owner-1",
    connectionId="connection-1",
    category=ActionClass.SCHEDULING,
    targetService=TargetService.CALENDAR,
    parameters={"title": "Dinner", "startsAt": "2026-12-07T19:00:00Z"},
    idempotencyKey="thread-1:owner-1:abc",
)


def _client(handler) -> HttpConnectorClient:
    return HttpConnectorClient(_CONNECTION, transport=httpx.MockTransport(handler))


async def test_execute_posts_the_contract_payload_and_returns_the_outcome() -> None:
    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(
            200,
            json={
                "status": "executed",
                "externalReference": "event-9",
                "reversible": True,
            },
        )

    result = await _client(handler).execute(_REQUEST)

    assert result.status == "executed"
    assert result.external_reference == "event-9"
    assert result.reversible is True
    request = captured[0]
    assert str(request.url) == "http://connector.test/internal/v1/executions"
    body = json.loads(request.content)
    assert body["actionId"] == "action-1"
    assert body["targetService"] == "calendar"
    assert body["idempotencyKey"] == "thread-1:owner-1:abc"
    assert "action_id" not in body


async def test_undo_posts_to_the_action_path() -> None:
    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(200, json={"status": "undone", "undoReference": "re_1"})

    result = await _client(handler).undo(
        "action-1",
        UndoRequestModel(
            connectionId="connection-1",
            category=ActionClass.PURCHASE,
            targetService=TargetService.STRIPE,
            externalReference="pi_1",
            idempotencyKey="action-1:undo:abc",
        ),
    )

    assert result.status == "undone"
    assert result.undo_reference == "re_1"
    assert str(captured[0].url) == (
        "http://connector.test/internal/v1/executions/action-1/undo"
    )


async def test_authentication_posts_the_payment_reference() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "authenticationUrl": "https://checkout.stripe.com/c/pay/cs_1",
                "expiresAt": "2026-12-12T00:00:00Z",
            },
        )

    handoff = await _client(handler).authentication(
        "action-1",
        AuthenticationRequestModel(
            connectionId="connection-1", externalReference="pi_1"
        ),
    )

    assert handoff.authentication_url.startswith("https://checkout.stripe.com/")
    assert handoff.expires_at.year == 2026


async def test_a_typed_problem_keeps_its_code_and_retry_after() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            409,
            json={
                "type": "https://umbra.app/problems/conflict",
                "title": "Conflict",
                "status": 409,
                "detail": "The connection was revoked.",
                "correlationId": "corr-1",
                "code": "grant_revoked",
            },
            headers={"Retry-After": "3"},
        )

    with pytest.raises(ConnectorProblem) as raised:
        await _client(handler).execute(_REQUEST)

    assert raised.value.status == 409
    assert raised.value.code == "grant_revoked"
    assert raised.value.retry_after == 3


async def test_a_server_error_is_unavailable_not_a_problem() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"detail": "down"})

    with pytest.raises(ConnectorUnavailable):
        await _client(handler).execute(_REQUEST)


async def test_a_transport_failure_is_unavailable() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    with pytest.raises(ConnectorUnavailable):
        await _client(handler).execute(_REQUEST)


async def test_a_body_outside_the_contract_is_refused() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"status": "executed"})

    with pytest.raises(ConnectorUnavailable):
        await _client(handler).execute(_REQUEST)

async def test_authorization_posts_owner_provider_and_callback() -> None:
    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(
            201,
            json={
                "authorizationUrl": "https://provider.example/authorize?state=signed",
                "expiresAt": "2026-12-07T12:00:00Z",
            },
        )

    handoff = await _client(handler).create_connection_authorization(
        ConnectionAuthorizationRequestModel(
            ownerUserId="owner-1",
            provider="stripe",
            callbackUrl="http://localhost:3000/settings/connections",
        )
    )

    assert handoff.authorization_url.startswith("https://provider.example/")
    assert handoff.expires_at.year == 2026
    request = captured[0]
    assert request.method == "POST"
    assert str(request.url) == (
        "http://connector.test/internal/v1/connections/authorizations"
    )
    body = json.loads(request.content)
    assert body == {
        "ownerUserId": "owner-1",
        "provider": "stripe",
        "callbackUrl": "http://localhost:3000/settings/connections",
    }


async def test_list_reads_the_owner_grants_without_a_vault_reference() -> None:
    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(
            200,
            json={
                "items": [
                    {
                        "id": "connection-1",
                        "userId": "owner-1",
                        "provider": "google",
                        "scopes": "gmail.modify",
                        "status": "active",
                        "connectedAt": "2026-12-07T09:00:00Z",
                    }
                ]
            },
        )

    grants = await _client(handler).list_connections(user_id="owner-1")

    assert [grant.id for grant in grants.items] == ["connection-1"]
    assert grants.items[0].provider == "google"
    assert "tokenRef" not in grants.items[0].model_dump(by_alias=True)
    request = captured[0]
    assert request.method == "GET"
    assert str(request.url) == (
        "http://connector.test/internal/v1/connections?userId=owner-1"
    )


async def test_revoke_deletes_the_grant_and_accepts_204() -> None:
    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(204)

    await _client(handler).revoke_connection("connection-1")

    request = captured[0]
    assert request.method == "DELETE"
    assert str(request.url) == (
        "http://connector.test/internal/v1/connections/connection-1"
    )


async def test_a_grant_body_outside_the_contract_is_refused() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "items": [
                    {
                        "id": "connection-1",
                        "userId": "owner-1",
                        "provider": "google",
                        "scopes": "gmail.modify",
                        "status": "active",
                        "connectedAt": "2026-12-07T09:00:00Z",
                        "tokenRef": "vault/secret",
                    }
                ]
            },
        )

    with pytest.raises(ConnectorUnavailable):
        await _client(handler).list_connections(user_id="owner-1")
