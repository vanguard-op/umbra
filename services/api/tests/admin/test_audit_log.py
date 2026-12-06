"""Audit log filters, paging, and export cap (C-002, Screen 22).

The log is newest first and filterable by actor role, action, target class, and
an inclusive date range. The export returns the same filtered range capped at
10,000 rows and reports truncation.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx

from app.persistence.database import Database
from app.persistence.models.audit import AuditEvent
from app.persistence.models.enums import ActorRole, AuditTargetType, UserRole
from tests.admin.helpers import NOW, create_user


def _event(
    *,
    event_id: str,
    created_at: datetime,
    actor_role: ActorRole,
    action: str,
    target_type: AuditTargetType,
    target_id: str = "target-1",
) -> AuditEvent:
    return AuditEvent(
        id=event_id,
        actor_id="staff-1",
        actor_role=actor_role,
        action=action,
        target_type=target_type,
        target_id=target_id,
        reason="Reviewed the privileged action.",
        created_at=created_at,
    )


async def _seed(database: Database) -> tuple[AuditEvent, AuditEvent, AuditEvent, AuditEvent]:
    rows = (
        _event(
            event_id="audit-1",
            created_at=NOW - timedelta(hours=4),
            actor_role=ActorRole.SUPPORT,
            action="read_case",
            target_type=AuditTargetType.REPORT,
        ),
        _event(
            event_id="audit-2",
            created_at=NOW - timedelta(hours=3),
            actor_role=ActorRole.TRUST_SAFETY,
            action="suspend_shadow",
            target_type=AuditTargetType.SHADOW,
        ),
        _event(
            event_id="audit-3",
            created_at=NOW - timedelta(hours=2),
            actor_role=ActorRole.TRUST_SAFETY,
            action="warn_user",
            target_type=AuditTargetType.USER,
        ),
        _event(
            event_id="audit-4",
            created_at=NOW - timedelta(hours=1),
            actor_role=ActorRole.TRUST_SAFETY_LEAD,
            action="suspend_user",
            target_type=AuditTargetType.USER,
        ),
    )
    async with database.session() as session:
        session.add_all(rows)
        await session.commit()
    return rows


async def _staff(database: Database, *, role: UserRole) -> object:
    return await create_user(
        database, display_name="Sam Okafor", role=role
    )


async def test_audit_log_is_newest_first_and_filters(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    await _seed(database)
    staff = await _staff(database, role=UserRole.SUPPORT)
    headers = await auth(staff)

    page = await client.get("/v1/admin/audit-events", headers=headers)
    by_role = await client.get(
        "/v1/admin/audit-events", params={"actorRole": "trust_safety"}, headers=headers
    )
    by_action = await client.get(
        "/v1/admin/audit-events", params={"action": "warn_user"}, headers=headers
    )
    by_target = await client.get(
        "/v1/admin/audit-events", params={"targetType": "user"}, headers=headers
    )
    by_range = await client.get(
        "/v1/admin/audit-events",
        params={
            "from": (NOW - timedelta(hours=3)).isoformat(),
            "to": (NOW - timedelta(hours=2)).isoformat(),
        },
        headers=headers,
    )

    assert page.status_code == 200, page.text
    assert [item["id"] for item in page.json()["items"]] == [
        "audit-4",
        "audit-3",
        "audit-2",
        "audit-1",
    ]
    assert [item["id"] for item in by_role.json()["items"]] == [
        "audit-3",
        "audit-2",
    ]
    assert [item["id"] for item in by_action.json()["items"]] == ["audit-3"]
    assert [item["id"] for item in by_target.json()["items"]] == [
        "audit-4",
        "audit-3",
    ]
    assert [item["id"] for item in by_range.json()["items"]] == [
        "audit-3",
        "audit-2",
    ]
    assert page.json()["items"][0]["actorRole"] == "trust_safety_lead"
    assert page.json()["items"][0]["reason"] == "Reviewed the privileged action."


async def test_audit_log_cursor_advances_and_rejects_a_bad_cursor(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    await _seed(database)
    staff = await _staff(database, role=UserRole.TRUST_SAFETY)
    headers = await auth(staff)

    first = await client.get(
        "/v1/admin/audit-events", params={"limit": 2}, headers=headers
    )
    assert first.status_code == 200
    payload = first.json()
    assert [item["id"] for item in payload["items"]] == ["audit-4", "audit-3"]
    cursor = payload["nextCursor"]
    assert cursor

    second = await client.get(
        "/v1/admin/audit-events",
        params={"limit": 2, "cursor": cursor},
        headers=headers,
    )
    assert second.status_code == 200
    assert [item["id"] for item in second.json()["items"]] == ["audit-2", "audit-1"]
    assert second.json()["nextCursor"] is None

    bad = await client.get(
        "/v1/admin/audit-events", params={"cursor": "not-a-cursor"}, headers=headers
    )
    assert bad.status_code == 400
    assert bad.headers["content-type"].startswith("application/problem+json")


async def test_audit_log_rejects_an_inverted_date_range(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    await _seed(database)
    staff = await _staff(database, role=UserRole.TRUST_SAFETY)
    headers = await auth(staff)

    response = await client.get(
        "/v1/admin/audit-events",
        params={
            "from": (NOW - timedelta(hours=1)).isoformat(),
            "to": (NOW - timedelta(hours=4)).isoformat(),
        },
        headers=headers,
    )

    assert response.status_code == 400


async def test_export_returns_the_filtered_rows(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    await _seed(database)
    staff = await _staff(database, role=UserRole.TRUST_SAFETY)
    headers = await auth(staff)

    response = await client.get(
        "/v1/admin/audit-events/export",
        params={"action": "warn_user"},
        headers=headers,
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert [item["id"] for item in payload["items"]] == ["audit-3"]
    assert payload["truncated"] is False
    assert payload["generatedAt"]


async def test_export_is_forbidden_to_support(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    await _seed(database)
    staff = await _staff(database, role=UserRole.SUPPORT)
    headers = await auth(staff)

    response = await client.get("/v1/admin/audit-events/export", headers=headers)

    assert response.status_code == 403
    assert response.headers["content-type"].startswith("application/problem+json")


async def test_export_is_capped_and_reports_truncation(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    base = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
    rows = [
        _event(
            event_id=str(uuid4()),
            created_at=base + timedelta(seconds=index),
            actor_role=ActorRole.TRUST_SAFETY,
            action="bulk_export",
            target_type=AuditTargetType.REPORT,
        )
        for index in range(10_001)
    ]
    async with database.session() as session:
        session.add_all(rows)
        await session.commit()
    staff = await _staff(database, role=UserRole.TRUST_SAFETY_LEAD)
    headers = await auth(staff)

    response = await client.get(
        "/v1/admin/audit-events/export",
        params={"action": "bulk_export"},
        headers=headers,
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert len(payload["items"]) == 10_000
    assert payload["truncated"] is True
