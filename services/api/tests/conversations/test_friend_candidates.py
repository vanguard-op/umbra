"""C-005 revision 5 friend candidates (FEAT-004, Flow 12).

The owner-shadow thread context is the only place the runtime learns which
friends it may name in a thread proposal. These tests cover the empty case, an
accepted friendship, consent none, a blocked friendship, and more than one
friend, plus the empty list a shadow_shadow thread always carries.
"""

from __future__ import annotations

import httpx
from conversation_helpers import (
    NOW,
    create_block,
    create_friendship,
    create_group,
    create_thread,
    create_user,
)

from app.persistence.models.enums import FriendshipStatus, ShadowConsent, ThreadKind
from app.persistence.models.social import Friendship


async def _owner_shadow_thread(database, owner_id: str):
    return await create_thread(
        database,
        kind=ThreadKind.OWNER_SHADOW,
        participant_ids=[owner_id],
        last_message_at=NOW,
    )


async def _context(client: httpx.AsyncClient, thread_id: str) -> dict:
    response = await client.post(
        "/internal/v1/thread-context",
        json={"threadId": thread_id, "messageLimit": 50},
    )
    assert response.status_code == 200
    return response.json()


async def test_owner_shadow_thread_with_no_friends_carries_no_candidates(
    database, client: httpx.AsyncClient
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    thread = await _owner_shadow_thread(database, dana.id)

    payload = await _context(client, thread.id)

    assert payload["friendCandidates"] == []


async def test_accepted_friend_is_a_candidate_with_consent_name_and_groups(
    database, client: httpx.AsyncClient
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    friendship = await create_friendship(
        database, requester_id=dana.id, addressee_id=jonas.id
    )
    shared = await create_group(
        database, owner_id=dana.id, name="Close friends", member_ids=[jonas.id]
    )
    await create_group(database, owner_id=dana.id, name="Work", member_ids=[])
    thread = await _owner_shadow_thread(database, dana.id)

    payload = await _context(client, thread.id)

    assert payload["friendCandidates"] == [
        {
            "friendshipId": friendship.id,
            "recipientUserId": jonas.id,
            "recipientDisplayName": "Jonas Weber",
            "shadowConsent": "persistent",
            "blocked": False,
            "groupIds": [shared.id],
        }
    ]


async def test_a_friend_with_no_shadow_consent_is_still_a_candidate(
    database, client: httpx.AsyncClient
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    friendship = await create_friendship(
        database,
        requester_id=dana.id,
        addressee_id=jonas.id,
        shadow_consent=ShadowConsent.NONE,
    )
    thread = await _owner_shadow_thread(database, dana.id)

    candidates = (await _context(client, thread.id))["friendCandidates"]

    assert len(candidates) == 1
    assert candidates[0]["friendshipId"] == friendship.id
    assert candidates[0]["shadowConsent"] == "none"
    assert candidates[0]["blocked"] is False


async def test_a_blocked_friend_is_included_with_blocked_true(
    database, client: httpx.AsyncClient
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    friendship = await create_friendship(
        database, requester_id=dana.id, addressee_id=jonas.id
    )
    # A block supersedes consent and moves the pair's friendship to blocked; the
    # candidate stays on the list so the runtime can render that state.
    await create_block(database, user_id=jonas.id, blocked_user_id=dana.id)
    async with database.session() as session:
        row = await session.get(Friendship, friendship.id)
        assert row is not None
        row.status = FriendshipStatus.BLOCKED
        await session.commit()
    thread = await _owner_shadow_thread(database, dana.id)

    candidates = (await _context(client, thread.id))["friendCandidates"]

    assert len(candidates) == 1
    assert candidates[0]["friendshipId"] == friendship.id
    assert candidates[0]["recipientUserId"] == jonas.id
    assert candidates[0]["blocked"] is True


async def test_every_accepted_friend_is_a_candidate_and_pending_ones_are_not(
    database, client: httpx.AsyncClient
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    priya = await create_user(database, display_name="Priya Nair")
    mateo = await create_user(database, display_name="Mateo Ruiz")
    await create_friendship(database, requester_id=dana.id, addressee_id=jonas.id)
    await create_friendship(database, requester_id=priya.id, addressee_id=dana.id)
    await create_friendship(
        database,
        requester_id=dana.id,
        addressee_id=mateo.id,
        status=FriendshipStatus.PENDING,
    )
    thread = await _owner_shadow_thread(database, dana.id)

    candidates = (await _context(client, thread.id))["friendCandidates"]

    assert {candidate["recipientUserId"] for candidate in candidates} == {
        jonas.id,
        priya.id,
    }
    assert {
        candidate["recipientDisplayName"] for candidate in candidates
    } == {"Jonas Weber", "Priya Nair"}


async def test_shadow_thread_carries_no_candidates_even_when_the_owner_has_friends(
    database, client: httpx.AsyncClient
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

    payload = await _context(client, thread.id)

    assert payload["friendCandidates"] == []
