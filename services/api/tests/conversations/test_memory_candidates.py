"""Candidate memories recorded with the reply that proposed them (FEAT-002).

C-003 revision 5 carries the extracted candidates beside the reply. The
Conversation Service records them through the Memory Service in the same unit of
work as the message and its outcome: a proposed memory is readable for
confirmation, a duplicate set records nothing and downgrades the outcome, a
partial duplicate keeps only the new statement, and a memory failure never loses
the reply.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence

import httpx
import pytest
from conversation_helpers import (
    NOW,
    add_message,
    create_thread,
    create_user,
    get_shadow,
    reply_result,
)
from sqlalchemy import select

from app.memory.schemas import MemoryCandidate, ShadowMemoryRead
from app.persistence.models.conversations import Message
from app.persistence.models.enums import (
    MemoryKind,
    MemoryStatus,
    SenderType,
    ThreadKind,
)
from app.persistence.models.memory import ShadowMemory


async def _owner_thread(database):
    dana = await create_user(database, display_name="Dana Whitfield")
    shadow = await get_shadow(database, dana.id)
    thread = await create_thread(
        database,
        kind=ThreadKind.OWNER_SHADOW,
        participant_ids=[dana.id],
        last_message_at=NOW,
    )
    source = await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.HUMAN,
        body="I prefer morning meetings.",
        sender_user_id=dana.id,
        created_at=NOW,
    )
    return dana, shadow, thread, source


def _candidate(
    content: str,
    *,
    thread_id: str,
    message_id: str,
    kind: MemoryKind = MemoryKind.PREFERENCE,
    confidence: float = 0.8,
) -> dict[str, object]:
    return {
        "kind": kind.value,
        "content": content,
        "confidence": confidence,
        "sourceThreadId": thread_id,
        "sourceMessageId": message_id,
    }


async def _send_statement(
    client: httpx.AsyncClient, headers: dict[str, str], thread_id: str
) -> None:
    response = await client.post(
        f"/v1/threads/{thread_id}/messages",
        json={"body": "I prefer morning meetings."},
        headers={**headers, "Idempotency-Key": "statement"},
    )
    assert response.status_code == 201


async def _newest_reply(database, thread_id: str) -> Message:
    async with database.session() as session:
        row = await session.scalar(
            select(Message)
            .where(Message.thread_id == thread_id, Message.sender_type == SenderType.SHADOW)
            .order_by(Message.created_at.desc(), Message.id.desc())
            .limit(1)
        )
    assert row is not None
    return row


async def _seed_memory(
    database,
    *,
    shadow_id: str,
    content: str,
    status: MemoryStatus = MemoryStatus.PROPOSED,
) -> ShadowMemory:
    memory = ShadowMemory(
        shadow_id=shadow_id,
        kind=MemoryKind.PREFERENCE,
        content=content,
        confidence=0.9,
        status=status,
        created_at=NOW,
        updated_at=NOW,
    )
    async with database.session() as session:
        session.add(memory)
        await session.commit()
    return memory


async def _stored_memories(database, shadow_id: str) -> list[ShadowMemory]:
    async with database.session() as session:
        rows = await session.scalars(
            select(ShadowMemory).where(ShadowMemory.shadow_id == shadow_id)
        )
        return list(rows.all())


async def test_candidates_record_with_the_reply_and_confirm_into_active(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana, _shadow, thread, source = await _owner_thread(database)
    turn_client.result = reply_result(
        memory_outcome="proposed",
        memory_candidates=[
            _candidate(
                "Prefers morning meetings.",
                thread_id=thread.id,
                message_id=source.id,
            )
        ],
    )

    await _send_statement(client, await auth(dana.id), thread.id)

    stored = await _newest_reply(database, thread.id)
    assert stored.memory_outcome == "proposed"

    headers = await auth(dana.id)
    listed = await client.get("/v1/shadow-memories", headers=headers)
    assert listed.status_code == 200
    items = listed.json()["items"]
    assert [(item["content"], item["status"]) for item in items] == [
        ("Prefers morning meetings.", "proposed")
    ]
    assert items[0]["sourceThreadId"] == thread.id
    assert items[0]["sourceMessageId"] == source.id

    confirmed = await client.patch(
        f"/v1/shadow-memories/{items[0]['id']}",
        json={"status": "active"},
        headers=headers,
    )
    assert confirmed.status_code == 200
    assert confirmed.json()["status"] == "active"


async def test_a_proposed_outcome_without_candidates_reports_nothing_extracted(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    """A proposal that names no memory must not claim a memory was proposed."""
    dana, shadow, thread, _source = await _owner_thread(database)
    turn_client.result = reply_result(memory_outcome="proposed")

    await _send_statement(client, await auth(dana.id), thread.id)

    stored = await _newest_reply(database, thread.id)
    assert stored.memory_outcome == "nothing_extracted"
    assert await _stored_memories(database, shadow.id) == []


async def test_all_duplicates_record_nothing_and_downgrade_the_outcome(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana, shadow, thread, source = await _owner_thread(database)
    await _seed_memory(
        database, shadow_id=shadow.id, content="Prefers morning meetings."
    )
    turn_client.result = reply_result(
        memory_outcome="proposed",
        memory_candidates=[
            _candidate(
                "Prefers morning meetings.",
                thread_id=thread.id,
                message_id=source.id,
            )
        ],
    )

    await _send_statement(client, await auth(dana.id), thread.id)

    stored = await _newest_reply(database, thread.id)
    assert stored.memory_outcome == "nothing_extracted"
    assert len(await _stored_memories(database, shadow.id)) == 1


async def test_a_partial_duplicate_records_only_the_new_candidate(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana, shadow, thread, source = await _owner_thread(database)
    await _seed_memory(
        database, shadow_id=shadow.id, content="Prefers morning meetings."
    )
    turn_client.result = reply_result(
        memory_outcome="proposed",
        memory_candidates=[
            _candidate(
                "Prefers morning meetings.",
                thread_id=thread.id,
                message_id=source.id,
            ),
            _candidate(
                "Keeps Friday afternoons free.",
                thread_id=thread.id,
                message_id=source.id,
            ),
        ],
    )

    await _send_statement(client, await auth(dana.id), thread.id)

    stored = await _newest_reply(database, thread.id)
    assert stored.memory_outcome == "proposed"
    contents = {memory.content for memory in await _stored_memories(database, shadow.id)}
    assert contents == {"Prefers morning meetings.", "Keeps Friday afternoons free."}


async def test_a_filtered_candidate_records_nothing_and_reports_nothing_extracted(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana, shadow, thread, source = await _owner_thread(database)
    turn_client.result = reply_result(
        memory_outcome="proposed",
        memory_candidates=[
            _candidate("   ", thread_id=thread.id, message_id=source.id)
        ],
    )

    await _send_statement(client, await auth(dana.id), thread.id)

    stored = await _newest_reply(database, thread.id)
    assert stored.memory_outcome == "nothing_extracted"
    assert await _stored_memories(database, shadow.id) == []


class _FailingMemoryProposals:
    """A memory boundary that cannot answer, to prove the reply survives."""

    async def record_candidates(
        self,
        session,
        *,
        shadow_id: str,
        candidates: Sequence[MemoryCandidate],
        source_thread_id: str | None = None,
    ) -> list[ShadowMemoryRead]:
        raise RuntimeError("the memory store is unavailable")


async def test_a_recording_failure_keeps_the_reply_and_logs_the_turn(
    app,
    database,
    client: httpx.AsyncClient,
    auth,
    turn_client,
    caplog: pytest.LogCaptureFixture,
) -> None:
    dana, shadow, thread, source = await _owner_thread(database)
    app.state.memory_proposal_writer = _FailingMemoryProposals()
    turn_client.result = reply_result(
        memory_outcome="proposed",
        memory_candidates=[
            _candidate(
                "Prefers morning meetings.",
                thread_id=thread.id,
                message_id=source.id,
            )
        ],
    )

    with caplog.at_level(logging.WARNING, logger="app.conversations"):
        await _send_statement(client, await auth(dana.id), thread.id)

    stored = await _newest_reply(database, thread.id)
    assert stored.memory_outcome == "nothing_extracted"
    assert await _stored_memories(database, shadow.id) == []
    assert "memory candidates were not recorded" in caplog.text
