"""Held-message projections in conversation reads (FEAT-011, Screen 8; C-001)."""

from __future__ import annotations

from datetime import timedelta
from uuid import uuid4

import httpx
from conversation_helpers import NOW, add_message, create_thread, create_user
from sqlalchemy import select

from app.persistence.models.conversations import Message, MessageHold
from app.persistence.models.enums import (
    MessageHoldCategory,
    MessageHoldStatus,
    MessageStatus,
    SenderType,
    ThreadKind,
)
from app.persistence.models.identity import Shadow


async def _held_message(database):
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    thread = await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, jonas.id],
    )
    message = await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.SHADOW,
        body="A reply the safety check withheld.",
        sender_shadow_id=(await _shadow_id(database, dana.id)),
        disclosure_label="Dana's shadow",
    )
    reviewer = await create_user(database, display_name="Rae Reviewer")
    reviewer_id = reviewer.id
    async with database.session() as session:
        message = await session.get(Message, message.id)
        message.status = MessageStatus.HELD
        hold = MessageHold(
            id=str(uuid4()),
            message_id=message.id,
            category=MessageHoldCategory.SELF_HARM,
            severity=0.91,
            reason="The reply was classified as self_harm above the delivery threshold.",
            status=MessageHoldStatus.HELD,
            reviewed_by_user_id=reviewer_id,
            reviewed_at=NOW + timedelta(minutes=2),
            created_at=NOW + timedelta(minutes=1),
        )
        session.add(hold)
        await session.commit()
    return dana, thread, message, reviewer_id


async def _shadow_id(database, user_id: str) -> str:
    async with database.session() as session:
        return await session.scalar(select(Shadow.id).where(Shadow.user_id == user_id))


async def test_the_message_page_exposes_the_hold_reason_and_status(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, thread, message, reviewer_id = await _held_message(database)

    response = await client.get(
        f"/v1/threads/{thread.id}/messages", headers=await auth(dana.id)
    )

    assert response.status_code == 200
    items = response.json()["items"]
    held = next(item for item in items if item["message"]["id"] == message.id)
    assert held["message"]["status"] == "held"
    assert held["hold"]["category"] == "self_harm"
    assert held["hold"]["severity"] == 0.91
    assert held["hold"]["status"] == "held"
    assert held["hold"]["reason"]
    assert held["hold"]["reviewedAt"]
    # C-001: reviewer identity never reaches the sender-facing projection.
    assert "reviewedByUserId" not in held["hold"]
    assert reviewer_id not in response.text


async def test_a_message_without_a_hold_omits_the_hold_projection(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, thread, _message, _reviewer_id = await _held_message(database)
    plain = await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.HUMAN,
        body="An ordinary message.",
        sender_user_id=dana.id,
    )

    response = await client.get(
        f"/v1/threads/{thread.id}/messages", headers=await auth(dana.id)
    )

    assert response.status_code == 200
    item = next(
        item
        for item in response.json()["items"]
        if item["message"]["id"] == plain.id
    )
    assert "hold" not in item
    assert "hold" not in item["message"]
