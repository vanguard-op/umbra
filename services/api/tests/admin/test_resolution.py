"""Case resolution and its audit entry (C-002; FEAT-014 AC5, NFR-021)."""

from __future__ import annotations

import logging
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.admin import service as admin_service
from app.admin.events import EVT_REPORT_RESOLVED
from app.audit.models import AuditEvent
from app.persistence.database import Database
from app.persistence.models.enums import ActorRole, ReportStatus, UserRole
from app.persistence.models.safety import Report
from tests.admin.helpers import create_report, create_user


async def _report(database: Database):
    reporter = await create_user(database, display_name="Jonas Weber")
    report = await create_report(database, reporter_user_id=reporter.id)
    staff = await create_user(
        database,
        display_name="Sam Okafor",
        role=UserRole.TRUST_SAFETY,
    )
    return reporter, report, staff


async def _events(database: Database) -> list[AuditEvent]:
    async with database.session() as session:
        return list((await session.scalars(select(AuditEvent))).all())


async def _stored_report(database: Database, report_id: str) -> Report:
    async with database.session() as session:
        row = await session.get(Report, report_id)
        assert row is not None
        return row


async def test_resolution_records_status_reason_and_audit(
    database: Database, client: httpx.AsyncClient, auth, caplog
) -> None:
    _reporter, report, staff = await _report(database)
    headers = await auth(staff)

    with caplog.at_level(logging.INFO, logger="app.admin.analytics"):
        response = await client.post(
            f"/v1/admin/reports/{report.id}/resolution",
            json={"status": "resolved", "reason": "  Reviewed the thread and closed it.  "},
            headers=headers,
        )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["id"] == report.id
    assert payload["status"] == "resolved"
    assert payload["resolvedAt"]

    stored = await _stored_report(database, report.id)
    assert stored.status is ReportStatus.RESOLVED
    assert stored.resolved_at is not None

    events = await _events(database)
    assert len(events) == 1
    event = events[0]
    assert event.actor_id == staff.id
    assert event.actor_role is ActorRole.TRUST_SAFETY
    assert event.action == "resolve_report"
    assert event.target_type.value == "report"
    assert event.target_id == report.id
    assert event.reason == "Reviewed the thread and closed it."

    analytics = [
        record
        for record in caplog.records
        if getattr(record, "eventId", None) == EVT_REPORT_RESOLVED
    ]
    assert len(analytics) == 1
    assert analytics[0].status == "resolved"


async def test_dismissal_is_audited_as_a_dismissal(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    _reporter, report, staff = await _report(database)
    headers = await auth(staff)

    response = await client.post(
        f"/v1/admin/reports/{report.id}/resolution",
        json={"status": "dismissed", "reason": "The report does not describe a policy breach."},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "dismissed"
    events = await _events(database)
    assert len(events) == 1
    assert events[0].action == "dismiss_report"


async def test_a_decided_case_cannot_be_overwritten(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    _reporter, report, staff = await _report(database)
    headers = await auth(staff)

    first = await client.post(
        f"/v1/admin/reports/{report.id}/resolution",
        json={"status": "resolved", "reason": "Resolved by the first analyst."},
        headers=headers,
    )
    assert first.status_code == 200

    second = await client.post(
        f"/v1/admin/reports/{report.id}/resolution",
        json={"status": "dismissed", "reason": "Dismissed by the second analyst."},
        headers=headers,
    )

    assert second.status_code == 409
    assert second.headers["content-type"].startswith("application/problem+json")
    stored = await _stored_report(database, report.id)
    assert stored.status is ReportStatus.RESOLVED
    events = await _events(database)
    assert len(events) == 1
    assert events[0].reason == "Resolved by the first analyst."


async def test_a_failed_audit_write_blocks_and_rolls_back_the_decision(
    database: Database,
    client: httpx.AsyncClient,
    auth,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _reporter, report, staff = await _report(database)
    headers = await auth(staff)

    def refuse(*_args: object, **_kwargs: object) -> None:
        raise SQLAlchemyError("audit store down")

    monkeypatch.setattr(admin_service.audit_service, "record", refuse)

    response = await client.post(
        f"/v1/admin/reports/{report.id}/resolution",
        json={"status": "resolved", "reason": "Reviewed and closed."},
        headers=headers,
    )

    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/problem+json")
    stored = await _stored_report(database, report.id)
    assert stored.status is ReportStatus.OPEN
    assert stored.resolved_at is None
    assert await _events(database) == []


async def test_resolution_rejects_a_case_state_at_the_boundary(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    _reporter, report, staff = await _report(database)
    headers = await auth(staff)

    for status in ("open", "triaged", "pending"):
        response = await client.post(
            f"/v1/admin/reports/{report.id}/resolution",
            json={"status": status, "reason": "Trying an invalid state."},
            headers=headers,
        )
        assert response.status_code == 422

    assert await _events(database) == []


async def test_resolution_requires_a_reason(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    _reporter, report, staff = await _report(database)
    headers = await auth(staff)

    empty = await client.post(
        f"/v1/admin/reports/{report.id}/resolution",
        json={"status": "resolved", "reason": "   "},
        headers=headers,
    )
    missing = await client.post(
        f"/v1/admin/reports/{report.id}/resolution",
        json={"status": "resolved"},
        headers=headers,
    )

    assert empty.status_code == 422
    assert missing.status_code == 422
    assert await _events(database) == []


async def test_missing_case_is_not_found(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    staff = await create_user(
        database, display_name="Sam Okafor", role=UserRole.TRUST_SAFETY_LEAD
    )
    headers = await auth(staff)

    response = await client.post(
        f"/v1/admin/reports/{uuid4()}/resolution",
        json={"status": "resolved", "reason": "Reviewed and closed."},
        headers=headers,
    )

    assert response.status_code == 404
    assert await _events(database) == []
