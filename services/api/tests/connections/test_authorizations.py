"""Provider authorization requests for connected accounts (C-001; FEAT-006, Screen 14)."""

from __future__ import annotations

from datetime import UTC, datetime
from urllib.parse import parse_qs, urlparse

import httpx
from connection_helpers import create_user

from app.connections.config import ConnectionSettings
from app.connections.dependencies import get_connection_settings


def _query(url: str) -> dict[str, list[str]]:
    return parse_qs(urlparse(url).query)


async def test_google_authorization_returns_the_consent_url(
    client: httpx.AsyncClient, auth, database
) -> None:
    dana = await create_user(database)

    response = await client.post(
        "/v1/connections/authorizations",
        json={"provider": "google"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 201
    body = response.json()
    parsed = urlparse(body["authorizationUrl"])
    assert f"{parsed.scheme}://{parsed.netloc}{parsed.path}" == (
        "https://accounts.google.com/o/oauth2/v2/auth"
    )
    query = _query(body["authorizationUrl"])
    assert query["client_id"] == ["google-client-id"]
    assert query["redirect_uri"] == ["https://api.umbra.test/v1/connections/callback"]
    assert query["response_type"] == ["code"]
    assert query["access_type"] == ["offline"]
    assert "gmail.modify" in query["scope"][0]
    assert "calendar" in query["scope"][0]
    expires = datetime.fromisoformat(body["expiresAt"].replace("Z", "+00:00"))
    assert expires > datetime.now(UTC)


async def test_microsoft_authorization_returns_the_consent_url(
    client: httpx.AsyncClient, auth, database
) -> None:
    dana = await create_user(database)

    response = await client.post(
        "/v1/connections/authorizations",
        json={"provider": "microsoft"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 201
    query = _query(response.json()["authorizationUrl"])
    assert query["client_id"] == ["microsoft-client-id"]
    assert query["redirect_uri"] == ["https://api.umbra.test/v1/connections/callback"]
    assert query["scope"] == ["offline_access Mail.ReadWrite Calendars.ReadWrite"]
    assert query["response_mode"] == ["query"]


async def test_unknown_provider_is_rejected(
    client: httpx.AsyncClient, auth, database
) -> None:
    dana = await create_user(database)

    response = await client.post(
        "/v1/connections/authorizations",
        json={"provider": "slack"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 422
    assert response.json()["correlationId"]


async def test_unconfigured_provider_is_unavailable(
    client: httpx.AsyncClient, auth, database, app
) -> None:
    dana = await create_user(database)
    app.dependency_overrides[get_connection_settings] = lambda: ConnectionSettings(
        _env_file=None,
        google_client_id="google-client-id",
        google_redirect_uri="https://api.umbra.test/v1/connections/callback",
        google_scopes="calendar",
    )

    response = await client.post(
        "/v1/connections/authorizations",
        json={"provider": "microsoft"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 503
    assert response.json()["status"] == 503


async def test_authorization_requires_an_owner_session(
    client: httpx.AsyncClient, database
) -> None:
    await create_user(database)

    response = await client.post(
        "/v1/connections/authorizations",
        json={"provider": "google"},
    )

    assert response.status_code == 401
