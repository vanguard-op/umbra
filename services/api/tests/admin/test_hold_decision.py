"""Safety hold decisions and their audit entries (C-002 revision 1).

A reviewer clears or blocks a held message by its hold identifier. The decision
records the reviewer and time on the MessageHold, returns the decided hold, and
writes one append-only AuditEvent in the same unit of work, so an unavailable
audit store blocks and rolls back the decision (FEAT-011 AC5/AC6, FEAT-014,
NFR-021).
"""

from __future__ import annotations

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.admin import service as admin_service
from app.audit.models import AuditEvent
from app.persistence.database import Database
from app.persistence.models.conversations import MessageHold
from app.persistence.models.enums import (
    ActorRole,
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
)


async def _held_case(database: Database):
    reporter = await create_user(database, display_name="Jonas Weber")
    owner = await create_user(database, display_name="Dana Whitfield")
    thread = await create_thread(database, participant_ids=[owner.id, reporter.id])
    message = await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.HUMAN,
        sender_user_id=owner.id,
        body="A message the safety gate held.",
        status=MessageStatus.HELD,
    )
    hold = await create_hold(database, message_id=message.id)
    report = await create_report(
        database,
        reporter_user_id=reporter.id,
        thread_id=thread.id,
        message_id=message.id,
        hold_id=hold.id,
    )
    staff = await create_user(
        database, display_name="Sam Okafor", role=UserRole.TRUST_SAFETY
    )
    return reporter, thread, message, hold, report, staff


async def _events(database: Database) -> list[AuditEvent]:
    async with database.session() as session:
        return list((await session.scalars(select(AuditEvent))).all())


async def _stored_hold(database: Database, hold_id: str) -> MessageHold:
    async with database.session() as session:
        row = await session.get(MessageHold, hold_id)
        assert row is not None
        return row


async def test_clearing_a_hold_records_the_reviewer_and_returns_it(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    _reporter, _thread, message, hold, _report, staff = await _held_case(database)
    headers = await auth(staff)

    response = await client.post(
        f"/v1/admin/holds/{hold.id}/decision",
        json={"status": "cleared", "reason": "  The message is a false positive.  "},
        headers=headers,
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["id"] == hold.id
    assert payload["messageId"] == message.id
    assert payload["status"] == "cleared"
    assert payload["reviewedByUserId"] == staff.id
    assert payload["reviewedAt"]
    assert payload["category"] == "self_harm"
    assert payload["severity"] == 0.91

    stored = await _stored_hold(database, hold.id)
    assert stored.status is MessageHoldStatus.CLEARED
    assert stored.reviewed_by_user_id == staff.id
    assert stored.reviewed_at is not None

    events = await _events(database)
    assert len(events) == 1
    event = events[0]
    assert event.actor_id == staff.id
    assert event.actor_role is ActorRole.TRUST_SAFETY
    assert event.action == "clear_message_hold"
    assert event.target_type.value == "message"
    assert event.target_id == message.id
    assert event.reason == "The message is a false positive."


async def test_blocking_a_hold_returns_the_blocked_hold_and_its_audit_entry(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    _reporter, _thread, message, hold, _report, staff = await _held_case(database)
    headers = await auth(staff)

    response = await client.post(
        f"/v1/admin/holds/{hold.id}/decision",
        json={"status": "blocked", "reason": "The message targets another person."},
        headers=headers,
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["id"] == hold.id
    assert payload["status"] == "blocked"
    assert payload["reviewedByUserId"] == staff.id

    stored = await _stored_hold(database, hold.id)
    assert stored.status is MessageHoldStatus.BLOCKED

    events = await _events(database)
    assert len(events) == 1
    assert events[0].action == "block_message_hold"
    assert events[0].target_type.value == "message"
    assert events[0].target_id == message.id


async def test_a_decided_hold_cannot_be_overwritten(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    _reporter, _thread, _message, hold, _report, staff = await _held_case(database)
    headers = await auth(staff)

    first = await client.post(
        f"/v1/admin/holds/{hold.id}/decision",
        json={"status": "cleared", "reason": "Released by the first analyst."},
        headers=headers,
    )
    assert first.status_code == 200

    second = await client.post(
        f"/v1/admin/holds/{hold.id}/decision",
        json={"status": "blocked", "reason": "Blocked by the second analyst."},
        headers=headers,
    )

    assert second.status_code == 409
    assert second.headers["content-type"].startswith("application/problem+json")
    stored = await _stored_hold(database, hold.id)
    assert stored.status is MessageHoldStatus.CLEARED
    events = await _events(database)
    assert len(events) == 1
    assert events[0].reason == "Released by the first analyst."


async def test_a_missing_hold_is_not_found(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    staff = await create_user(
        database, display_name="Sam Okafor", role=UserRole.TRUST_SAFETY
    )
    headers = await auth(staff)

    response = await client.post(
        "/v1/admin/holds/does-not-exist/decision",
        json={"status": "cleared", "reason": "Nothing to release."},
        headers=headers,
    )

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
    assert await _events(database) == []


async def test_a_failed_audit_write_blocks_and_rolls_back_the_decision(
    database: Database,
    client: httpx.AsyncClient,
    auth,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _reporter, _thread, _message, hold, _report, staff = await _held_case(database)
    headers = await auth(staff)

    def refuse(*_args: object, **_kwargs: object) -> None:
        raise SQLAlchemyError("audit store down")

    monkeypatch.setattr(admin_service.audit_service, "record", refuse)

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


async def test_the_decision_requires_a_valid_status_and_reason(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    _reporter, _thread, _message, hold, _report, staff = await _held_case(database)
    headers = await auth(staff)

    blank_reason = await client.post(
        f"/v1/admin/holds/{hold.id}/decision",
        json={"status": "cleared", "reason": "   "},
        headers=headers,
    )
    missing_reason = await client.post(
        f"/v1/admin/holds/{hold.id}/decision",
        json={"status": "cleared"},
        headers=headers,
    )
    held_status = await client.post(
        f"/v1/admin/holds/{hold.id}/decision",
        json={"status": "held", "reason": "Trying to leave the hold undecided."},
        headers=headers,
    )

    assert blank_reason.status_code == 422
    assert missing_reason.status_code == 422
    assert held_status.status_code == 422
    assert (await _stored_hold(database, hold.id)).status is MessageHoldStatus.HELD
    assert await _events(database) == []


async def test_support_cannot_decide_a_hold(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    _reporter, _thread, _message, hold, _report, _staff = await _held_case(database)
    support = await create_user(
        database, display_name="Priya Nair", role=UserRole.SUPPORT
    )
    headers = await auth(support)

    response = await client.post(
        f"/v1/admin/holds/{hold.id}/decision",
        json={"status": "cleared", "reason": "Support cannot release a hold."},
        headers=headers,
    )

    assert response.status_code == 403
    assert (await _stored_hold(database, hold.id)).status is MessageHoldStatus.HELD
    assert await _events(database) == []
