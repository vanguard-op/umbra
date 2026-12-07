"""Connection listing and revocation (C-001; FEAT-006, NFR-035, Screen 14).

Every read and the revocation come from the connector: the gateway projects the
grants it returns and never inserts a local row.
"""

from __future__ import annotations

import httpx
from connection_helpers import create_user, grant, minutes_ago

from app.gateway.connector_client import ConnectorProblem, ConnectorUnavailable
from app.persistence.models.enums import UserRole, UserStatus


async def test_empty_list_returns_no_items(
    client: httpx.AsyncClient, auth, database, connector
) -> None:
    dana = await create_user(database)

    response = await client.get("/v1/connections", headers=await auth(dana.id))

    assert response.status_code == 200
    assert response.json() == {"items": [], "nextCursor": None}
    assert connector.list_calls == [dana.id]


async def test_list_projects_the_connectors_grants_newest_first(
    client: httpx.AsyncClient, auth, database, connector
) -> None:
    dana = await create_user(database)
    older = grant(
        user_id=dana.id,
        provider="google",
        scopes="gmail.modify calendar",
        connected_at=minutes_ago(30),
    )
    newer = grant(
        user_id=dana.id,
        provider="microsoft",
        scopes="Mail.ReadWrite Calendars.ReadWrite",
        connected_at=minutes_ago(5),
    )
    revoked = grant(
        user_id=dana.id,
        provider="google",
        status="revoked",
        connected_at=minutes_ago(60),
        revoked_at=minutes_ago(10),
    )
    connector.grants = [newer, older, revoked]

    response = await client.get("/v1/connections", headers=await auth(dana.id))

    assert response.status_code == 200
    body = response.json()
    assert [item["id"] for item in body["items"]] == [newer.id, older.id, revoked.id]
    assert body["nextCursor"] is None
    first = body["items"][0]
    assert first["userId"] == dana.id
    assert first["provider"] == "microsoft"
    assert first["scopes"] == "Mail.ReadWrite Calendars.ReadWrite"
    assert first["status"] == "active"
    assert first["connectedAt"]
    assert "tokenRef" not in first
    assert "revokedAt" not in first
    assert body["items"][2]["status"] == "revoked"
    assert body["items"][2]["revokedAt"]


async def test_list_pages_with_an_opaque_cursor(
    client: httpx.AsyncClient, auth, database, connector
) -> None:
    dana = await create_user(database)
    headers = await auth(dana.id)
    connector.grants = [
        grant(user_id=dana.id, connected_at=minutes_ago(index * 5))
        for index in range(1, 4)
    ]

    first = await client.get("/v1/connections", params={"limit": 2}, headers=headers)
    assert first.status_code == 200
    first_body = first.json()
    assert [item["id"] for item in first_body["items"]] == [
        connector.grants[0].id,
        connector.grants[1].id,
    ]
    assert first_body["nextCursor"]

    second = await client.get(
        "/v1/connections",
        params={"limit": 2, "cursor": first_body["nextCursor"]},
        headers=headers,
    )
    assert second.status_code == 200
    second_body = second.json()
    assert [item["id"] for item in second_body["items"]] == [connector.grants[2].id]
    assert second_body["nextCursor"] is None


async def test_list_is_owner_scoped(
    client: httpx.AsyncClient, auth, database, connector
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    dana_grant = grant(user_id=dana.id)
    connector.grants = [
        dana_grant,
        grant(user_id=jonas.id, provider="microsoft"),
    ]

    dana_list = await client.get("/v1/connections", headers=await auth(dana.id))
    jonas_list = await client.get("/v1/connections", headers=await auth(jonas.id))

    assert [item["id"] for item in dana_list.json()["items"]] == [dana_grant.id]
    assert all(item["userId"] == jonas.id for item in jonas_list.json()["items"])
    assert dana_grant.id not in {item["id"] for item in jonas_list.json()["items"]}


async def test_invalid_cursor_is_rejected_before_the_connector_is_called(
    client: httpx.AsyncClient, auth, database, connector
) -> None:
    dana = await create_user(database)

    response = await client.get(
        "/v1/connections",
        params={"cursor": "not-a-cursor"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 400
    assert response.json()["correlationId"]
    assert connector.list_calls == []


async def test_revoke_calls_the_connector(
    client: httpx.AsyncClient, auth, database, connector
) -> None:
    dana = await create_user(database)
    connection = grant(user_id=dana.id)
    connector.grants = [connection]

    response = await client.delete(
        f"/v1/connections/{connection.id}", headers=await auth(dana.id)
    )

    assert response.status_code == 204
    assert response.content == b""
    assert connector.revoked == [connection.id]

    listed = await client.get("/v1/connections", headers=await auth(dana.id))
    assert listed.json()["items"][0]["status"] == "revoked"
    assert "tokenRef" not in listed.json()["items"][0]


async def test_revoke_missing_connection_is_not_found(
    client: httpx.AsyncClient, auth, database, connector
) -> None:
    dana = await create_user(database)

    response = await client.delete(
        "/v1/connections/does-not-exist", headers=await auth(dana.id)
    )

    assert response.status_code == 404
    assert response.json()["status"] == 404
    assert connector.revoked == []


async def test_revoke_another_owners_connection_is_not_found(
    client: httpx.AsyncClient, auth, database, connector
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    dana_connection = grant(user_id=dana.id)
    connector.grants = [dana_connection]

    response = await client.delete(
        f"/v1/connections/{dana_connection.id}", headers=await auth(jonas.id)
    )

    assert response.status_code == 404
    assert connector.revoked == []


async def test_revoke_reports_an_unavailable_connector(
    client: httpx.AsyncClient, auth, database, connector
) -> None:
    dana = await create_user(database)
    connection = grant(user_id=dana.id)
    connector.grants = [connection]
    connector.revoke_failure = ConnectorUnavailable("no answer")

    response = await client.delete(
        f"/v1/connections/{connection.id}", headers=await auth(dana.id)
    )

    assert response.status_code == 503


async def test_revoke_keeps_a_connector_refusal_typed(
    client: httpx.AsyncClient, auth, database, connector
) -> None:
    dana = await create_user(database)
    connection = grant(user_id=dana.id)
    connector.grants = [connection]
    connector.revoke_failure = ConnectorProblem(
        status=409, code="grant_revoked", detail="Already revoked."
    )

    response = await client.delete(
        f"/v1/connections/{connection.id}", headers=await auth(dana.id)
    )

    assert response.status_code == 409
    assert "Already revoked" not in response.json()["detail"]


async def test_connections_require_an_owner_session(
    client: httpx.AsyncClient, auth, database, connector
) -> None:
    staff = await create_user(database, role=UserRole.TRUST_SAFETY)

    anonymous = await client.get("/v1/connections")
    assert anonymous.status_code == 401

    forbidden = await client.get(
        "/v1/connections", headers=await auth(staff.id, UserRole.TRUST_SAFETY)
    )
    assert forbidden.status_code == 403
    assert connector.list_calls == []


async def test_pending_account_cannot_list_connections(
    client: httpx.AsyncClient, auth, database, connector
) -> None:
    pending = await create_user(database, status=UserStatus.PENDING)

    response = await client.get("/v1/connections", headers=await auth(pending.id))

    assert response.status_code == 403
    assert connector.list_calls == []
