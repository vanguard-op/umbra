"""Safety hold clearance and its audit entry (C-002; FEAT-011 AC5, NFR-021)."""

from __future__ import annotations

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.admin import service as admin_service
from app.audit.models import AuditEvent
from app.persistence.database import Database
from app.persistence.models.enums import (
    ActorRole,
    ReportStatus,
    SenderType,
    UserRole,
)
from tests.admin.helpers import (
    add_message,
    create_report,
    create_thread,
    create_user,
)


async def _held_case(database: Database, *, status: ReportStatus = ReportStatus.OPEN):
    reporter = await create_user(database, display_name="Jonas Weber")
    owner = await create_user(database, display_name="Dana Whitfield")
    thread = await create_thread(database, participant_ids=[owner.id, reporter.id])
    message = await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.HUMAN,
        sender_user_id=owner.id,
        body="A message the safety gate held.",
    )
    report = await create_report(
        database,
        reporter_user_id=reporter.id,
        thread_id=thread.id,
        message_id=message.id,
        status=status,
    )
    staff = await create_user(
        database, display_name="Sam Okafor", role=UserRole.TRUST_SAFETY
    )
    return reporter, report, staff


async def _events(database: Database) -> list[AuditEvent]:
    async with database.session() as session:
        return list((await session.scalars(select(AuditEvent))).all())


async def test_clearing_a_hold_writes_the_reviewer_and_reason(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    _reporter, report, staff = await _held_case(database)
    headers = await auth(staff)

    response = await client.post(
        f"/v1/admin/reports/{report.id}/hold-clearance",
        json={"reason": "  The message is a false positive.  "},
        headers=headers,
    )

    assert response.status_code == 204
    assert response.content == b""

    events = await _events(database)
    assert len(events) == 1
    event = events[0]
    assert event.actor_id == staff.id
    assert event.actor_role is ActorRole.TRUST_SAFETY
    assert event.action == "clear_report_hold"
    assert event.target_type.value == "report"
    assert event.target_id == report.id
    assert event.reason == "The message is a false positive."


async def test_a_report_without_a_held_message_is_a_conflict(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    reporter = await create_user(database, display_name="Jonas Weber")
    report = await create_report(database, reporter_user_id=reporter.id)
    staff = await create_user(
        database, display_name="Sam Okafor", role=UserRole.TRUST_SAFETY
    )
    headers = await auth(staff)

    response = await client.post(
        f"/v1/admin/reports/{report.id}/hold-clearance",
        json={"reason": "There is nothing held."},
        headers=headers,
    )

    assert response.status_code == 409
    assert response.headers["content-type"].startswith("application/problem+json")
    assert await _events(database) == []


async def test_a_decided_case_has_no_hold_to_clear(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    _reporter, report, staff = await _held_case(
        database, status=ReportStatus.RESOLVED
    )
    headers = await auth(staff)

    response = await client.post(
        f"/v1/admin/reports/{report.id}/hold-clearance",
        json={"reason": "The case is already closed."},
        headers=headers,
    )

    assert response.status_code == 409
    assert await _events(database) == []


async def test_a_failed_audit_write_blocks_the_hold_clearance(
    database: Database,
    client: httpx.AsyncClient,
    auth,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _reporter, report, staff = await _held_case(database)
    headers = await auth(staff)

    def refuse(*_args: object, **_kwargs: object) -> None:
        raise SQLAlchemyError("audit store down")

    monkeypatch.setattr(
        admin_service.audit_service, "record_hold_clearance", refuse
    )

    response = await client.post(
        f"/v1/admin/reports/{report.id}/hold-clearance",
        json={"reason": "The message is a false positive."},
        headers=headers,
    )

    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/problem+json")
    assert await _events(database) == []


async def test_hold_clearance_requires_a_reason(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    _reporter, report, staff = await _held_case(database)
    headers = await auth(staff)

    response = await client.post(
        f"/v1/admin/reports/{report.id}/hold-clearance",
        json={"reason": "   "},
        headers=headers,
    )

    assert response.status_code == 422
    assert await _events(database) == []
