"""Provider authorization requests for connected accounts (C-001; FEAT-006, Screen 14).

``createConnectionAuthorization`` is a thin C-006 call: the connector owns the
signed state, the consent URL, and its expiry, so the gateway returns exactly
what the connector issued and never builds a provider URL itself.
"""

from __future__ import annotations

from datetime import UTC, datetime

import httpx
from connection_helpers import create_user

from app.gateway.connector_client import ConnectorProblem, ConnectorUnavailable


async def test_google_authorization_returns_the_connectors_handoff(
    client: httpx.AsyncClient, auth, database, connector, settings
) -> None:
    dana = await create_user(database)

    response = await client.post(
        "/v1/connections/authorizations",
        json={"provider": "google"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["authorizationUrl"] == str(connector.authorization.authorization_url)
    expires = datetime.fromisoformat(body["expiresAt"].replace("Z", "+00:00"))
    assert expires == connector.authorization.expires_at
    assert expires > datetime.now(UTC)

    request = connector.authorization_requests[0]
    assert request.owner_user_id == dana.id
    assert request.provider == "google"
    assert request.callback_url == settings.connections_callback_url
    assert not hasattr(request, "client_id")


async def test_stripe_authorization_goes_through_the_connector(
    client: httpx.AsyncClient, auth, database, connector
) -> None:
    dana = await create_user(database)

    response = await client.post(
        "/v1/connections/authorizations",
        json={"provider": "stripe"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 201
    assert connector.authorization_requests[0].provider == "stripe"


async def test_unknown_provider_is_rejected(
    client: httpx.AsyncClient, auth, database, connector
) -> None:
    dana = await create_user(database)

    response = await client.post(
        "/v1/connections/authorizations",
        json={"provider": "slack"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 422
    assert response.json()["correlationId"]
    assert connector.authorization_requests == []


async def test_an_unavailable_connector_is_unavailable(
    client: httpx.AsyncClient, auth, database, connector
) -> None:
    dana = await create_user(database)
    connector.fail(ConnectorUnavailable("no answer"))

    response = await client.post(
        "/v1/connections/authorizations",
        json={"provider": "microsoft"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 503
    assert response.json()["status"] == 503


async def test_a_provider_refusal_keeps_its_status(
    client: httpx.AsyncClient, auth, database, connector
) -> None:
    dana = await create_user(database)
    connector.fail(
        ConnectorProblem(
            status=503,
            code="provider_unavailable",
            detail="The provider is not configured.",
        )
    )

    response = await client.post(
        "/v1/connections/authorizations",
        json={"provider": "google"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 503
    assert "not configured" not in response.json()["detail"]


async def test_a_connector_throttle_reaches_the_client(
    client: httpx.AsyncClient, auth, database, connector
) -> None:
    dana = await create_user(database)
    connector.fail(
        ConnectorProblem(
            status=429,
            code="rate_limited",
            detail="Slow down.",
            retry_after=4,
        )
    )

    response = await client.post(
        "/v1/connections/authorizations",
        json={"provider": "google"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 429
    assert response.headers["retry-after"] == "4"


async def test_authorization_requires_an_owner_session(
    client: httpx.AsyncClient, database, connector
) -> None:
    await create_user(database)

    response = await client.post(
        "/v1/connections/authorizations",
        json={"provider": "google"},
    )

    assert response.status_code == 401
    assert connector.authorization_requests == []
