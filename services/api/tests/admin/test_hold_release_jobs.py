"""Publishing safety.release after a reviewer decides a hold (FEAT-011, FEAT-014; C-002).

Clearing or blocking a hold queues exactly one release for the worker, and a
queue outage rolls the decision back so the worker never sees a decided hold that
was never released.
"""

from __future__ import annotations

import httpx
from sqlalchemy import select

from app.audit.models import AuditEvent
from app.persistence.database import Database
from app.persistence.models.conversations import MessageHold
from app.persistence.models.enums import (
    MessageHoldStatus,
    MessageStatus,
    SenderType,
    UserRole,
)
from tests.admin.helpers import (
    add_message,
    create_hold,
    create_report,
    create_thread,
    create_user,
    get_shadow,
)


async def _held_case(database: Database):
    reporter = await create_user(database, display_name="Jonas Weber")
    owner = await create_user(database, display_name="Dana Whitfield")
    thread = await create_thread(database, participant_ids=[owner.id, reporter.id])
    shadow = await get_shadow(database, owner.id)
    message = await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.SHADOW,
        sender_shadow_id=shadow.id,
        body="A reply the safety gate held.",
        status=MessageStatus.HELD,
    )
    hold = await create_hold(database, message_id=message.id)
    await create_report(
        database,
        reporter_user_id=reporter.id,
        thread_id=thread.id,
        message_id=message.id,
        hold_id=hold.id,
    )
    staff = await create_user(
        database, display_name="Sam Okafor", role=UserRole.TRUST_SAFETY
    )
    return message, hold, staff


async def _stored_hold(database: Database, hold_id: str) -> MessageHold:
    async with database.session() as session:
        row = await session.get(MessageHold, hold_id)
        assert row is not None
        return row


async def _events(database: Database) -> list[AuditEvent]:
    async with database.session() as session:
        return list((await session.scalars(select(AuditEvent))).all())


async def test_clearing_a_hold_enqueues_one_release(
    database: Database, client: httpx.AsyncClient, auth, safety_jobs
) -> None:
    _message, hold, staff = await _held_case(database)
    headers = await auth(staff)

    response = await client.post(
        f"/v1/admin/holds/{hold.id}/decision",
        json={"status": "cleared", "reason": "The message is a false positive."},
        headers=headers,
    )

    assert response.status_code == 200, response.text
    assert safety_jobs.releases == [hold.id]


async def test_blocking_a_hold_enqueues_one_release(
    database: Database, client: httpx.AsyncClient, auth, safety_jobs
) -> None:
    _message, hold, staff = await _held_case(database)
    headers = await auth(staff)

    response = await client.post(
        f"/v1/admin/holds/{hold.id}/decision",
        json={"status": "blocked", "reason": "The message targets another person."},
        headers=headers,
    )

    assert response.status_code == 200, response.text
    assert safety_jobs.releases == [hold.id]


async def test_a_queue_outage_rolls_the_decision_back(
    database: Database, client: httpx.AsyncClient, auth, safety_jobs
) -> None:
    _message, hold, staff = await _held_case(database)
    safety_jobs.fail = True
    headers = await auth(staff)

    response = await client.post(
        f"/v1/admin/holds/{hold.id}/decision",
        json={"status": "cleared", "reason": "The message is a false positive."},
        headers=headers,
    )

    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/problem+json")
    stored = await _stored_hold(database, hold.id)
    assert stored.status is MessageHoldStatus.HELD
    assert stored.reviewed_by_user_id is None
    assert stored.reviewed_at is None
    assert await _events(database) == []
