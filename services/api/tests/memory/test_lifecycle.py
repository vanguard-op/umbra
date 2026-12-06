"""Memory lifecycle, correction, and contradiction rules (FEAT-002)."""

from __future__ import annotations

import logging
from datetime import UTC, datetime

import httpx
from sqlalchemy import delete, func, select

from app.memory.config import get_memory_settings
from app.memory.repository import SqlMemoryRepository
from app.memory.schemas import MemoryCandidate
from app.memory.service import MemoryService
from app.persistence.models.conversations import Message, Thread
from app.persistence.models.enums import MemoryKind, MemoryStatus
from app.persistence.models.memory import ShadowMemory
from tests.memory.helpers import (
    FakeEmbedder,
    create_message,
    create_owner,
    create_thread,
    insert_memory,
    read_memory,
    shadow_for,
)


class _NoShadowLookup:
    async def get_for_owner(self, user_id: str):
        raise AssertionError("this test does not resolve an owner")


async def test_confirming_a_proposed_memory_activates_it(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_owner(database)
    shadow = await shadow_for(database, dana.id)
    thread = await create_thread(database)
    proposed = await insert_memory(
        database,
        shadow_id=shadow.id,
        content="I prefer morning meetings.",
        status=MemoryStatus.PROPOSED,
        confidence=0.74,
        source_thread_id=thread.id,
    )

    confirmed = await client.patch(
        f"/v1/shadow-memories/{proposed['id']}",
        json={"status": "active"},
        headers=await auth(dana.id),
    )

    assert confirmed.status_code == 200
    body = confirmed.json()
    assert body["id"] == proposed["id"]
    assert body["status"] == "active"
    assert body["confidence"] == 0.74
    assert body["sourceThreadId"] == thread.id

    active = await client.get(
        "/v1/shadow-memories", params={"status": "active"}, headers=await auth(dana.id)
    )
    assert [item["id"] for item in active.json()["items"]] == [proposed["id"]]


async def test_correcting_an_active_memory_keeps_the_prior_text(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_owner(database)
    headers = await auth(dana.id)
    created = await client.post(
        "/v1/shadow-memories",
        json={"kind": "preference", "content": "I prefer morning meetings."},
        headers=headers,
    )
    original_id = created.json()["id"]

    corrected = await client.patch(
        f"/v1/shadow-memories/{original_id}",
        json={"content": "I prefer afternoon meetings."},
        headers=headers,
    )

    assert corrected.status_code == 200
    body = corrected.json()
    assert body["id"] != original_id
    assert body["content"] == "I prefer afternoon meetings."
    assert body["status"] == "active"

    prior = await read_memory(database, original_id)
    assert prior is not None
    assert prior.status == MemoryStatus.CORRECTED
    assert prior.content == "I prefer morning meetings."

    active = await client.get("/v1/shadow-memories", params={"status": "active"}, headers=headers)
    assert [item["content"] for item in active.json()["items"]] == ["I prefer afternoon meetings."]


async def test_only_an_active_correction_emits_evt_030(
    database, client: httpx.AsyncClient, auth, caplog
) -> None:
    """EVT-030 fires once for an active correction and carries the kind alone."""
    caplog.set_level(logging.INFO, logger="app.memory.telemetry")
    dana = await create_owner(database)
    shadow = await shadow_for(database, dana.id)
    headers = await auth(dana.id)

    proposed = await insert_memory(
        database,
        shadow_id=shadow.id,
        kind=MemoryKind.BOUNDARY,
        content="Do not share my calendar.",
        status=MemoryStatus.PROPOSED,
    )
    proposed_edit = await client.patch(
        f"/v1/shadow-memories/{proposed['id']}",
        json={"content": "Do not share my work calendar."},
        headers=headers,
    )
    assert proposed_edit.status_code == 200

    created = await client.post(
        "/v1/shadow-memories",
        json={"kind": "preference", "content": "I prefer morning meetings."},
        headers=headers,
    )
    original_id = created.json()["id"]
    corrected = await client.patch(
        f"/v1/shadow-memories/{original_id}",
        json={"content": "I prefer afternoon meetings."},
        headers=headers,
    )
    assert corrected.status_code == 200

    events = [
        record
        for record in caplog.records
        if getattr(record, "eventId", None) == "EVT-030"
    ]
    assert len(events) == 1
    event = events[0]
    assert event.event == "memory_corrected"
    assert event.kind == "preference"
    assert event.userId == dana.id
    assert "afternoon" not in repr(event.__dict__)
    assert "calendar" not in repr(event.__dict__)


async def test_correcting_a_proposed_memory_replaces_the_statement_in_place(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_owner(database)
    shadow = await shadow_for(database, dana.id)
    proposed = await insert_memory(
        database,
        shadow_id=shadow.id,
        content="I prefer mornings.",
        status=MemoryStatus.PROPOSED,
    )

    corrected = await client.patch(
        f"/v1/shadow-memories/{proposed['id']}",
        json={"content": "I prefer afternoons."},
        headers=await auth(dana.id),
    )

    assert corrected.status_code == 200
    body = corrected.json()
    assert body["id"] == proposed["id"]
    assert body["content"] == "I prefer afternoons."
    assert body["status"] == "proposed"


async def test_a_newer_confirmed_memory_wins_and_flags_the_older(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_owner(database)
    headers = await auth(dana.id)
    first = await client.post(
        "/v1/shadow-memories",
        json={"kind": "preference", "content": "I prefer morning meetings."},
        headers=headers,
    )
    second = await client.post(
        "/v1/shadow-memories",
        json={"kind": "preference", "content": "I do not prefer morning meetings."},
        headers=headers,
    )

    assert first.status_code == 201
    assert second.status_code == 201
    first_id = first.json()["id"]
    second_id = second.json()["id"]

    older = await read_memory(database, first_id)
    assert older is not None
    assert older.status == MemoryStatus.PROPOSED

    active = await client.get("/v1/shadow-memories", params={"status": "active"}, headers=headers)
    assert [item["id"] for item in active.json()["items"]] == [second_id]
    flagged = await client.get(
        "/v1/shadow-memories", params={"status": "proposed"}, headers=headers
    )
    assert [item["id"] for item in flagged.json()["items"]] == [first_id]


async def test_confirming_a_contradiction_after_the_older_memory_flags_it(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_owner(database)
    shadow = await shadow_for(database, dana.id)
    headers = await auth(dana.id)
    first = await client.post(
        "/v1/shadow-memories",
        json={"kind": "preference", "content": "I prefer morning meetings."},
        headers=headers,
    )
    proposed = await insert_memory(
        database,
        shadow_id=shadow.id,
        kind=MemoryKind.PREFERENCE,
        content="I do not prefer morning meetings.",
        status=MemoryStatus.PROPOSED,
    )

    confirmed = await client.patch(
        f"/v1/shadow-memories/{proposed['id']}",
        json={"status": "active"},
        headers=headers,
    )

    assert confirmed.status_code == 200
    assert confirmed.json()["status"] == "active"
    older = await read_memory(database, first.json()["id"])
    assert older is not None
    assert older.status == MemoryStatus.PROPOSED


async def test_client_cannot_set_the_corrected_state(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_owner(database)
    headers = await auth(dana.id)
    created = await client.post(
        "/v1/shadow-memories",
        json={"kind": "fact", "content": "My sister is called Ana."},
        headers=headers,
    )

    response = await client.patch(
        f"/v1/shadow-memories/{created.json()['id']}",
        json={"status": "corrected"},
        headers=headers,
    )

    assert response.status_code == 409


async def test_a_deleted_memory_cannot_be_edited(database, client: httpx.AsyncClient, auth) -> None:
    dana = await create_owner(database)
    headers = await auth(dana.id)
    created = await client.post(
        "/v1/shadow-memories",
        json={"kind": "fact", "content": "My sister is called Ana."},
        headers=headers,
    )
    memory_id = created.json()["id"]
    await client.delete(f"/v1/shadow-memories/{memory_id}", headers=headers)

    response = await client.patch(
        f"/v1/shadow-memories/{memory_id}",
        json={"status": "active"},
        headers=headers,
    )

    assert response.status_code == 409


async def test_deleting_the_source_thread_keeps_the_statement(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_owner(database)
    shadow = await shadow_for(database, dana.id)
    thread = await create_thread(database)
    proposed = await insert_memory(
        database,
        shadow_id=shadow.id,
        content="I prefer morning meetings.",
        status=MemoryStatus.PROPOSED,
        source_thread_id=thread.id,
    )
    async with database.session() as session:
        await session.execute(delete(Thread).where(Thread.id == thread.id))
        await session.commit()

    confirmed = await client.patch(
        f"/v1/shadow-memories/{proposed['id']}",
        json={"status": "active"},
        headers=await auth(dana.id),
    )

    assert confirmed.status_code == 200
    body = confirmed.json()
    assert body["content"] == "I prefer morning meetings."
    assert "sourceThreadId" not in body


async def test_deleting_the_source_message_keeps_the_thread_link(
    database, client: httpx.AsyncClient, auth
) -> None:
    """FEAT-002: the source-message deletion clears only the message link."""
    dana = await create_owner(database)
    shadow = await shadow_for(database, dana.id)
    thread = await create_thread(database)
    message = await create_message(database, thread_id=thread.id)
    proposed = await insert_memory(
        database,
        shadow_id=shadow.id,
        content="I prefer morning meetings.",
        status=MemoryStatus.PROPOSED,
        source_thread_id=thread.id,
        source_message_id=message.id,
    )
    async with database.session() as session:
        await session.execute(delete(Message).where(Message.id == message.id))
        await session.commit()

    confirmed = await client.patch(
        f"/v1/shadow-memories/{proposed['id']}",
        json={"status": "active"},
        headers=await auth(dana.id),
    )

    assert confirmed.status_code == 200
    body = confirmed.json()
    assert body["content"] == "I prefer morning meetings."
    assert body["sourceThreadId"] == thread.id
    assert "sourceMessageId" not in body

    stored = await read_memory(database, proposed["id"])
    assert stored is not None
    assert stored.source_thread_id == thread.id
    assert stored.source_message_id is None


async def test_deleting_the_source_thread_clears_both_source_links(
    database, client: httpx.AsyncClient, auth
) -> None:
    """FEAT-002: the thread deletion clears the thread and message links."""
    dana = await create_owner(database)
    shadow = await shadow_for(database, dana.id)
    thread = await create_thread(database)
    message = await create_message(database, thread_id=thread.id)
    proposed = await insert_memory(
        database,
        shadow_id=shadow.id,
        content="My sister is called Ana.",
        status=MemoryStatus.PROPOSED,
        source_thread_id=thread.id,
        source_message_id=message.id,
    )
    async with database.session() as session:
        await session.execute(delete(Thread).where(Thread.id == thread.id))
        await session.commit()

    confirmed = await client.patch(
        f"/v1/shadow-memories/{proposed['id']}",
        json={"status": "active"},
        headers=await auth(dana.id),
    )

    assert confirmed.status_code == 200
    body = confirmed.json()
    assert body["content"] == "My sister is called Ana."
    assert "sourceThreadId" not in body
    assert "sourceMessageId" not in body

    stored = await read_memory(database, proposed["id"])
    assert stored is not None
    assert stored.source_thread_id is None
    assert stored.source_message_id is None


async def test_correcting_an_active_memory_keeps_its_source_message(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_owner(database)
    shadow = await shadow_for(database, dana.id)
    thread = await create_thread(database)
    message = await create_message(database, thread_id=thread.id)
    original = await insert_memory(
        database,
        shadow_id=shadow.id,
        content="I prefer morning meetings.",
        status=MemoryStatus.ACTIVE,
        source_thread_id=thread.id,
        source_message_id=message.id,
    )

    corrected = await client.patch(
        f"/v1/shadow-memories/{original['id']}",
        json={"content": "I prefer afternoon meetings."},
        headers=await auth(dana.id),
    )

    assert corrected.status_code == 200
    body = corrected.json()
    assert body["sourceThreadId"] == thread.id
    assert body["sourceMessageId"] == message.id


async def test_record_candidates_stores_proposed_memories_with_source_and_confidence(
    database, app
) -> None:
    dana = await create_owner(database)
    shadow = await shadow_for(database, dana.id)
    thread = await create_thread(database)
    message = await create_message(database, thread_id=thread.id)

    async with database.session() as session:
        service = MemoryService(
            repository=SqlMemoryRepository(session),
            shadows=_NoShadowLookup(),  # type: ignore[arg-type]
            embedder=FakeEmbedder(),
            index=app.state.memory_index,
            settings=get_memory_settings(),
            commit=session.commit,
            clock=lambda: datetime(2026, 12, 5, 9, 0, tzinfo=UTC),
        )
        created = await service.record_candidates(
            shadow_id=shadow.id,
            source_thread_id=thread.id,
            candidates=[
                MemoryCandidate(
                    kind=MemoryKind.PREFERENCE,
                    content="I prefer morning meetings.",
                    confidence=0.81,
                    source_message_id=message.id,
                ),
                MemoryCandidate(
                    kind=MemoryKind.FACT,
                    content="My sister is called Ana.",
                    confidence=0.66,
                    source_thread_id=thread.id,
                    source_message_id=message.id,
                ),
            ],
        )

    assert [item.status for item in created] == [
        MemoryStatus.PROPOSED,
        MemoryStatus.PROPOSED,
    ]
    assert [item.confidence for item in created] == [0.81, 0.66]
    assert [item.source_thread_id for item in created] == [thread.id, thread.id]
    assert [item.source_message_id for item in created] == [message.id, message.id]
    async with database.session() as session:
        rows = (await session.scalars(select(ShadowMemory).order_by(ShadowMemory.created_at))).all()
    assert len(rows) == 2
    assert all(row.status == MemoryStatus.PROPOSED for row in rows)
    assert all(row.source_message_id == message.id for row in rows)


async def test_empty_extraction_stores_nothing(database, app) -> None:
    dana = await create_owner(database)
    shadow = await shadow_for(database, dana.id)

    async with database.session() as session:
        service = MemoryService(
            repository=SqlMemoryRepository(session),
            shadows=_NoShadowLookup(),  # type: ignore[arg-type]
            embedder=FakeEmbedder(),
            index=app.state.memory_index,
            settings=get_memory_settings(),
            commit=session.commit,
        )
        created = await service.record_candidates(
            shadow_id=shadow.id,
            candidates=[],
        )

    assert created == []
    async with database.session() as session:
        count = await session.scalar(select(func.count()).select_from(ShadowMemory))
    assert count == 0
