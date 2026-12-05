"""Owner takeover rules (FEAT-004; C-001)."""

from __future__ import annotations

import logging

import httpx
from conversation_helpers import NOW, create_thread, create_user

from app.persistence.models.conversations import Thread
from app.persistence.models.enums import SenderType, ThreadKind, ThreadStatus


async def _thread(database):
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    thread = await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, jonas.id],
        last_message_at=NOW,
    )
    return dana, jonas, thread


async def test_takeover_records_the_owner_and_stops_the_shadow(
    database, client: httpx.AsyncClient, auth, caplog
) -> None:
    dana, _jonas, thread = await _thread(database)
    headers = await auth(dana.id)
    caplog.set_level(logging.INFO, logger="app.conversations.analytics")

    response = await client.post(f"/v1/threads/{thread.id}/takeover", headers=headers)
    messages = await client.get(
        f"/v1/threads/{thread.id}/messages", headers=headers
    )

    assert response.status_code == 200
    assert response.json()["thread"]["status"] == "active"
    notice = messages.json()["items"][0]["message"]
    assert notice["senderType"] == "system"
    assert notice["disclosureLabel"] == "Human takeover"
    assert "Dana Whitfield" in notice["body"]
    started = [
        record
        for record in caplog.records
        if getattr(record, "eventId", None) == "EVT-012"
    ]
    assert len(started) == 1
    assert started[0].userId == dana.id


async def test_a_second_takeover_conflicts(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _jonas, thread = await _thread(database)
    headers = await auth(dana.id)
    await client.post(f"/v1/threads/{thread.id}/takeover", headers=headers)

    second = await client.post(f"/v1/threads/{thread.id}/takeover", headers=headers)

    assert second.status_code == 409


async def test_a_closed_thread_cannot_be_taken_over(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _jonas, thread = await _thread(database)
    async with database.session() as session:
        row = await session.get(Thread, thread.id)
        row.status = ThreadStatus.CLOSED
        await session.commit()
    headers = await auth(dana.id)

    response = await client.post(f"/v1/threads/{thread.id}/takeover", headers=headers)

    assert response.status_code == 409


async def test_a_non_participant_cannot_take_over(
    database, client: httpx.AsyncClient, auth
) -> None:
    _dana, _jonas, thread = await _thread(database)
    outsider = await create_user(database, display_name="Priya Raman")
    headers = await auth(outsider.id)

    response = await client.post(f"/v1/threads/{thread.id}/takeover", headers=headers)

    assert response.status_code == 404


async def test_takeover_does_not_create_a_shadow_message(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _jonas, thread = await _thread(database)
    headers = await auth(dana.id)

    await client.post(f"/v1/threads/{thread.id}/takeover", headers=headers)
    messages = await client.get(
        f"/v1/threads/{thread.id}/messages", headers=headers
    )

    assert all(
        item["message"]["senderType"] != SenderType.SHADOW.value
        for item in messages.json()["items"]
    )
