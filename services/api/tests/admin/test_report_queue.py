"""Case queue filters, oldest-first order, and keyset paging (C-002, Screen 20).

The queue is the console's landing read: every state is readable, open cases
surface by age, and a cursor never repeats or skips a case.
"""

from __future__ import annotations

from datetime import timedelta

import httpx

from app.persistence.database import Database
from app.persistence.models.enums import (
    ReportCategory,
    ReportStatus,
    UserRole,
)
from tests.admin.helpers import NOW, create_report, create_user


async def _queue(database: Database):
    reporter = await create_user(database, display_name="Jonas Weber")
    oldest = await create_report(
        database,
        reporter_user_id=reporter.id,
        status=ReportStatus.OPEN,
        category=ReportCategory.HARASSMENT,
        created_at=NOW - timedelta(hours=3),
    )
    triaged = await create_report(
        database,
        reporter_user_id=reporter.id,
        status=ReportStatus.TRIAGED,
        category=ReportCategory.SPAM,
        created_at=NOW - timedelta(hours=2),
    )
    newest = await create_report(
        database,
        reporter_user_id=reporter.id,
        status=ReportStatus.OPEN,
        category=ReportCategory.SAFETY,
        detail="The safety check held a message.",
        created_at=NOW - timedelta(hours=1),
    )
    resolved = await create_report(
        database,
        reporter_user_id=reporter.id,
        status=ReportStatus.RESOLVED,
        category=ReportCategory.HARASSMENT,
        created_at=NOW - timedelta(minutes=30),
        resolved_at=NOW,
    )
    staff = await create_user(
        database, display_name="Sam Okafor", role=UserRole.SUPPORT
    )
    return reporter, oldest, triaged, newest, resolved, staff


async def test_queue_returns_every_state_oldest_first(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    _reporter, oldest, triaged, newest, resolved, staff = await _queue(database)
    headers = await auth(staff)

    response = await client.get("/v1/admin/reports", headers=headers)

    assert response.status_code == 200, response.text
    payload = response.json()
    assert [item["id"] for item in payload["items"]] == [
        oldest.id,
        triaged.id,
        newest.id,
        resolved.id,
    ]
    assert payload["nextCursor"] is None
    assert payload["items"][0]["status"] == "open"


async def test_queue_filters_by_state_and_category(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    _reporter, oldest, _triaged, newest, _resolved, staff = await _queue(database)
    headers = await auth(staff)

    open_page = await client.get(
        "/v1/admin/reports", params={"status": "open"}, headers=headers
    )
    safety_page = await client.get(
        "/v1/admin/reports", params={"category": "safety"}, headers=headers
    )
    combined = await client.get(
        "/v1/admin/reports",
        params={"status": "open", "category": "harassment"},
        headers=headers,
    )

    assert open_page.status_code == 200
    assert [item["id"] for item in open_page.json()["items"]] == [
        oldest.id,
        newest.id,
    ]
    assert [item["id"] for item in safety_page.json()["items"]] == [newest.id]
    assert [item["id"] for item in combined.json()["items"]] == [oldest.id]


async def test_queue_cursor_pages_without_skipping_or_repeating(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    _reporter, oldest, triaged, newest, resolved, staff = await _queue(database)
    headers = await auth(staff)

    first = await client.get(
        "/v1/admin/reports", params={"limit": 2}, headers=headers
    )
    assert first.status_code == 200
    first_payload = first.json()
    assert [item["id"] for item in first_payload["items"]] == [
        oldest.id,
        triaged.id,
    ]
    cursor = first_payload["nextCursor"]
    assert cursor

    second = await client.get(
        "/v1/admin/reports",
        params={"limit": 2, "cursor": cursor},
        headers=headers,
    )
    assert second.status_code == 200
    second_payload = second.json()
    assert [item["id"] for item in second_payload["items"]] == [
        newest.id,
        resolved.id,
    ]
    assert second_payload["nextCursor"] is None


async def test_an_unreadable_cursor_is_a_bad_request(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    _reporter, _oldest, _triaged, _newest, _resolved, staff = await _queue(database)
    headers = await auth(staff)

    response = await client.get(
        "/v1/admin/reports", params={"cursor": "not-a-cursor"}, headers=headers
    )

    assert response.status_code == 400
    assert response.headers["content-type"].startswith("application/problem+json")
