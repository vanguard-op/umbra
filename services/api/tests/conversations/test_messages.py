"""Message send, ordered history, turn dispatch, and fallbacks (FEAT-004; C-001, C-003)."""

from __future__ import annotations

import logging
from datetime import timedelta

import httpx
import pytest
from conversation_helpers import (
    NOW,
    action_result,
    add_message,
    build_service,
    create_friendship,
    create_thread,
    create_user,
    get_shadow,
    handoff_result,
    reply_result,
)
from sqlalchemy import select

from app.conversations.runtime_client import TurnUnavailable
from app.friends.schemas import FriendshipModel
from app.persistence.models.conversations import Message, Thread
from app.persistence.models.enums import (
    SenderType,
    ShadowConsent,
    ThreadKind,
    ThreadStatus,
)
from app.persistence.models.social import Friendship


async def _thread(database):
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


async def test_send_stores_a_human_message_and_dispatches_one_turn(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana, _jonas, thread = await _thread(database)
    headers = await auth(dana.id)

    response = await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Can you find us a table Thursday?"},
        headers={**headers, "Idempotency-Key": "send-1"},
    )

    assert response.status_code == 201
    envelope = response.json()
    message = envelope["message"]
    assert message["senderType"] == "human"
    assert message["senderUserId"] == dana.id
    assert message["body"] == "Can you find us a table Thursday?"
    assert "hold" not in envelope
    assert len(turn_client.requests) == 1
    request = turn_client.requests[0]
    assert request.capability == "conversation"
    assert request.threadId == thread.id
    assert request.triggeringMessageId == message["id"]
    assert request.senderType == "human"
    assert request.idempotencyKey == f"{thread.id}:{message['id']}"


async def test_the_shadow_reply_is_delivered_to_both_owners(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, jonas, thread = await _thread(database)
    shadow = await get_shadow(database, dana.id)
    dana_headers = await auth(dana.id)
    jonas_headers = await auth(jonas.id)

    await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Thursday works?"},
        headers={**dana_headers, "Idempotency-Key": "send-2"},
    )
    for_owner = await client.get(
        f"/v1/threads/{thread.id}/messages", headers=dana_headers
    )
    for_recipient = await client.get(
        f"/v1/threads/{thread.id}/messages", headers=jonas_headers
    )

    assert for_owner.status_code == 200
    items = for_owner.json()["items"]
    assert [item["message"]["senderType"] for item in items] == ["shadow", "human"]
    assert items[0]["message"]["disclosureLabel"]
    assert items[0]["message"]["senderShadowId"] == shadow.id
    assert for_recipient.json()["items"] == items


async def test_a_shadow_reply_body_is_stored_exactly_as_the_runtime_returned_it(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    """FEAT-009: the Conversation Service never prepends a disclosure to a reply."""
    dana, _jonas, thread = await _thread(database)
    shadow = await get_shadow(database, dana.id)
    body = "Hi Dana, I'm your shadow. Tuesday at 10 works."
    turn_client.result = reply_result(body=body, intent="confirmation")
    headers = await auth(dana.id)

    await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Tuesday?"},
        headers={**headers, "Idempotency-Key": "verbatim"},
    )
    messages = await client.get(
        f"/v1/threads/{thread.id}/messages", headers=headers
    )

    reply = messages.json()["items"][0]["message"]
    assert reply["body"] == body
    assert "AI agent" not in reply["body"]
    assert reply["senderShadowId"] == shadow.id
    assert "AI agent" in reply["disclosureLabel"]


async def test_a_replayed_send_returns_the_first_message(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana, _jonas, thread = await _thread(database)
    headers = await auth(dana.id)

    first = await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Same payload"},
        headers={**headers, "Idempotency-Key": "replay"},
    )
    second = await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Same payload"},
        headers={**headers, "Idempotency-Key": "replay"},
    )

    assert second.status_code == 201
    assert second.json()["message"]["id"] == first.json()["message"]["id"]
    assert len(turn_client.requests) == 1
    listed = await client.get(f"/v1/threads/{thread.id}/messages", headers=headers)
    human = [
        item
        for item in listed.json()["items"]
        if item["message"]["senderType"] == "human"
    ]
    assert len(human) == 1


async def test_reusing_a_key_with_a_new_payload_conflicts(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _jonas, thread = await _thread(database)
    headers = await auth(dana.id)
    await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "First"},
        headers={**headers, "Idempotency-Key": "conflict"},
    )

    second = await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Second"},
        headers={**headers, "Idempotency-Key": "conflict"},
    )

    assert second.status_code == 409


@pytest.mark.parametrize("cause", ["owner", "safety", "provider"])
async def test_a_paused_thread_still_accepts_an_owner_message(
    database, client: httpx.AsyncClient, auth, turn_client, cause: str
) -> None:
    """FEAT-004: a pause holds shadow replies, not the owners' composer."""
    dana, _jonas, thread = await _thread(database)
    async with database.session() as session:
        row = await session.get(Thread, thread.id)
        row.status = ThreadStatus.PAUSED
        row.pause_causes = [cause]
        if cause == "owner":
            row.paused_by_user_id = dana.id
            row.paused_at = NOW
        await session.commit()
    headers = await auth(dana.id)

    response = await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Hello?"},
        headers={**headers, "Idempotency-Key": "paused"},
    )

    assert response.status_code == 201
    assert response.json()["message"]["senderType"] == "human"
    assert turn_client.requests == []


async def test_a_closed_thread_refuses_a_send(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _jonas, thread = await _thread(database)
    async with database.session() as session:
        row = await session.get(Thread, thread.id)
        row.status = ThreadStatus.CLOSED
        await session.commit()
    headers = await auth(dana.id)

    response = await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Hello?"},
        headers={**headers, "Idempotency-Key": "closed"},
    )

    assert response.status_code == 403


async def test_withdrawn_consent_makes_the_thread_read_only(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    await create_friendship(
        database,
        requester_id=dana.id,
        addressee_id=jonas.id,
        shadow_consent=ShadowConsent.NONE,
    )
    thread = await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, jonas.id],
        last_message_at=NOW,
    )
    headers = await auth(dana.id)

    response = await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Still there?"},
        headers={**headers, "Idempotency-Key": "no-consent"},
    )

    assert response.status_code == 403


async def test_takeover_stops_the_shadow_from_replying(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana, _jonas, thread = await _thread(database)
    headers = await auth(dana.id)
    taken = await client.post(f"/v1/threads/{thread.id}/takeover", headers=headers)
    assert taken.status_code == 200
    turn_client.requests.clear()

    sent = await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "I'll take it from here."},
        headers={**headers, "Idempotency-Key": "after-takeover"},
    )

    assert sent.status_code == 201
    assert turn_client.requests == []


async def test_a_paused_thread_holds_shadow_delivery(
    database, turn_client
) -> None:
    dana, _jonas, thread = await _thread(database)
    async with database.session() as session:
        row = await session.get(Thread, thread.id)
        row.status = ThreadStatus.PAUSED
        await session.commit()
    shadow = await get_shadow(database, dana.id)
    service = build_service(database, turn_client)

    await service._apply_result(
        thread.id,
        reply_result(),
        owner_shadow_id=shadow.id,
        owner_user_id=dana.id,
        turn_key=f"{thread.id}:message-1",
        sender_type=SenderType.HUMAN,
    )

    async with database.session() as session:
        messages = await session.scalars(select(Message))
        assert list(messages) == []


async def test_consent_withdrawal_stops_an_in_flight_shadow_message(
    database, turn_client
) -> None:
    dana, _jonas, thread = await _thread(database)
    shadow = await get_shadow(database, dana.id)
    async with database.session() as session:
        friendship = await session.scalar(select(Friendship))
        assert friendship is not None
        friendship.shadow_consent = ShadowConsent.NONE
        await session.commit()
        withdrawn = FriendshipModel(
            id=friendship.id,
            requesterId=friendship.requester_id,
            addresseeId=friendship.addressee_id,
            status=friendship.status,
            shadowConsent=friendship.shadow_consent,
            createdAt=friendship.created_at,
        )
    service = build_service(database, turn_client, friendship=withdrawn)

    await service._apply_result(
        thread.id,
        reply_result(),
        owner_shadow_id=shadow.id,
        owner_user_id=dana.id,
        turn_key=f"{thread.id}:message-1",
        sender_type=SenderType.HUMAN,
    )

    async with database.session() as session:
        detail = await session.get(Thread, thread.id)
        messages = list(await session.scalars(select(Message)))
    assert detail.status is ThreadStatus.PAUSED
    assert messages == []


async def test_model_unavailable_posts_a_notice_and_pauses(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana, _jonas, thread = await _thread(database)
    turn_client.error = TurnUnavailable("down")
    headers = await auth(dana.id)

    sent = await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Thursday?"},
        headers={**headers, "Idempotency-Key": "unavailable"},
    )
    detail = await client.get(f"/v1/threads/{thread.id}", headers=headers)
    messages = await client.get(
        f"/v1/threads/{thread.id}/messages", headers=headers
    )

    assert sent.status_code == 201
    assert detail.json()["thread"]["status"] == "paused"
    items = messages.json()["items"]
    assert [item["message"]["senderType"] for item in items] == ["system", "human"]
    assert all(item["message"]["senderType"] != "shadow" for item in items)


async def test_a_failed_turn_keeps_a_session_active_and_retries(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    """A session has no resume control, so a failed turn must not pause it."""
    dana = await create_user(database, display_name="Dana Whitfield")
    session = await create_thread(
        database,
        kind=ThreadKind.OWNER_SHADOW,
        participant_ids=[dana.id],
        last_message_at=NOW,
    )
    turn_client.error = TurnUnavailable("down")
    headers = await auth(dana.id)

    sent = await client.post(
        f"/v1/threads/{session.id}/messages",
        json={"body": "Hello"},
        headers={**headers, "Idempotency-Key": "session-down"},
    )
    detail = await client.get(f"/v1/threads/{session.id}", headers=headers)
    messages = await client.get(f"/v1/threads/{session.id}/messages", headers=headers)

    assert sent.status_code == 201
    assert detail.json()["thread"]["status"] == "active"
    items = messages.json()["items"]
    assert [item["message"]["senderType"] for item in items] == ["system", "human"]
    assert items[0]["message"]["body"] == (
        "Your shadow couldn't reply just now. Your message is saved — try again "
        "in a moment."
    )

    turn_client.error = None
    await client.post(
        f"/v1/threads/{session.id}/messages",
        json={"body": "Hello again"},
        headers={**headers, "Idempotency-Key": "session-retry"},
    )

    assert len(turn_client.requests) == 2
    messages = await client.get(f"/v1/threads/{session.id}/messages", headers=headers)
    assert any(
        item["message"]["senderType"] == "shadow" for item in messages.json()["items"]
    )


async def test_a_legacy_paused_session_resumes_on_send(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    session = await create_thread(
        database,
        kind=ThreadKind.OWNER_SHADOW,
        participant_ids=[dana.id],
        last_message_at=NOW,
    )
    async with database.session() as db:
        row = await db.get(Thread, session.id)
        row.status = ThreadStatus.PAUSED
        row.pause_causes = []
        await db.commit()
    headers = await auth(dana.id)

    sent = await client.post(
        f"/v1/threads/{session.id}/messages",
        json={"body": "Hello"},
        headers={**headers, "Idempotency-Key": "legacy-pause"},
    )
    detail = await client.get(f"/v1/threads/{session.id}", headers=headers)

    assert sent.status_code == 201
    assert detail.json()["thread"]["status"] == "active"
    assert len(turn_client.requests) == 1


async def test_a_safety_paused_session_waits_for_the_reviewer(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    session = await create_thread(
        database,
        kind=ThreadKind.OWNER_SHADOW,
        participant_ids=[dana.id],
        last_message_at=NOW,
    )
    async with database.session() as db:
        row = await db.get(Thread, session.id)
        row.status = ThreadStatus.PAUSED
        row.pause_causes = ["safety"]
        await db.commit()
    headers = await auth(dana.id)

    sent = await client.post(
        f"/v1/threads/{session.id}/messages",
        json={"body": "Hello"},
        headers={**headers, "Idempotency-Key": "safety-pause"},
    )
    detail = await client.get(f"/v1/threads/{session.id}", headers=headers)

    assert sent.status_code == 201
    assert detail.json()["thread"]["status"] == "paused"
    assert turn_client.requests == []


async def test_a_handoff_pauses_without_a_fabricated_reply(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana, _jonas, thread = await _thread(database)
    turn_client.result = handoff_result()
    headers = await auth(dana.id)

    await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Can you decide for me?"},
        headers={**headers, "Idempotency-Key": "handoff"},
    )
    detail = await client.get(f"/v1/threads/{thread.id}", headers=headers)
    messages = await client.get(
        f"/v1/threads/{thread.id}/messages", headers=headers
    )

    assert detail.json()["thread"]["status"] == "paused"
    assert all(
        item["message"]["senderType"] != "shadow"
        for item in messages.json()["items"]
    )


async def test_low_confidence_pauses_without_a_reply(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana, _jonas, thread = await _thread(database)
    turn_client.result = reply_result(confidence=0.2)
    headers = await auth(dana.id)

    await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Thursday?"},
        headers={**headers, "Idempotency-Key": "low-confidence"},
    )
    messages = await client.get(
        f"/v1/threads/{thread.id}/messages", headers=headers
    )

    assert all(
        item["message"]["senderType"] != "shadow"
        for item in messages.json()["items"]
    )


async def test_a_shadow_message_without_a_label_is_never_delivered(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana, _jonas, thread = await _thread(database)
    turn_client.result = reply_result(label="   ")
    headers = await auth(dana.id)

    await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Thursday?"},
        headers={**headers, "Idempotency-Key": "no-label"},
    )
    messages = await client.get(
        f"/v1/threads/{thread.id}/messages", headers=headers
    )

    assert all(
        item["message"]["senderType"] != "shadow"
        for item in messages.json()["items"]
    )


async def test_a_confirmation_closes_the_thread_and_emits_the_resolved_event(
    database, client: httpx.AsyncClient, auth, turn_client, caplog
) -> None:
    dana, jonas, thread = await _thread(database)
    turn_client.result = reply_result(
        body="Confirmed: Thursday at 7:00 at the Blue Door, no cost.",
        intent="confirmation",
    )
    headers = await auth(dana.id)
    caplog.set_level(logging.INFO, logger="app.conversations.analytics")

    await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Book it."},
        headers={**headers, "Idempotency-Key": "confirm"},
    )
    detail = await client.get(f"/v1/threads/{thread.id}", headers=headers)

    assert detail.json()["thread"]["status"] == "closed"
    resolved = [
        record
        for record in caplog.records
        if getattr(record, "eventId", None) == "EVT-011"
    ]
    assert {record.userId for record in resolved} == {dana.id, jonas.id}


async def test_a_confirmation_keeps_the_owner_shadow_session_open(
    database, turn_client
) -> None:
    dana = await create_user(database, display_name="Dana Whitfield")
    session = await create_thread(
        database,
        kind=ThreadKind.OWNER_SHADOW,
        participant_ids=[dana.id],
        last_message_at=NOW,
    )
    shadow = await get_shadow(database, dana.id)
    service = build_service(database, turn_client)

    await service._apply_result(
        session.id,
        reply_result(body="Noted.", intent="confirmation"),
        owner_shadow_id=shadow.id,
        owner_user_id=dana.id,
        turn_key=f"{session.id}:message-1",
        sender_type=SenderType.HUMAN,
    )

    async with database.session() as db:
        row = await db.get(Thread, session.id)
        messages = list(await db.scalars(select(Message)))
    assert row is not None
    # The owner-shadow conversation is the owner's session, not a settled
    # friend outcome; a confirmation reply leaves it active (FEAT-004).
    assert row.status is ThreadStatus.ACTIVE
    assert row.closed_at is None
    assert [message.body for message in messages] == ["Noted."]
    assert messages[0].sender_type is SenderType.SHADOW


async def test_an_action_proposal_pauses_for_the_approval(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana, _jonas, thread = await _thread(database)
    turn_client.result = action_result()
    headers = await auth(dana.id)

    await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Book the table."},
        headers={**headers, "Idempotency-Key": "proposal"},
    )
    detail = await client.get(f"/v1/threads/{thread.id}", headers=headers)

    assert detail.json()["thread"]["status"] == "paused"


async def test_a_repeated_question_is_flagged_for_the_owner(
    database, client: httpx.AsyncClient, auth, turn_client
) -> None:
    dana, _jonas, thread = await _thread(database)
    shadow = await get_shadow(database, dana.id)
    await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.SHADOW,
        body="What time works for Thursday?",
        disclosure_label="Dana's shadow, an AI agent",
        sender_shadow_id=shadow.id,
        created_at=NOW - timedelta(minutes=5),
    )
    turn_client.result = reply_result(body="What time works for Thursday?")
    headers = await auth(dana.id)

    await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Not sure yet."},
        headers={**headers, "Idempotency-Key": "repeat"},
    )
    messages = await client.get(
        f"/v1/threads/{thread.id}/messages", headers=headers
    )

    labels = [
        item["message"]["disclosureLabel"] for item in messages.json()["items"]
    ]
    assert "Repeat question" in labels


async def test_the_shadow_message_event_carries_the_kind(
    database, client: httpx.AsyncClient, auth, caplog
) -> None:
    dana, _jonas, thread = await _thread(database)
    headers = await auth(dana.id)
    caplog.set_level(logging.INFO, logger="app.conversations.analytics")

    await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Thursday?"},
        headers={**headers, "Idempotency-Key": "event"},
    )

    sent = [
        record
        for record in caplog.records
        if getattr(record, "eventId", None) == "EVT-010"
    ]
    assert len(sent) == 1
    assert sent[0].kind == "shadow_shadow"
    assert sent[0].userId == dana.id


async def test_message_list_search_matches_one_thread_case_insensitively(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _jonas, thread = await _thread(database)
    priya = await create_user(database, display_name="Priya Nair")
    other_thread = await create_thread(
        database,
        kind=ThreadKind.SHADOW_SHADOW,
        participant_ids=[dana.id, priya.id],
        last_message_at=NOW - timedelta(minutes=5),
    )
    await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.HUMAN,
        body="The museum opens at ten.",
        sender_user_id=dana.id,
        created_at=NOW - timedelta(minutes=2),
    )
    await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.HUMAN,
        body="Dinner on Friday?",
        sender_user_id=dana.id,
        created_at=NOW - timedelta(minutes=1),
    )
    await add_message(
        database,
        thread_id=other_thread.id,
        sender_type=SenderType.HUMAN,
        body="The museum closes at six.",
        sender_user_id=priya.id,
        created_at=NOW,
    )
    headers = await auth(dana.id)

    response = await client.get(
        f"/v1/threads/{thread.id}/messages?q=MUSEUM", headers=headers
    )

    assert response.status_code == 200
    assert [
        item["message"]["body"] for item in response.json()["items"]
    ] == ["The museum opens at ten."]


async def test_message_list_search_with_no_match_returns_an_empty_page(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _jonas, thread = await _thread(database)
    await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.HUMAN,
        body="The museum opens at ten.",
        sender_user_id=dana.id,
    )
    headers = await auth(dana.id)

    response = await client.get(
        f"/v1/threads/{thread.id}/messages?q=gallery", headers=headers
    )

    assert response.status_code == 200
    assert response.json() == {"items": [], "nextCursor": None}


async def test_message_list_search_keeps_the_cursor_page(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _jonas, thread = await _thread(database)
    for index in range(3):
        await add_message(
            database,
            thread_id=thread.id,
            sender_type=SenderType.HUMAN,
            body=f"Museum note {index}",
            sender_user_id=dana.id,
            created_at=NOW - timedelta(minutes=10 - index),
        )
    headers = await auth(dana.id)

    first = await client.get(
        f"/v1/threads/{thread.id}/messages?q=museum&limit=2", headers=headers
    )
    first_page = first.json()
    second = await client.get(
        f"/v1/threads/{thread.id}/messages?q=museum&limit=2",
        params={"cursor": first_page["nextCursor"]},
        headers=headers,
    )
    second_page = second.json()

    assert [
        item["message"]["body"] for item in first_page["items"]
    ] == ["Museum note 2", "Museum note 1"]
    assert first_page["nextCursor"] is not None
    assert [
        item["message"]["body"] for item in second_page["items"]
    ] == ["Museum note 0"]
    assert second_page["nextCursor"] is None
