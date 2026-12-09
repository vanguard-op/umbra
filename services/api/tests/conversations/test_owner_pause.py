"""Owner pause and resume rules on the thread API (FEAT-004; C-001 rev 14).

Screen 8 offers Pause and Resume to the two owners of a shadow thread. The owner
cause is independent of a safety review or a provider outage, only the owner who
set it may resume it, and the thread stays paused until every cause clears.
"""

from __future__ import annotations

import logging

import httpx
import pytest
from conversation_helpers import (
    NOW,
    create_block,
    create_friendship,
    create_thread,
    create_user,
)

from app.persistence.models.conversations import Thread
from app.persistence.models.enums import (
    FriendshipStatus,
    ShadowConsent,
    ThreadKind,
    ThreadStatus,
)
from app.persistence.models.social import Friendship


async def _pair(database):
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    friendship = await create_friendship(
        database, requester_id=dana.id, addressee_id=jonas.id
    )
    thread = await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, jonas.id],
        last_message_at=NOW,
    )
    return dana, jonas, friendship, thread


async def test_an_owner_pause_records_the_owner_cause(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _jonas, _friendship, thread = await _pair(database)

    response = await client.patch(
        f"/v1/threads/{thread.id}",
        json={"status": "paused"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "paused"
    assert body["pauseCauses"] == ["owner"]
    assert body["pausedByUserId"] == dana.id
    assert body["pausedAt"] is not None


async def test_the_thread_list_carries_the_owner_pause(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, jonas, _friendship, thread = await _pair(database)
    headers = await auth(dana.id)
    await client.patch(
        f"/v1/threads/{thread.id}", json={"status": "paused"}, headers=headers
    )

    page = await client.get("/v1/threads", headers=headers)
    detail = await client.get(f"/v1/threads/{thread.id}", headers=await auth(jonas.id))

    assert page.status_code == 200
    row = next(item for item in page.json()["items"] if item["thread"]["id"] == thread.id)
    assert row["thread"]["status"] == "paused"
    assert row["thread"]["pauseCauses"] == ["owner"]
    assert row["thread"]["pausedByUserId"] == dana.id
    assert row["waitingForOwner"] is False
    assert detail.json()["thread"]["pauseCauses"] == ["owner"]


async def test_resume_clears_only_the_owner_cause(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _jonas, _friendship, thread = await _pair(database)
    async with database.session() as session:
        row = await session.get(Thread, thread.id)
        row.status = ThreadStatus.PAUSED
        row.pause_causes = ["safety", "owner"]
        row.paused_by_user_id = dana.id
        row.paused_at = NOW
        await session.commit()

    response = await client.patch(
        f"/v1/threads/{thread.id}",
        json={"status": "active"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "paused"
    assert body["pauseCauses"] == ["safety"]
    assert "pausedByUserId" not in body
    assert "pausedAt" not in body


async def test_resume_activates_the_thread_when_no_cause_remains(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _jonas, _friendship, thread = await _pair(database)
    async with database.session() as session:
        row = await session.get(Thread, thread.id)
        row.status = ThreadStatus.PAUSED
        row.pause_causes = ["owner"]
        row.paused_by_user_id = dana.id
        row.paused_at = NOW
        await session.commit()

    response = await client.patch(
        f"/v1/threads/{thread.id}",
        json={"status": "active"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "active"
    assert body["pauseCauses"] == []


async def test_a_pause_keeps_the_safety_and_provider_causes(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _jonas, _friendship, thread = await _pair(database)
    async with database.session() as session:
        row = await session.get(Thread, thread.id)
        row.status = ThreadStatus.PAUSED
        row.pause_causes = ["safety", "provider"]
        await session.commit()

    response = await client.patch(
        f"/v1/threads/{thread.id}",
        json={"status": "paused"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "paused"
    assert body["pauseCauses"] == ["safety", "provider", "owner"]
    assert body["pausedByUserId"] == dana.id
    assert body["pausedAt"] is not None


async def test_another_participant_cannot_resume_the_pause(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, jonas, _friendship, thread = await _pair(database)
    async with database.session() as session:
        row = await session.get(Thread, thread.id)
        row.status = ThreadStatus.PAUSED
        row.pause_causes = ["owner"]
        row.paused_by_user_id = dana.id
        row.paused_at = NOW
        await session.commit()

    response = await client.patch(
        f"/v1/threads/{thread.id}",
        json={"status": "active"},
        headers=await auth(jonas.id),
    )
    after = await client.get(f"/v1/threads/{thread.id}", headers=await auth(dana.id))

    assert response.status_code == 403
    assert after.json()["thread"]["status"] == "paused"
    assert after.json()["thread"]["pauseCauses"] == ["owner"]
    assert after.json()["thread"]["pausedByUserId"] == dana.id


@pytest.mark.parametrize("cause", ["safety", "provider"])
async def test_a_system_pause_is_not_owner_resumable(
    database, client: httpx.AsyncClient, auth, cause: str
) -> None:
    dana, _jonas, _friendship, thread = await _pair(database)
    async with database.session() as session:
        row = await session.get(Thread, thread.id)
        row.status = ThreadStatus.PAUSED
        row.pause_causes = [cause]
        await session.commit()

    response = await client.patch(
        f"/v1/threads/{thread.id}",
        json={"status": "active"},
        headers=await auth(dana.id),
    )
    after = await client.get(f"/v1/threads/{thread.id}", headers=await auth(dana.id))

    assert response.status_code == 403
    assert after.json()["thread"]["status"] == "paused"
    assert after.json()["thread"]["pauseCauses"] == [cause]


@pytest.mark.parametrize(
    "state", ["owner_shadow", "blocked", "consent_ended", "closed"]
)
async def test_forbidden_thread_states_refuse_an_owner_pause(
    database, client: httpx.AsyncClient, auth, state: str
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    if state == "owner_shadow":
        thread = await create_thread(
            database,
            kind=ThreadKind.OWNER_SHADOW,
            participant_ids=[dana.id],
            last_message_at=NOW,
        )
    else:
        friendship = await create_friendship(
            database, requester_id=dana.id, addressee_id=jonas.id
        )
        thread = await create_thread(
            database,
            kind=ThreadKind.SHADOW_SHADOW,
            participant_ids=[dana.id, jonas.id],
            status=(
                ThreadStatus.CLOSED if state == "closed" else ThreadStatus.ACTIVE
            ),
            last_message_at=NOW,
        )
        if state == "blocked":
            await create_block(database, user_id=jonas.id, blocked_user_id=dana.id)
        elif state == "consent_ended":
            async with database.session() as session:
                row = await session.get(Friendship, friendship.id)
                row.status = FriendshipStatus.ACCEPTED
                row.shadow_consent = ShadowConsent.NONE
                await session.commit()

    response = await client.patch(
        f"/v1/threads/{thread.id}",
        json={"status": "paused"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 409
    assert response.json()["detail"]


async def test_pause_and_resume_events_fire_with_the_owner_cause(
    database, client: httpx.AsyncClient, auth, caplog
) -> None:
    dana, _jonas, _friendship, thread = await _pair(database)
    headers = await auth(dana.id)
    caplog.set_level(logging.INFO, logger="app.conversations.analytics")

    await client.patch(
        f"/v1/threads/{thread.id}", json={"status": "paused"}, headers=headers
    )
    await client.patch(
        f"/v1/threads/{thread.id}", json={"status": "active"}, headers=headers
    )

    paused = [
        record
        for record in caplog.records
        if getattr(record, "eventId", None) == "EVT-035"
    ]
    resumed = [
        record
        for record in caplog.records
        if getattr(record, "eventId", None) == "EVT-036"
    ]
    assert [record.cause for record in paused] == ["owner"]
    assert [record.cause for record in resumed] == ["owner"]
    assert {record.userId for record in paused + resumed} == {dana.id}
