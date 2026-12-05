"""Owner CRUD for shadow memories (C-001; FEAT-002, Screen 17)."""

from __future__ import annotations

import httpx

from app.persistence.models.enums import MemoryKind, MemoryStatus
from tests.memory.helpers import create_owner, insert_memory, read_memory, shadow_for


async def test_create_list_and_read_a_memory(database, client: httpx.AsyncClient, auth) -> None:
    dana = await create_owner(database)
    shadow = await shadow_for(database, dana.id)

    created = await client.post(
        "/v1/shadow-memories",
        json={"kind": "preference", "content": "  I prefer morning meetings.  "},
        headers=await auth(dana.id),
    )

    assert created.status_code == 201
    body = created.json()
    assert body["shadowId"] == shadow.id
    assert body["kind"] == "preference"
    assert body["content"] == "I prefer morning meetings."
    assert body["status"] == "active"
    assert body["confidence"] == 1.0
    assert body["createdAt"].endswith(("Z", "+00:00"))
    assert "sourceThreadId" not in body

    listing = await client.get("/v1/shadow-memories", headers=await auth(dana.id))
    assert listing.status_code == 200
    page = listing.json()
    assert page["nextCursor"] is None
    assert [item["id"] for item in page["items"]] == [body["id"]]
    assert page["items"][0]["content"] == "I prefer morning meetings."


async def test_create_rejects_blank_long_and_unknown_fields(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_owner(database)
    headers = await auth(dana.id)

    blank = await client.post(
        "/v1/shadow-memories",
        json={"kind": "fact", "content": "   "},
        headers=headers,
    )
    too_long = await client.post(
        "/v1/shadow-memories",
        json={"kind": "fact", "content": "x" * 501},
        headers=headers,
    )
    unknown = await client.post(
        "/v1/shadow-memories",
        json={"kind": "fact", "content": "A fact.", "status": "active"},
        headers=headers,
    )

    assert blank.status_code == 422
    assert too_long.status_code == 422
    assert unknown.status_code == 422


async def test_list_filters_by_kind_and_status(database, client: httpx.AsyncClient, auth) -> None:
    dana = await create_owner(database)
    shadow = await shadow_for(database, dana.id)
    headers = await auth(dana.id)

    await client.post(
        "/v1/shadow-memories",
        json={"kind": "preference", "content": "I prefer morning meetings."},
        headers=headers,
    )
    await client.post(
        "/v1/shadow-memories",
        json={"kind": "boundary", "content": "Do not share my calendar."},
        headers=headers,
    )
    proposed = await insert_memory(
        database,
        shadow_id=shadow.id,
        kind=MemoryKind.FACT,
        content="My sister is called Ana.",
        status=MemoryStatus.PROPOSED,
    )
    deleted = await insert_memory(
        database,
        shadow_id=shadow.id,
        content="An old memory.",
        status=MemoryStatus.DELETED,
    )

    boundaries = await client.get(
        "/v1/shadow-memories", params={"kind": "boundary"}, headers=headers
    )
    proposals = await client.get(
        "/v1/shadow-memories", params={"status": "proposed"}, headers=headers
    )
    everything = await client.get("/v1/shadow-memories", headers=headers)
    removed = await client.get("/v1/shadow-memories", params={"status": "deleted"}, headers=headers)

    assert [item["content"] for item in boundaries.json()["items"]] == ["Do not share my calendar."]
    assert [item["id"] for item in proposals.json()["items"]] == [proposed["id"]]
    assert deleted["id"] not in {item["id"] for item in everything.json()["items"]}
    assert [item["id"] for item in removed.json()["items"]] == [deleted["id"]]


async def test_list_uses_an_opaque_cursor_across_pages(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_owner(database)
    headers = await auth(dana.id)
    for content in (
        "I prefer morning meetings.",
        "My sister is called Ana.",
        "I never take calls on Fridays.",
    ):
        created = await client.post(
            "/v1/shadow-memories",
            json={"kind": "fact", "content": content},
            headers=headers,
        )
        assert created.status_code == 201

    first = await client.get("/v1/shadow-memories", params={"limit": 2}, headers=headers)
    assert first.status_code == 200
    first_page = first.json()
    assert len(first_page["items"]) == 2
    assert first_page["nextCursor"]

    second = await client.get(
        "/v1/shadow-memories",
        params={"limit": 2, "cursor": first_page["nextCursor"]},
        headers=headers,
    )
    assert second.status_code == 200
    second_page = second.json()
    assert len(second_page["items"]) == 1
    assert second_page["nextCursor"] is None
    identifiers = {item["id"] for item in first_page["items"]} | {
        item["id"] for item in second_page["items"]
    }
    assert len(identifiers) == 3

    invalid = await client.get(
        "/v1/shadow-memories", params={"cursor": "not-a-cursor"}, headers=headers
    )
    assert invalid.status_code == 400


async def test_owner_only_sees_and_changes_own_memories(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_owner(database, display_name="Dana")
    jonas = await create_owner(database, display_name="Jonas")
    created = await client.post(
        "/v1/shadow-memories",
        json={"kind": "fact", "content": "My sister is called Ana."},
        headers=await auth(dana.id),
    )
    memory_id = created.json()["id"]

    listing = await client.get("/v1/shadow-memories", headers=await auth(jonas.id))
    update = await client.patch(
        f"/v1/shadow-memories/{memory_id}",
        json={"content": "My sister is called Bea."},
        headers=await auth(jonas.id),
    )
    delete = await client.delete(f"/v1/shadow-memories/{memory_id}", headers=await auth(jonas.id))

    assert listing.status_code == 200
    assert listing.json()["items"] == []
    assert update.status_code == 404
    assert delete.status_code == 404


async def test_delete_is_immediate_and_repeatable(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_owner(database)
    shadow = await shadow_for(database, dana.id)
    headers = await auth(dana.id)
    created = await client.post(
        "/v1/shadow-memories",
        json={"kind": "boundary", "content": "Do not share my calendar."},
        headers=headers,
    )
    memory_id = created.json()["id"]

    first = await client.delete(f"/v1/shadow-memories/{memory_id}", headers=headers)
    second = await client.delete(f"/v1/shadow-memories/{memory_id}", headers=headers)

    assert first.status_code == 204
    assert second.status_code == 204
    stored = await read_memory(database, memory_id)
    assert stored is not None
    assert stored.status == MemoryStatus.DELETED

    listing = await client.get("/v1/shadow-memories", headers=headers)
    assert listing.json()["items"] == []

    retrieval = await client.post(
        "/internal/v1/memories/retrieve",
        json={
            "shadowId": shadow.id,
            "threadId": "thread-1",
            "query": "When should we meet?",
            "limit": 5,
        },
    )
    assert retrieval.status_code == 200
    assert retrieval.json()["memories"] == []


async def test_missing_session_is_rejected(client: httpx.AsyncClient) -> None:
    response = await client.get("/v1/shadow-memories")

    assert response.status_code == 401
