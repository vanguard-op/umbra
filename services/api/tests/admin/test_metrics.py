"""Dashboard count aggregates (C-002, Screen 20).

The metrics route answers with read-only counts: open cases, holds still
awaiting review, and failed or cancelled actions.
"""

from __future__ import annotations

import httpx

from app.persistence.database import Database
from app.persistence.models.enums import (
    ActionStatus,
    MessageHoldStatus,
    MessageStatus,
    ReportStatus,
    SenderType,
    UserRole,
)
from tests.admin.helpers import (
    add_message,
    create_action,
    create_hold,
    create_report,
    create_thread,
    create_user,
    get_shadow,
)


async def _seed_counts(database: Database):
    owner = await create_user(database, display_name="Dana Whitfield")
    reporter = await create_user(database, display_name="Jonas Weber")
    thread = await create_thread(database, participant_ids=[owner.id, reporter.id])
    shadow = await get_shadow(database, owner.id)

    await create_report(
        database, reporter_user_id=reporter.id, status=ReportStatus.OPEN
    )
    await create_report(
        database, reporter_user_id=reporter.id, status=ReportStatus.OPEN
    )
    await create_report(
        database, reporter_user_id=reporter.id, status=ReportStatus.TRIAGED
    )
    await create_report(
        database,
        reporter_user_id=reporter.id,
        status=ReportStatus.RESOLVED,
        resolved_at=None,
    )

    for status in (
        MessageHoldStatus.HELD,
        MessageHoldStatus.HELD,
        MessageHoldStatus.CLEARED,
    ):
        message = await add_message(
            database,
            thread_id=thread.id,
            sender_type=SenderType.HUMAN,
            sender_user_id=owner.id,
            body="A message the safety gate reviewed.",
            status=MessageStatus.HELD,
        )
        await create_hold(database, message_id=message.id, status=status)

    for status in (
        ActionStatus.FAILED,
        ActionStatus.CANCELLED,
        ActionStatus.EXECUTED,
        ActionStatus.PROPOSED,
    ):
        await create_action(
            database,
            thread_id=thread.id,
            owner_user_id=owner.id,
            actor_shadow_id=shadow.id,
            status=status,
        )

    staff = await create_user(
        database, display_name="Sam Okafor", role=UserRole.SUPPORT
    )
    return staff


async def test_metrics_count_open_cases_holds_and_failed_actions(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    staff = await _seed_counts(database)
    headers = await auth(staff)

    response = await client.get("/v1/admin/metrics", headers=headers)

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["openReports"] == 2
    assert payload["safetyHolds"] == 2
    assert payload["failedActions"] == 2
    assert payload["generatedAt"]
