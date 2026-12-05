"""The owner's action log and action detail (C-001; Screen 15, Screen 16)."""

from __future__ import annotations

from datetime import timedelta

import httpx
from action_helpers import NOW, create_thread, create_user, propose

from app.actions.service import ActionService
from app.persistence.database import Database
from app.persistence.models.enums import ActionClass


async def _seed(database: Database, service: ActionService, clock):
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    first = await propose(
        service, database, owner=dana, thread=thread, category=ActionClass.SCHEDULING
    )
    clock.now = NOW + timedelta(minutes=5)
    second = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.PURCHASE,
        description="Buy the deposit.",
        cost_cents=2500,
    )
    return dana, thread, first, second


async def test_the_action_log_lists_actions_newest_first(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth, clock
) -> None:
    dana, _thread, first, second = await _seed(database, service, clock)
    headers = await auth(dana.id)

    response = await client.get("/v1/actions", headers=headers)

    assert response.status_code == 200
    body = response.json()
    assert [item["id"] for item in body["items"]] == [
        second.action.id,
        first.action.id,
    ]
    assert body["items"][0]["category"] == "purchase"
    assert body["items"][0]["status"] == "proposed"


async def test_the_action_log_filters_by_status_and_category(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth, clock
) -> None:
    dana, _thread, first, _second = await _seed(database, service, clock)
    headers = await auth(dana.id)

    by_category = await client.get("/v1/actions?category=scheduling", headers=headers)
    assert [item["id"] for item in by_category.json()["items"]] == [first.action.id]

    by_status = await client.get(
        "/v1/actions?status=proposed&status=denied", headers=headers
    )
    assert by_status.status_code == 200
    assert len(by_status.json()["items"]) == 2


async def test_the_action_log_filters_by_created_at_range(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth, clock
) -> None:
    dana, _thread, _first, second = await _seed(database, service, clock)
    headers = await auth(dana.id)
    lower = (NOW + timedelta(minutes=1)).isoformat()

    response = await client.get(
        "/v1/actions", params={"from": lower}, headers=headers
    )

    assert [item["id"] for item in response.json()["items"]] == [second.action.id]


async def test_the_action_log_pages_with_an_opaque_cursor(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth, clock
) -> None:
    dana, _thread, _first, _second = await _seed(database, service, clock)
    headers = await auth(dana.id)

    first_page = await client.get("/v1/actions?limit=1", headers=headers)
    assert first_page.status_code == 200
    cursor = first_page.json()["nextCursor"]
    assert cursor is not None

    second_page = await client.get(
        f"/v1/actions?limit=1&cursor={cursor}", headers=headers
    )
    assert second_page.status_code == 200
    assert len(second_page.json()["items"]) == 1
    assert second_page.json()["nextCursor"] is None


async def test_the_action_log_rejects_a_forged_cursor(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database)
    headers = await auth(dana.id)

    response = await client.get("/v1/actions?cursor=not-a-cursor", headers=headers)

    assert response.status_code == 400


async def test_action_detail_is_owner_scoped(
    database: Database, service: ActionService, client: httpx.AsyncClient, auth, clock
) -> None:
    dana, _thread, first, _second = await _seed(database, service, clock)
    headers = await auth(dana.id)

    read = await client.get(f"/v1/actions/{first.action.id}", headers=headers)
    assert read.status_code == 200
    assert read.json()["id"] == first.action.id
    assert read.json()["ownerUserId"] == dana.id

    intruder = await create_user(database, display_name="Jonas Weber")
    intruder_headers = await auth(intruder.id)
    hidden = await client.get(
        f"/v1/actions/{first.action.id}", headers=intruder_headers
    )
    assert hidden.status_code == 404
