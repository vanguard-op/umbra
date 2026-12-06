"""Connection listing and revocation (C-001; FEAT-006, NFR-035, Screen 14)."""

from __future__ import annotations

from datetime import UTC

import httpx
from connection_helpers import create_connection, create_user, minutes_ago, read_connection

from app.persistence.models.enums import (
    ConnectionProvider,
    ConnectionStatus,
    UserRole,
    UserStatus,
)


async def test_empty_list_returns_no_items(client: httpx.AsyncClient, auth, database) -> None:
    dana = await create_user(database)

    response = await client.get("/v1/connections", headers=await auth(dana.id))

    assert response.status_code == 200
    assert response.json() == {"items": [], "nextCursor": None}


async def test_list_projects_connections_newest_first_without_token_ref(
    client: httpx.AsyncClient, auth, database
) -> None:
    dana = await create_user(database)
    older = await create_connection(
        database,
        user_id=dana.id,
        provider=ConnectionProvider.GOOGLE,
        scopes="gmail.modify calendar",
        connected_at=minutes_ago(30),
    )
    newer = await create_connection(
        database,
        user_id=dana.id,
        provider=ConnectionProvider.MICROSOFT,
        scopes="Mail.ReadWrite Calendars.ReadWrite",
        connected_at=minutes_ago(5),
    )
    revoked = await create_connection(
        database,
        user_id=dana.id,
        provider=ConnectionProvider.GOOGLE,
        status=ConnectionStatus.REVOKED,
        token_ref=None,
        connected_at=minutes_ago(60),
        revoked_at=minutes_ago(10),
    )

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
    client: httpx.AsyncClient, auth, database
) -> None:
    dana = await create_user(database)
    headers = await auth(dana.id)
    created = [
        await create_connection(
            database,
            user_id=dana.id,
            connected_at=minutes_ago(index * 5),
        )
        for index in range(1, 4)
    ]

    first = await client.get("/v1/connections", params={"limit": 2}, headers=headers)
    assert first.status_code == 200
    first_body = first.json()
    assert [item["id"] for item in first_body["items"]] == [created[0].id, created[1].id]
    assert first_body["nextCursor"]

    second = await client.get(
        "/v1/connections",
        params={"limit": 2, "cursor": first_body["nextCursor"]},
        headers=headers,
    )
    assert second.status_code == 200
    second_body = second.json()
    assert [item["id"] for item in second_body["items"]] == [created[2].id]
    assert second_body["nextCursor"] is None


async def test_list_is_owner_scoped(client: httpx.AsyncClient, auth, database) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    dana_connection = await create_connection(database, user_id=dana.id)
    await create_connection(database, user_id=jonas.id, provider=ConnectionProvider.MICROSOFT)

    dana_list = await client.get("/v1/connections", headers=await auth(dana.id))
    jonas_list = await client.get("/v1/connections", headers=await auth(jonas.id))

    assert [item["id"] for item in dana_list.json()["items"]] == [dana_connection.id]
    assert all(
        item["userId"] == jonas.id for item in jonas_list.json()["items"]
    )
    assert dana_connection.id not in {item["id"] for item in jonas_list.json()["items"]}


async def test_invalid_cursor_is_rejected(client: httpx.AsyncClient, auth, database) -> None:
    dana = await create_user(database)

    response = await client.get(
        "/v1/connections",
        params={"cursor": "not-a-cursor"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 400
    assert response.json()["correlationId"]


async def test_revoke_records_status_and_clears_the_vault_reference(
    client: httpx.AsyncClient, auth, database
) -> None:
    dana = await create_user(database)
    connection = await create_connection(database, user_id=dana.id)

    response = await client.delete(
        f"/v1/connections/{connection.id}", headers=await auth(dana.id)
    )

    assert response.status_code == 204
    assert response.content == b""
    stored = await read_connection(database, connection.id)
    assert stored is not None
    assert stored.status is ConnectionStatus.REVOKED
    assert stored.revoked_at is not None
    assert stored.token_ref is None

    listed = await client.get("/v1/connections", headers=await auth(dana.id))
    item = listed.json()["items"][0]
    assert item["status"] == "revoked"
    assert "tokenRef" not in item


async def test_revoke_is_idempotent(client: httpx.AsyncClient, auth, database) -> None:
    dana = await create_user(database)
    connection = await create_connection(
        database,
        user_id=dana.id,
        status=ConnectionStatus.REVOKED,
        token_ref=None,
        revoked_at=minutes_ago(10),
    )

    response = await client.delete(
        f"/v1/connections/{connection.id}", headers=await auth(dana.id)
    )

    assert response.status_code == 204
    stored = await read_connection(database, connection.id)
    assert stored is not None
    assert stored.revoked_at is not None
    assert stored.revoked_at.replace(tzinfo=UTC) == connection.revoked_at


async def test_revoke_missing_connection_is_not_found(
    client: httpx.AsyncClient, auth, database
) -> None:
    dana = await create_user(database)

    response = await client.delete(
        "/v1/connections/does-not-exist", headers=await auth(dana.id)
    )

    assert response.status_code == 404
    assert response.json()["status"] == 404


async def test_revoke_another_owners_connection_is_not_found(
    client: httpx.AsyncClient, auth, database
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    dana_connection = await create_connection(database, user_id=dana.id)

    response = await client.delete(
        f"/v1/connections/{dana_connection.id}", headers=await auth(jonas.id)
    )

    assert response.status_code == 404
    stored = await read_connection(database, dana_connection.id)
    assert stored is not None
    assert stored.status is ConnectionStatus.ACTIVE
    assert stored.token_ref is not None


async def test_connections_require_an_owner_session(
    client: httpx.AsyncClient, auth, database
) -> None:
    staff = await create_user(database, role=UserRole.TRUST_SAFETY)

    anonymous = await client.get("/v1/connections")
    assert anonymous.status_code == 401

    forbidden = await client.get(
        "/v1/connections", headers=await auth(staff.id, UserRole.TRUST_SAFETY)
    )
    assert forbidden.status_code == 403


async def test_pending_account_cannot_list_connections(
    client: httpx.AsyncClient, auth, database
) -> None:
    pending = await create_user(database, status=UserStatus.PENDING)

    response = await client.get("/v1/connections", headers=await auth(pending.id))

    assert response.status_code == 403
