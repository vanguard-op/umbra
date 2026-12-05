"""C-005 memory retrieval: active-only, ranked, and degraded paths."""

from __future__ import annotations

import httpx
from sqlalchemy import delete

from app.memory.dependencies import get_memory_service
from app.memory.problem import MemoryProblem
from app.persistence.models.enums import MemoryKind, MemoryStatus
from app.persistence.models.memory import ShadowMemory
from tests.memory.helpers import create_owner, insert_memory, shadow_for


async def _create(
    client: httpx.AsyncClient,
    headers: dict[str, str],
    *,
    kind: str,
    content: str,
) -> dict:
    response = await client.post(
        "/v1/shadow-memories",
        json={"kind": kind, "content": content},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def _retrieval(shadow_id: str, query: str, limit: int = 5, **extra) -> dict:
    return {
        "shadowId": shadow_id,
        "threadId": "thread-1",
        "query": query,
        "limit": limit,
        **extra,
    }


async def test_retrieval_returns_only_active_memories(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_owner(database)
    shadow = await shadow_for(database, dana.id)
    active = await _create(
        client, await auth(dana.id), kind="preference", content="I prefer mornings."
    )
    await insert_memory(
        database,
        shadow_id=shadow.id,
        content="I prefer afternoons.",
        status=MemoryStatus.PROPOSED,
    )
    await insert_memory(
        database,
        shadow_id=shadow.id,
        content="I prefer evenings.",
        status=MemoryStatus.CORRECTED,
    )
    await insert_memory(
        database,
        shadow_id=shadow.id,
        content="I prefer nights.",
        status=MemoryStatus.DELETED,
    )

    response = await client.post(
        "/internal/v1/memories/retrieve",
        json=_retrieval(shadow.id, "When should we meet?"),
    )

    assert response.status_code == 200
    memories = response.json()["memories"]
    assert [item["memory"]["id"] for item in memories] == [active["id"]]
    assert memories[0]["memory"]["status"] == "active"


async def test_retrieval_ranks_by_similarity(
    database, client: httpx.AsyncClient, auth, embedder
) -> None:
    dana = await create_owner(database)
    shadow = await shadow_for(database, dana.id)
    embedder.vectors = {
        "I prefer morning meetings.": [1.0, 0.0, 0.0, 0.0],
        "I prefer evening meetings.": [0.0, 1.0, 0.0, 0.0],
        "When should we meet?": [1.0, 0.0, 0.0, 0.0],
    }
    headers = await auth(dana.id)
    await _create(client, headers, kind="preference", content="I prefer morning meetings.")
    await _create(client, headers, kind="preference", content="I prefer evening meetings.")

    response = await client.post(
        "/internal/v1/memories/retrieve",
        json=_retrieval(shadow.id, "When should we meet?", limit=2),
    )

    assert response.status_code == 200
    items = response.json()["memories"]
    assert [item["memory"]["content"] for item in items] == [
        "I prefer morning meetings.",
        "I prefer evening meetings.",
    ]
    assert items[0]["relevance"] > items[1]["relevance"]
    assert all(0.0 <= item["relevance"] <= 1.0 for item in items)


async def test_retrieval_falls_back_to_recent_memories_when_embedding_fails(
    database, client: httpx.AsyncClient, auth, embedder
) -> None:
    dana = await create_owner(database)
    shadow = await shadow_for(database, dana.id)
    headers = await auth(dana.id)
    await _create(client, headers, kind="preference", content="I prefer mornings.")
    await _create(client, headers, kind="fact", content="My sister is called Ana.")
    embedder.fail = True

    response = await client.post(
        "/internal/v1/memories/retrieve",
        json=_retrieval(shadow.id, "Tell me what you know."),
    )

    assert response.status_code == 200
    items = response.json()["memories"]
    assert {item["memory"]["content"] for item in items} == {
        "I prefer mornings.",
        "My sister is called Ana.",
    }
    assert all(item["relevance"] == 0.0 for item in items)


async def test_a_memory_deleted_during_the_reply_is_not_cited(
    database, client: httpx.AsyncClient, auth, embedder
) -> None:
    dana = await create_owner(database)
    shadow = await shadow_for(database, dana.id)
    created = await _create(
        client, await auth(dana.id), kind="boundary", content="Do not share my calendar."
    )

    async def delete_mid_reply(text: str) -> None:
        async with database.session() as session:
            await session.execute(delete(ShadowMemory).where(ShadowMemory.id == created["id"]))
            await session.commit()

    embedder.before = delete_mid_reply
    response = await client.post(
        "/internal/v1/memories/retrieve",
        json=_retrieval(shadow.id, "What may I share?"),
    )

    assert response.status_code == 200
    assert response.json()["memories"] == []


async def test_retrieval_filters_by_kind_and_limit(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_owner(database)
    shadow = await shadow_for(database, dana.id)
    headers = await auth(dana.id)
    await _create(client, headers, kind="preference", content="I prefer mornings.")
    await _create(client, headers, kind="boundary", content="Do not share my calendar.")
    await _create(client, headers, kind="boundary", content="Never call after nine.")
    await _create(client, headers, kind="fact", content="My sister is called Ana.")

    filtered = await client.post(
        "/internal/v1/memories/retrieve",
        json=_retrieval(shadow.id, "What are my boundaries?", kinds=["boundary"]),
    )
    limited = await client.post(
        "/internal/v1/memories/retrieve",
        json=_retrieval(shadow.id, "Tell me everything.", limit=2),
    )

    assert filtered.status_code == 200
    assert {item["memory"]["kind"] for item in filtered.json()["memories"]} == {"boundary"}
    assert len(limited.json()["memories"]) == 2


async def test_retrieval_rejects_a_malformed_shape(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_owner(database)
    shadow = await shadow_for(database, dana.id)

    bad_limit = await client.post(
        "/internal/v1/memories/retrieve",
        json=_retrieval(shadow.id, "Hello", limit=0),
    )
    too_many_kinds = await client.post(
        "/internal/v1/memories/retrieve",
        json=_retrieval(
            shadow.id,
            "Hello",
            kinds=["preference", "boundary", "relationship", "fact", "preference"],
        ),
    )
    unknown = await client.post(
        "/internal/v1/memories/retrieve",
        json={**_retrieval(shadow.id, "Hello"), "confidenceFloor": 0.5},
    )

    for response in (bad_limit, too_many_kinds, unknown):
        assert response.status_code == 400
        assert response.headers["content-type"].startswith("application/problem+json")
        body = response.json()
        assert body["code"] == "malformed_request"
        assert body["status"] == 400
        assert body["correlationId"]


async def test_retrieval_reports_an_unavailable_store(
    database, client: httpx.AsyncClient, app
) -> None:
    class _BrokenService:
        async def retrieve(self, payload):
            raise MemoryProblem.dependency_unavailable()

    app.dependency_overrides[get_memory_service] = lambda: _BrokenService()

    response = await client.post(
        "/internal/v1/memories/retrieve",
        json=_retrieval("shadow-1", "Hello"),
    )

    assert response.status_code == 503
    body = response.json()
    assert body["code"] == "dependency_unavailable"
    assert body["status"] == 503
    assert body["correlationId"]


async def test_retrieval_does_not_require_a_bearer_session(
    database, client: httpx.AsyncClient
) -> None:
    dana = await create_owner(database)
    shadow = await shadow_for(database, dana.id)
    await insert_memory(
        database,
        shadow_id=shadow.id,
        kind=MemoryKind.FACT,
        content="My sister is called Ana.",
        status=MemoryStatus.ACTIVE,
    )

    response = await client.post(
        "/internal/v1/memories/retrieve",
        json=_retrieval(shadow.id, "Tell me about my family."),
    )

    assert response.status_code == 200
    assert len(response.json()["memories"]) == 1
