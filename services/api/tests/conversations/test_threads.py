"""Thread lifecycle and listing rules (FEAT-004; C-001, Screens 6-8)."""

from __future__ import annotations

import logging
from datetime import timedelta

import httpx
from conversation_helpers import (
    NOW,
    add_message,
    create_block,
    create_friendship,
    create_thread,
    create_user,
    get_shadow,
)

from app.persistence.models.enums import (
    DisclosureState,
    FriendshipStatus,
    SenderType,
    ShadowConsent,
    ThreadKind,
    ThreadStatus,
)
from app.persistence.models.social import Friendship


async def _two_friends(database):
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    friendship = await create_friendship(
        database, requester_id=dana.id, addressee_id=jonas.id
    )
    return dana, jonas, friendship


async def test_create_shadow_thread_with_consent(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana, jonas, friendship = await _two_friends(database)
    headers = await auth(dana.id)

    response = await client.post(
        "/v1/threads",
        json={"kind": "shadow_shadow", "friendshipId": friendship.id},
        headers=headers,
    )

    assert response.status_code == 201
    detail = response.json()
    assert detail["thread"]["kind"] == "shadow_shadow"
    assert detail["thread"]["status"] == "active"
    assert detail["thread"]["disclosureState"] == "labeled"
    assert {participant["userId"] for participant in detail["participants"]} == {
        dana.id,
        jonas.id,
    }
    assert {user["displayName"] for user in detail["users"]} == {
        "Dana Whitfield",
        "Jonas Weber",
    }
    # The Shadow Runtime owns the opening message and the API supplied one turn.
    assert len(turn_client.requests) == 1
    assert turn_client.requests[0].capability == "conversation"
    assert turn_client.requests[0].threadId == detail["thread"]["id"]


async def test_first_message_identifies_the_agent(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _jonas, friendship = await _two_friends(database)
    headers = await auth(dana.id)
    created = await client.post(
        "/v1/threads",
        json={"kind": "shadow_shadow", "friendshipId": friendship.id},
        headers=headers,
    )
    thread_id = created.json()["thread"]["id"]

    messages = await client.get(f"/v1/threads/{thread_id}/messages", headers=headers)

    assert messages.status_code == 200
    items = messages.json()["items"]
    assert len(items) == 1
    assert items[0]["message"]["senderType"] == "shadow"
    assert items[0]["message"]["disclosureLabel"]
    assert items[0]["message"]["body"]


async def test_create_without_shadow_consent_is_forbidden(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _jonas, friendship = await _two_friends(database)
    async with database.session() as session:
        row = await session.get(Friendship, friendship.id)
        row.shadow_consent = ShadowConsent.NONE
        await session.commit()
    headers = await auth(dana.id)

    response = await client.post(
        "/v1/threads",
        json={"kind": "shadow_shadow", "friendshipId": friendship.id},
        headers=headers,
    )

    assert response.status_code == 403


async def test_a_block_prevents_contact(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, jonas, friendship = await _two_friends(database)
    await create_block(database, user_id=jonas.id, blocked_user_id=dana.id)
    headers = await auth(dana.id)

    response = await client.post(
        "/v1/threads",
        json={"kind": "shadow_shadow", "friendshipId": friendship.id},
        headers=headers,
    )

    assert response.status_code == 403


async def test_a_blocked_friendship_refuses_a_new_thread(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, jonas, friendship = await _two_friends(database)
    async with database.session() as session:
        row = await session.get(Friendship, friendship.id)
        row.status = FriendshipStatus.BLOCKED
        row.shadow_consent = ShadowConsent.NONE
        await session.commit()
    response = await client.post(
        "/v1/threads",
        json={"kind": "shadow_shadow", "friendshipId": friendship.id},
        headers=await auth(dana.id),
    )
    assert response.status_code == 403

    # The blocker's own shadow is refused too; a block closes contact both ways.
    blocker_response = await client.post(
        "/v1/threads",
        json={"kind": "shadow_shadow", "friendshipId": friendship.id},
        headers=await auth(jonas.id),
    )
    assert blocker_response.status_code == 403


async def test_a_revoked_friendship_refuses_a_thread_until_a_reconnection(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    revoked = await create_friendship(
        database,
        requester_id=dana.id,
        addressee_id=jonas.id,
        status=FriendshipStatus.REVOKED,
        shadow_consent=ShadowConsent.NONE,
    )
    headers = await auth(dana.id)

    refused = await client.post(
        "/v1/threads",
        json={"kind": "shadow_shadow", "friendshipId": revoked.id},
        headers=headers,
    )

    assert refused.status_code == 403

    # A later request or invite reactivates the pair's friendship row with a
    # freshly chosen consent scope; the thread is allowed only from then on.
    async with database.session() as session:
        row = await session.get(Friendship, revoked.id)
        row.status = FriendshipStatus.ACCEPTED
        row.shadow_consent = ShadowConsent.PERSISTENT
        await session.commit()
    allowed = await client.post(
        "/v1/threads",
        json={"kind": "shadow_shadow", "friendshipId": revoked.id},
        headers=headers,
    )

    assert allowed.status_code == 201
    assert allowed.json()["thread"]["status"] == "active"


async def test_a_second_open_thread_conflicts(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, jonas, friendship = await _two_friends(database)
    await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, jonas.id],
        last_message_at=NOW,
    )
    headers = await auth(jonas.id)

    response = await client.post(
        "/v1/threads",
        json={"kind": "shadow_shadow", "friendshipId": friendship.id},
        headers=headers,
    )

    assert response.status_code == 409


async def test_a_declined_friendship_is_forbidden(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    friendship = await create_friendship(
        database,
        requester_id=dana.id,
        addressee_id=jonas.id,
        status=FriendshipStatus.DECLINED,
    )
    headers = await auth(dana.id)

    response = await client.post(
        "/v1/threads",
        json={"kind": "shadow_shadow", "friendshipId": friendship.id},
        headers=headers,
    )

    assert response.status_code == 403


async def test_create_owner_shadow_thread(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    headers = await auth(dana.id)

    response = await client.post(
        "/v1/threads", json={"kind": "owner_shadow"}, headers=headers
    )

    assert response.status_code == 201
    detail = response.json()
    assert detail["thread"]["kind"] == "owner_shadow"
    assert len(detail["participants"]) == 1
    assert detail["participants"][0]["role"] == "owner"
    assert len(detail["shadows"]) == 1
    shadow = detail["shadows"][0]
    assert shadow["formality"] == "neutral"
    assert shadow["replyLength"] == "balanced"
    assert shadow["emojiUse"] == "sparing"


async def test_a_new_session_opens_empty_and_active(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    """A session holds no opening message and asks the runtime for nothing."""
    dana = await create_user(database, display_name="Dana Whitfield")
    headers = await auth(dana.id)

    response = await client.post(
        "/v1/threads", json={"kind": "owner_shadow"}, headers=headers
    )

    assert response.status_code == 201
    thread_id = response.json()["thread"]["id"]
    assert response.json()["thread"]["status"] == "active"
    history = await client.get(f"/v1/threads/{thread_id}/messages", headers=headers)
    assert history.json()["items"] == []
    assert turn_client.requests == []


async def test_owner_may_hold_several_sessions(
    database, client: httpx.AsyncClient, auth
) -> None:
    """A new session never conflicts with an open sibling (C-001 revision 23)."""
    dana = await create_user(database, display_name="Dana Whitfield")
    headers = await auth(dana.id)

    first = await client.post(
        "/v1/threads", json={"kind": "owner_shadow"}, headers=headers
    )
    second = await client.post(
        "/v1/threads", json={"kind": "owner_shadow"}, headers=headers
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["thread"]["id"] != second.json()["thread"]["id"]


async def test_shadow_thread_requires_a_friendship(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database)
    headers = await auth(dana.id)

    response = await client.post(
        "/v1/threads", json={"kind": "shadow_shadow"}, headers=headers
    )

    assert response.status_code == 422


async def test_owner_thread_rejects_a_friendship(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _jonas, friendship = await _two_friends(database)
    headers = await auth(dana.id)

    response = await client.post(
        "/v1/threads",
        json={"kind": "owner_shadow", "friendshipId": friendship.id},
        headers=headers,
    )

    assert response.status_code == 422


async def test_list_is_newest_activity_first(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    older = await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, jonas.id],
        last_message_at=NOW - timedelta(hours=2),
    )
    newer = await create_thread(
        database,
        kind=ThreadKind.OWNER_SHADOW,
        participant_ids=[dana.id],
        last_message_at=NOW - timedelta(minutes=5),
    )
    headers = await auth(dana.id)

    response = await client.get("/v1/threads", headers=headers)

    assert response.status_code == 200
    ids = [item["thread"]["id"] for item in response.json()["items"]]
    assert ids == [newer.id, older.id]
    assert response.json()["items"][0]["waitingForOwner"] is False


async def test_session_title_comes_from_the_first_owner_message(
    database, client: httpx.AsyncClient, auth
) -> None:
    """The session label is the owner's first human message, truncated to 80."""
    dana = await create_user(database, display_name="Dana Whitfield")
    shadow = await get_shadow(database, dana.id)
    thread = await create_thread(
        database,
        kind=ThreadKind.OWNER_SHADOW,
        participant_ids=[dana.id],
        last_message_at=NOW - timedelta(minutes=3),
    )
    await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.SHADOW,
        sender_shadow_id=shadow.id,
        body="What would you like to get done today?",
        disclosure_label="Dana's shadow, an AI agent",
        created_at=NOW - timedelta(minutes=2),
    )
    first_owner_message = (
        "Plan the Lisbon trip with a quiet hotel near the river, two dinners, "
        "and a free afternoon for the museum"
    )
    assert len(first_owner_message) > 80
    await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.HUMAN,
        body=first_owner_message,
        sender_user_id=dana.id,
        created_at=NOW - timedelta(minutes=1),
    )
    await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.HUMAN,
        body="Actually, make it Porto.",
        sender_user_id=dana.id,
        created_at=NOW,
    )
    headers = await auth(dana.id)

    response = await client.get("/v1/threads", headers=headers)

    assert response.status_code == 200
    item = next(
        entry
        for entry in response.json()["items"]
        if entry["thread"]["id"] == thread.id
    )
    assert item["title"] == first_owner_message[:80]


async def test_session_with_no_owner_message_has_a_null_title(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    shadow = await get_shadow(database, dana.id)
    thread = await create_thread(
        database,
        kind=ThreadKind.OWNER_SHADOW,
        participant_ids=[dana.id],
        last_message_at=NOW,
    )
    await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.SHADOW,
        sender_shadow_id=shadow.id,
        body="What would you like to get done today?",
        disclosure_label="Dana's shadow, an AI agent",
        created_at=NOW,
    )
    headers = await auth(dana.id)

    response = await client.get("/v1/threads", headers=headers)

    assert response.status_code == 200
    item = next(
        entry
        for entry in response.json()["items"]
        if entry["thread"]["id"] == thread.id
    )
    assert "title" in item
    assert item["title"] is None


async def test_a_friend_thread_never_exposes_a_session_title(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, jonas, _friendship = await _two_friends(database)
    thread = await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, jonas.id],
        last_message_at=NOW,
    )
    await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.HUMAN,
        body="Dinner on Thursday at seven?",
        sender_user_id=dana.id,
        created_at=NOW,
    )
    headers = await auth(jonas.id)

    response = await client.get("/v1/threads", headers=headers)

    assert response.status_code == 200
    item = next(
        entry
        for entry in response.json()["items"]
        if entry["thread"]["id"] == thread.id
    )
    assert item["title"] is None


async def test_list_filters_by_status_kind_and_text(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    paused = await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, jonas.id],
        status=ThreadStatus.PAUSED,
        last_message_at=NOW,
    )
    await add_message(
        database,
        thread_id=paused.id,
        sender_type=SenderType.HUMAN,
        body="Are we still on for the museum?",
        sender_user_id=jonas.id,
        created_at=NOW,
    )
    owner_thread = await create_thread(
        database,
        kind=ThreadKind.OWNER_SHADOW,
        participant_ids=[dana.id],
        last_message_at=NOW - timedelta(minutes=1),
    )
    headers = await auth(dana.id)

    by_status = await client.get("/v1/threads?status=paused", headers=headers)
    by_kind = await client.get("/v1/threads?kind=owner_shadow", headers=headers)
    by_text = await client.get("/v1/threads?q=museum", headers=headers)

    assert [item["thread"]["id"] for item in by_status.json()["items"]] == [paused.id]
    assert [item["thread"]["id"] for item in by_kind.json()["items"]] == [owner_thread.id]
    assert [item["thread"]["id"] for item in by_text.json()["items"]] == [paused.id]


async def test_list_searches_counterpart_names_through_identity(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    priya = await create_user(database, display_name="Priya Nair")
    with_jonas = await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, jonas.id],
        last_message_at=NOW,
    )
    await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, priya.id],
        last_message_at=NOW - timedelta(minutes=1),
    )
    headers = await auth(dana.id)

    by_name = await client.get("/v1/threads?q=jonas", headers=headers)

    assert by_name.status_code == 200
    assert [item["thread"]["id"] for item in by_name.json()["items"]] == [with_jonas.id]


async def test_list_pages_with_an_opaque_cursor(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    first = await create_thread(
        database,
        kind=ThreadKind.OWNER_SHADOW,
        participant_ids=[dana.id],
        last_message_at=NOW,
    )
    second = await create_thread(
        database,
        kind=ThreadKind.OWNER_SHADOW,
        participant_ids=[dana.id],
        last_message_at=NOW - timedelta(minutes=1),
    )
    headers = await auth(dana.id)

    page = await client.get("/v1/threads?limit=1", headers=headers)
    cursor = page.json()["nextCursor"]
    following = await client.get(f"/v1/threads?limit=1&cursor={cursor}", headers=headers)

    assert [item["thread"]["id"] for item in page.json()["items"]] == [first.id]
    assert [item["thread"]["id"] for item in following.json()["items"]] == [second.id]
    assert following.json()["nextCursor"] is None


async def test_a_non_participant_cannot_read_a_thread(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    outsider = await create_user(database, display_name="Priya Raman")
    thread = await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, jonas.id],
        last_message_at=NOW,
    )
    headers = await auth(outsider.id)

    response = await client.get(f"/v1/threads/{thread.id}", headers=headers)

    assert response.status_code == 404


async def test_pause_resume_and_acknowledge(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, jonas, _friendship = await _two_friends(database)
    thread = await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, jonas.id],
        last_message_at=NOW,
    )
    headers = await auth(dana.id)

    paused = await client.patch(
        f"/v1/threads/{thread.id}", json={"status": "paused"}, headers=headers
    )
    acknowledged = await client.patch(
        f"/v1/threads/{thread.id}",
        json={"disclosureState": "acknowledged"},
        headers=headers,
    )
    resumed = await client.patch(
        f"/v1/threads/{thread.id}", json={"status": "active"}, headers=headers
    )

    assert paused.status_code == 200
    assert paused.json()["status"] == "paused"
    assert acknowledged.json()["disclosureState"] == "acknowledged"
    assert resumed.json()["status"] == "active"
    assert resumed.json()["disclosureState"] == "acknowledged"


async def test_acknowledgement_cannot_be_reversed(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    thread = await create_thread(
        database,
        kind=ThreadKind.OWNER_SHADOW,
        participant_ids=[dana.id],
        disclosure_state=DisclosureState.ACKNOWLEDGED,
        last_message_at=NOW,
    )
    headers = await auth(dana.id)

    response = await client.patch(
        f"/v1/threads/{thread.id}",
        json={"disclosureState": "labeled"},
        headers=headers,
    )

    assert response.status_code == 409


async def test_a_closed_thread_cannot_change(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    thread = await create_thread(
        database,
        kind=ThreadKind.OWNER_SHADOW,
        participant_ids=[dana.id],
        status=ThreadStatus.CLOSED,
        last_message_at=NOW,
    )
    headers = await auth(dana.id)

    response = await client.patch(
        f"/v1/threads/{thread.id}", json={"status": "active"}, headers=headers
    )

    assert response.status_code == 409


async def test_thread_opened_events_fire_for_both_owners(
    database, client: httpx.AsyncClient, auth, caplog
) -> None:
    dana, jonas, friendship = await _two_friends(database)
    headers = await auth(dana.id)
    caplog.set_level(logging.INFO, logger="app.conversations.analytics")

    await client.post(
        "/v1/threads",
        json={"kind": "shadow_shadow", "friendshipId": friendship.id},
        headers=headers,
    )

    opened = [
        record
        for record in caplog.records
        if getattr(record, "eventId", None) == "EVT-009"
    ]
    assert {record.userId for record in opened} == {dana.id, jonas.id}
    assert {record.kind for record in opened} == {"shadow_shadow"}
