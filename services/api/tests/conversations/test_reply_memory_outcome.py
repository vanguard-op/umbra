"""The memory outcome recorded on a persisted shadow reply (FEAT-002; C-001, C-003).

The Shadow Runtime decides the outcome for an owner statement and carries it on
the C-003 reply; this module records exactly that value on the Message the owner
already reads. Every case the runtime can report is covered, plus the replies
that must stay null: a shadow-to-shadow answer, a system opening turn, and a row
recorded before the property existed.
"""

from __future__ import annotations

import httpx
from conversation_helpers import (
    NOW,
    add_message,
    build_service,
    create_friendship,
    create_thread,
    create_user,
    get_shadow,
    reply_result,
)
from sqlalchemy import select

from app.conversations.schemas import TurnReply
from app.persistence.models.conversations import Message
from app.persistence.models.enums import SenderType, ThreadKind


async def _owner_thread(database):
    dana = await create_user(database, display_name="Dana Whitfield")
    shadow = await get_shadow(database, dana.id)
    thread = await create_thread(
        database,
        kind=ThreadKind.OWNER_SHADOW,
        participant_ids=[dana.id],
        last_message_at=NOW,
    )
    return dana, shadow, thread


async def _send_statement(client, headers, thread_id, *, key: str = "statement") -> None:
    response = await client.post(
        f"/v1/threads/{thread_id}/messages",
        json={"body": "I prefer morning meetings."},
        headers={**headers, "Idempotency-Key": key},
    )
    assert response.status_code == 201


async def _newest_message(database, thread_id: str) -> Message:
    async with database.session() as session:
        row = await session.scalar(
            select(Message)
            .where(Message.thread_id == thread_id, Message.sender_type == SenderType.SHADOW)
            .order_by(Message.created_at.desc(), Message.id.desc())
            .limit(1)
        )
    assert row is not None
    return row


async def _reply_projection(client, headers, thread_id: str) -> dict:
    listed = await client.get(f"/v1/threads/{thread_id}/messages", headers=headers)
    assert listed.status_code == 200
    return listed.json()["items"][0]["message"]


async def test_a_proposed_memory_outcome_is_persisted_and_projected(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana, _shadow, thread = await _owner_thread(database)
    source = await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.HUMAN,
        body="I prefer morning meetings.",
        sender_user_id=dana.id,
        created_at=NOW,
    )
    turn_client.result = reply_result(
        memory_outcome="proposed",
        memory_candidates=[
            {
                "kind": "preference",
                "content": "Prefers morning meetings.",
                "confidence": 0.8,
                "sourceThreadId": thread.id,
                "sourceMessageId": source.id,
            }
        ],
    )

    await _send_statement(client, await auth(dana.id), thread.id)

    stored = await _newest_message(database, thread.id)
    assert stored.memory_outcome == "proposed"
    projected = await _reply_projection(client, await auth(dana.id), thread.id)
    assert projected["memoryOutcome"] == "proposed"


async def test_a_nothing_extracted_outcome_is_persisted(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana, _shadow, thread = await _owner_thread(database)
    turn_client.result = reply_result(memory_outcome="nothing_extracted")

    await _send_statement(client, await auth(dana.id), thread.id)

    stored = await _newest_message(database, thread.id)
    assert stored.memory_outcome == "nothing_extracted"
    projected = await _reply_projection(client, await auth(dana.id), thread.id)
    assert projected["memoryOutcome"] == "nothing_extracted"


async def test_a_limited_outcome_is_persisted(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana, _shadow, thread = await _owner_thread(database)
    turn_client.result = reply_result(memory_outcome="limited")

    await _send_statement(client, await auth(dana.id), thread.id)

    stored = await _newest_message(database, thread.id)
    assert stored.memory_outcome == "limited"
    projected = await _reply_projection(client, await auth(dana.id), thread.id)
    assert projected["memoryOutcome"] == "limited"


async def test_an_empty_extraction_below_threshold_reads_nothing_extracted(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    """The runtime drops every below-threshold candidate and reports nothing_extracted."""
    dana, _shadow, thread = await _owner_thread(database)
    turn_client.result = reply_result(memory_outcome="nothing_extracted", memory_candidates=[])

    await _send_statement(client, await auth(dana.id), thread.id)

    stored = await _newest_message(database, thread.id)
    assert stored.memory_outcome == "nothing_extracted"


async def test_a_retrieval_fallback_keeps_the_turns_normal_outcome(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    """A vector-index fallback is not limited; the runtime reports proposed."""
    dana, _shadow, thread = await _owner_thread(database)
    source = await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.HUMAN,
        body="I prefer morning meetings.",
        sender_user_id=dana.id,
        created_at=NOW,
    )
    turn_client.result = reply_result(
        memory_outcome="proposed",
        memory_candidates=[
            {
                "kind": "preference",
                "content": "Prefers morning meetings.",
                "confidence": 0.8,
                "sourceThreadId": thread.id,
                "sourceMessageId": source.id,
            }
        ],
    )

    await _send_statement(client, await auth(dana.id), thread.id)

    stored = await _newest_message(database, thread.id)
    assert stored.memory_outcome == "proposed"
    assert stored.memory_outcome != "limited"


async def test_a_shadow_to_shadow_reply_records_no_outcome(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    await create_friendship(database, requester_id=dana.id, addressee_id=jonas.id)
    thread = await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, jonas.id],
        last_message_at=NOW,
    )
    # A defensive case: even a misbehaving runtime value never lands on a
    # shadow-to-shadow reply.
    turn_client.result = reply_result(memory_outcome="proposed")

    await _send_statement(client, await auth(dana.id), thread.id)

    stored = await _newest_message(database, thread.id)
    assert stored.memory_outcome is None
    projected = await _reply_projection(client, await auth(dana.id), thread.id)
    assert "memoryOutcome" not in projected


async def test_a_system_opening_turn_records_no_outcome(
    database, turn_client
) -> None:
    dana, shadow, thread = await _owner_thread(database)
    service = build_service(database, turn_client)

    # A session now opens with no turn at all (#577); the guarantee still holds
    # for any system-authored turn that does run.
    await service._apply_result(
        thread.id,
        reply_result(memory_outcome="proposed"),
        owner_shadow_id=shadow.id,
        owner_user_id=dana.id,
        turn_key=f"{thread.id}:opening",
        sender_type=SenderType.SYSTEM,
    )

    stored = await _newest_message(database, thread.id)
    assert stored.memory_outcome is None


async def test_a_reply_recorded_before_the_outcome_existed_reads_null(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, shadow, thread = await _owner_thread(database)
    await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.SHADOW,
        body="An older reply.",
        disclosure_label="Dana's shadow, an AI agent",
        sender_shadow_id=shadow.id,
        created_at=NOW,
    )

    projected = await _reply_projection(client, await auth(dana.id), thread.id)

    assert "memoryOutcome" not in projected


def test_the_wire_reply_accepts_a_missing_outcome_as_null() -> None:
    """C-003 revision 5 keeps the outcome optional: an absent member means null."""
    reply = TurnReply.model_validate(
        {"body": "Thursday works.", "intent": "confirmation", "disclosureLabel": "Dana's shadow"}
    )

    assert reply.memoryOutcome is None


def test_the_wire_reply_accepts_each_declared_outcome() -> None:
    for outcome in ("proposed", "nothing_extracted", "limited"):
        reply = TurnReply.model_validate(
            {
                "body": "Thursday works.",
                "intent": "confirmation",
                "disclosureLabel": "Dana's shadow",
                "memoryOutcome": outcome,
            }
        )
        assert reply.memoryOutcome == outcome
