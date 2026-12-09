"""Thread.closedAt is written once on close and carried by every projection.

FEAT-004 ends a thread on a settled outcome, a block, a friendship revoke, or a
consent withdrawal; C-001 revision 19 and C-005 revision 4 carry the close time
the digest files the thread by (FEAT-012, Screen 27).
"""

from __future__ import annotations

import httpx
from conversation_helpers import (
    NOW,
    create_friendship,
    create_thread,
    create_user,
    reply_result,
)

from app.conversations.service import close_shadow_threads_for_pair
from app.persistence.models.conversations import Thread
from app.persistence.models.enums import ThreadKind, ThreadStatus


async def _pair_thread(database):
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    await create_friendship(database, requester_id=dana.id, addressee_id=jonas.id)
    thread = await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, jonas.id],
        last_message_at=NOW,
    )
    return dana, jonas, thread


async def _thread_row(database, thread_id: str) -> Thread:
    async with database.session() as session:
        row = await session.get(Thread, thread_id)
        assert row is not None
        return row


async def _closed_at(database, thread_id: str):
    return (await _thread_row(database, thread_id)).closed_at


async def test_a_settled_outcome_records_and_projects_the_close_time(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana, _jonas, thread = await _pair_thread(database)
    turn_client.result = reply_result(
        body="Confirmed: Thursday at 7:00 at the Blue Door, no cost.",
        intent="confirmation",
    )
    headers = await auth(dana.id)

    await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Book it."},
        headers={**headers, "Idempotency-Key": "confirm"},
    )
    detail = await client.get(f"/v1/threads/{thread.id}", headers=headers)
    listed = await client.get("/v1/threads", headers=headers)

    assert detail.json()["thread"]["status"] == "closed"
    closed_at = detail.json()["thread"]["closedAt"]
    assert closed_at is not None
    assert await _closed_at(database, thread.id) is not None
    row = next(
        item for item in listed.json()["items"] if item["thread"]["id"] == thread.id
    )
    assert row["thread"]["closedAt"] == closed_at


async def test_a_later_change_never_moves_the_close_time(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _jonas, thread = await _pair_thread(database)
    headers = await auth(dana.id)
    closed = await client.patch(
        f"/v1/threads/{thread.id}", json={"status": "closed"}, headers=headers
    )
    assert closed.status_code == 200
    closed_at = closed.json()["closedAt"]
    assert closed_at is not None

    refused = await client.patch(
        f"/v1/threads/{thread.id}", json={"status": "active"}, headers=headers
    )
    reread = await client.get(f"/v1/threads/{thread.id}", headers=headers)

    assert refused.status_code == 409
    assert reread.json()["thread"]["closedAt"] == closed_at


async def test_a_relationship_transition_writes_the_close_time_once(database) -> None:
    dana, jonas, thread = await _pair_thread(database)

    async with database.unit_of_work() as uow:
        await close_shadow_threads_for_pair(
            uow.session, first_user_id=dana.id, second_user_id=jonas.id
        )
    first = await _closed_at(database, thread.id)
    assert first is not None

    async with database.unit_of_work() as uow:
        await close_shadow_threads_for_pair(
            uow.session, first_user_id=dana.id, second_user_id=jonas.id
        )
    second = await _closed_at(database, thread.id)

    assert second == first
    assert (await _thread_row(database, thread.id)).status is ThreadStatus.CLOSED


async def test_the_thread_context_carries_the_close_time(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _jonas, thread = await _pair_thread(database)
    headers = await auth(dana.id)
    closed = await client.patch(
        f"/v1/threads/{thread.id}", json={"status": "closed"}, headers=headers
    )
    closed_at = closed.json()["closedAt"]

    context = await client.post(
        "/internal/v1/thread-context",
        json={"threadId": thread.id, "messageLimit": 50},
    )

    assert context.status_code == 200
    assert context.json()["thread"]["closedAt"] == closed_at
