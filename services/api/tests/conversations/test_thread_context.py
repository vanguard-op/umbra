"""C-005 thread-context conformance (FEAT-004, FEAT-009; C-005 revision 7)."""

from __future__ import annotations

from datetime import timedelta

import httpx
from conversation_helpers import (
    NOW,
    add_message,
    create_friendship,
    create_group,
    create_thread,
    create_user,
    get_shadow,
)

from app.persistence.models.enums import FriendshipStatus, SenderType, ThreadKind
from app.persistence.models.social import Friendship


async def _pair_thread(database):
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


async def test_shadow_thread_context_carries_disclosure_and_policy_scope(
    database, client: httpx.AsyncClient
) -> None:
    dana, _jonas, friendship, thread = await _pair_thread(database)
    shadow = await get_shadow(database, dana.id)
    await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.HUMAN,
        body="Thursday at seven?",
        sender_user_id=dana.id,
        created_at=NOW,
    )

    response = await client.post(
        "/internal/v1/thread-context",
        json={"threadId": thread.id, "messageLimit": 50},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["thread"]["id"] == thread.id
    assert payload["thread"]["disclosureState"] == "labeled"
    assert payload["ownerDisplayName"] == "Dana Whitfield"
    assert payload["recipientDisplayName"] == "Jonas Weber"
    assert payload["shadowConsent"] == "persistent"
    assert payload["friendshipId"] == friendship.id
    assert payload["groupIds"] == []
    assert payload["shadowId"] == shadow.id
    assert payload["shadowName"] == shadow.name
    assert payload["shadowTone"] == shadow.tone.value
    assert "firstShadowMessage" not in payload
    assert len(payload["participants"]) == 2
    assert [message["body"] for message in payload["messages"]] == [
        "Thursday at seven?"
    ]


async def test_group_ids_are_the_owners_groups_that_contain_the_other_participant(
    database, client: httpx.AsyncClient
) -> None:
    dana, jonas, _friendship, thread = await _pair_thread(database)
    shared = await create_group(
        database, owner_id=dana.id, name="Close friends", member_ids=[jonas.id]
    )
    unrelated = await create_group(
        database, owner_id=dana.id, name="Work", member_ids=[]
    )
    # The recipient's own group is not the owner's scope.
    await create_group(
        database, owner_id=jonas.id, name="Jonas friends", member_ids=[dana.id]
    )

    response = await client.post(
        "/internal/v1/thread-context",
        json={"threadId": thread.id, "messageLimit": 50},
    )

    assert response.status_code == 200
    assert response.json()["groupIds"] == [shared.id]
    assert unrelated.id not in response.json()["groupIds"]


async def test_revoked_friendship_reports_no_shadow_consent(
    database, client: httpx.AsyncClient
) -> None:
    _dana, _jonas, friendship, thread = await _pair_thread(database)
    async with database.session() as session:
        row = await session.get(Friendship, friendship.id)
        assert row is not None
        row.status = FriendshipStatus.REVOKED
        await session.commit()

    response = await client.post(
        "/internal/v1/thread-context",
        json={"threadId": thread.id, "messageLimit": 50},
    )

    assert response.status_code == 200
    assert response.json()["shadowConsent"] == "none"


async def test_owner_shadow_thread_context_has_no_friendship_scope(
    database, client: httpx.AsyncClient
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    thread = await create_thread(
        database,
        kind=ThreadKind.OWNER_SHADOW,
        participant_ids=[dana.id],
        last_message_at=NOW,
    )

    response = await client.post(
        "/internal/v1/thread-context",
        json={"threadId": thread.id, "messageLimit": 50},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["recipientDisplayName"] is None
    assert payload["shadowConsent"] is None
    assert payload["friendshipId"] is None
    assert payload["groupIds"] == []
    assert len(payload["participants"]) == 1


async def test_messages_are_oldest_first_and_limited(
    database, client: httpx.AsyncClient
) -> None:
    dana, _jonas, _friendship, thread = await _pair_thread(database)
    for index in range(4):
        await add_message(
            database,
            thread_id=thread.id,
            sender_type=SenderType.HUMAN,
            body=f"message {index}",
            sender_user_id=dana.id,
            created_at=NOW + timedelta(minutes=index),
        )

    response = await client.post(
        "/internal/v1/thread-context",
        json={"threadId": thread.id, "messageLimit": 2},
    )

    bodies = [message["body"] for message in response.json()["messages"]]
    assert bodies == ["message 2", "message 3"]


async def test_before_message_id_walks_backwards(
    database, client: httpx.AsyncClient
) -> None:
    dana, _jonas, _friendship, thread = await _pair_thread(database)
    first = await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.HUMAN,
        body="first",
        sender_user_id=dana.id,
        created_at=NOW,
    )
    for index in range(1, 3):
        await add_message(
            database,
            thread_id=thread.id,
            sender_type=SenderType.HUMAN,
            body=f"message {index}",
            sender_user_id=dana.id,
            created_at=NOW + timedelta(minutes=index),
        )

    response = await client.post(
        "/internal/v1/thread-context",
        json={
            "threadId": thread.id,
            "messageLimit": 10,
            "beforeMessageId": first.id,
        },
    )

    assert response.status_code == 200
    assert response.json()["messages"] == []


async def test_thread_context_never_projects_a_first_shadow_message(
    database, client: httpx.AsyncClient
) -> None:
    """C-005 revision 7: the runtime needs no first-message flag to label a reply."""
    dana, _jonas, _friendship, thread = await _pair_thread(database)
    shadow = await get_shadow(database, dana.id)
    await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.SHADOW,
        body="Shall we say Thursday?",
        disclosure_label="Dana's shadow, an AI agent",
        sender_shadow_id=shadow.id,
        created_at=NOW,
    )

    response = await client.post(
        "/internal/v1/thread-context",
        json={"threadId": thread.id, "messageLimit": 50},
    )

    payload = response.json()
    assert "firstShadowMessage" not in payload
    assert payload["messages"][0]["senderShadowId"] == shadow.id


async def test_an_unknown_thread_is_a_c005_not_found(
    client: httpx.AsyncClient,
) -> None:
    response = await client.post(
        "/internal/v1/thread-context",
        json={"threadId": "missing", "messageLimit": 50},
    )

    assert response.status_code == 404
    problem = response.json()
    assert problem["code"] == "not_found"
    assert problem["correlationId"]


async def test_a_malformed_context_request_is_a_c005_400(
    client: httpx.AsyncClient,
) -> None:
    response = await client.post(
        "/internal/v1/thread-context",
        json={"threadId": "missing", "messageLimit": 0},
    )

    assert response.status_code == 400
    assert response.json()["code"] == "malformed_request"
