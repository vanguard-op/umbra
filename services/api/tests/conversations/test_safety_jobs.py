"""Publishing safety.check from the conversation write path (FEAT-011; C-001).

Every human and shadow message is queued for classification before delivery, an
offline replay does not publish a second check, and a queue outage refuses the
send instead of storing a message that was never checked.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime

import httpx
from conversation_helpers import (
    NOW,
    FakeSafetyJobQueue,
    create_friendship,
    create_thread,
    create_user,
    handoff_result,
)
from sqlalchemy import select

from app.conversations.safety_jobs import (
    RedisSafetyJobQueue,
    SafetyCheckContext,
    SafetyDirection,
)
from app.persistence.models.conversations import Message
from app.persistence.models.enums import SenderType, ThreadKind, ThreadStatus


class RecordingRedis:
    """A Redis double that records the sorted-set members a publisher writes."""

    def __init__(self) -> None:
        self.members: dict[str, dict[str, float]] = {}

    async def zadd(self, key: str, mapping: dict[str, float]) -> None:
        self.members.setdefault(key, {}).update(mapping)


async def test_the_redis_publisher_writes_the_worker_envelope() -> None:
    redis = RecordingRedis()
    queue = RedisSafetyJobQueue(redis)  # type: ignore[arg-type]
    occurred_at = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)

    await queue.enqueue_check(
        SafetyCheckContext(
            message_id="message-1",
            thread_id="thread-1",
            sender_type=SenderType.SHADOW.value,
            direction=SafetyDirection.OUTGOING,
            participant_age_status="adult",
        ),
        occurred_at=occurred_at,
    )

    queued = redis.members["worker:queue:safety.check"]
    assert len(queued) == 1
    member, score = next(iter(queued.items()))
    assert score == occurred_at.timestamp()
    envelope = json.loads(member)
    assert set(envelope) == {
        "job_id",
        "topic",
        "attempt",
        "correlation_id",
        "occurred_at",
        "payload",
    }
    assert envelope["job_id"] == "safety-check:message-1"
    assert envelope["topic"] == "safety.check"
    assert envelope["attempt"] == 1
    assert envelope["payload"] == {
        "messageId": "message-1",
        "direction": "outgoing",
    }


async def test_the_redis_publisher_writes_a_release_envelope() -> None:
    redis = RecordingRedis()
    queue = RedisSafetyJobQueue(redis)  # type: ignore[arg-type]
    occurred_at = datetime(2026, 12, 5, 9, 5, tzinfo=UTC)

    await queue.enqueue_release(hold_id="hold-1", occurred_at=occurred_at)

    queued = redis.members["worker:queue:safety.release"]
    member, _score = next(iter(queued.items()))
    envelope = json.loads(member)
    assert envelope["job_id"] == "safety-release:hold-1"
    assert envelope["topic"] == "safety.release"
    assert envelope["payload"] == {"holdId": "hold-1"}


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


async def test_a_sent_human_message_enqueues_one_incoming_check(
    database, client: httpx.AsyncClient, auth, turn_client, safety_jobs: FakeSafetyJobQueue
) -> None:
    dana, _jonas, thread = await _thread(database)
    turn_client.result = handoff_result()
    headers = await auth(dana.id)

    response = await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Can you find us a table Thursday?"},
        headers={**headers, "Idempotency-Key": "check-1"},
    )

    assert response.status_code == 201, response.text
    message = response.json()
    assert len(safety_jobs.checks) == 1
    check = safety_jobs.checks[0]
    assert check.message_id == message["message"]["id"]
    assert check.thread_id == thread.id
    assert check.sender_type == SenderType.HUMAN.value
    assert check.direction is SafetyDirection.INCOMING
    assert check.participant_age_status == "adult"


async def test_a_shadow_reply_enqueues_one_outgoing_check(
    database, client: httpx.AsyncClient, auth, safety_jobs: FakeSafetyJobQueue
) -> None:
    dana, _jonas, thread = await _thread(database)
    headers = await auth(dana.id)

    response = await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Thursday works?"},
        headers={**headers, "Idempotency-Key": "check-shadow"},
    )
    assert response.status_code == 201, response.text
    human_id = response.json()["message"]["id"]

    listed = await client.get(f"/v1/threads/{thread.id}/messages", headers=headers)
    items = listed.json()["items"]
    shadow = next(
        item["message"]
        for item in items
        if item["message"]["senderType"] == "shadow"
    )
    assert shadow["status"] == "sent"

    incoming = [c for c in safety_jobs.checks if c.message_id == human_id]
    outgoing = [c for c in safety_jobs.checks if c.message_id == shadow["id"]]
    assert len(incoming) == 1
    assert len(outgoing) == 1
    assert outgoing[0].sender_type == SenderType.SHADOW.value
    assert outgoing[0].direction is SafetyDirection.OUTGOING
    assert outgoing[0].thread_id == thread.id


async def test_a_replayed_send_does_not_enqueue_a_second_check(
    database, client: httpx.AsyncClient, auth, turn_client, safety_jobs: FakeSafetyJobQueue
) -> None:
    dana, _jonas, thread = await _thread(database)
    turn_client.result = handoff_result()
    headers = await auth(dana.id)

    first = await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Same payload"},
        headers={**headers, "Idempotency-Key": "check-replay"},
    )
    second = await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Same payload"},
        headers={**headers, "Idempotency-Key": "check-replay"},
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert second.json()["message"]["id"] == first.json()["message"]["id"]
    assert len(safety_jobs.checks) == 1


async def test_a_queue_outage_refuses_the_send_and_stores_nothing(
    database, client: httpx.AsyncClient, auth, turn_client, safety_jobs: FakeSafetyJobQueue
) -> None:
    dana, _jonas, thread = await _thread(database)
    safety_jobs.fail_checks = True
    headers = await auth(dana.id)

    response = await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Send me unchecked?"},
        headers={**headers, "Idempotency-Key": "check-outage"},
    )

    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/problem+json")
    async with database.session() as session:
        assert list(await session.scalars(select(Message))) == []
    assert turn_client.requests == []


async def test_a_failed_shadow_check_discards_the_reply_and_pauses(
    database, client: httpx.AsyncClient, auth, safety_jobs: FakeSafetyJobQueue
) -> None:
    dana, _jonas, thread = await _thread(database)
    # The human check succeeds; the shadow reply's check is the one that fails.
    safety_jobs.fail_check_at = 1
    headers = await auth(dana.id)

    response = await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Thursday?"},
        headers={**headers, "Idempotency-Key": "check-shadow-outage"},
    )

    assert response.status_code == 201, response.text
    async with database.session() as session:
        stored = list(await session.scalars(select(Message)))
    assert all(message.sender_type is not SenderType.SHADOW for message in stored)

    detail = await client.get(f"/v1/threads/{thread.id}", headers=headers)
    assert detail.json()["thread"]["status"] == ThreadStatus.PAUSED.value
