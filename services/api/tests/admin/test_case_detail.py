"""One case with thread, message, and action context (C-002; FEAT-014, Screen 21)."""

from __future__ import annotations

import logging
from datetime import timedelta
from uuid import uuid4

import httpx

from app.admin.events import EVT_ADMIN_CASE_OPENED
from app.persistence.database import Database
from app.persistence.models.enums import (
    MessageHoldCategory,
    MessageStatus,
    ReportCategory,
    ReportSource,
    SenderType,
    UserRole,
)
from tests.admin.helpers import (
    add_message,
    create_action,
    create_friendship,
    create_hold,
    create_report,
    create_thread,
    create_user,
    get_shadow,
)


async def _case(database: Database, **report_overrides):
    owner = await create_user(database, display_name="Dana Whitfield")
    recipient = await create_user(database, display_name="Jonas Weber")
    thread = await create_thread(
        database, participant_ids=[owner.id, recipient.id]
    )
    friendship = await create_friendship(
        database, requester_id=owner.id, addressee_id=recipient.id
    )
    shadow = await get_shadow(database, owner.id)
    reported = await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.SHADOW,
        sender_shadow_id=shadow.id,
        body="You should not talk to anyone else about this.",
        disclosure_label="Dana's shadow · AI",
    )
    reply = await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.HUMAN,
        sender_user_id=recipient.id,
        body="Please stop messaging me.",
        created_at=reported.created_at + timedelta(seconds=1),
    )
    action = await create_action(
        database,
        thread_id=thread.id,
        owner_user_id=owner.id,
        actor_shadow_id=shadow.id,
    )
    report = await create_report(
        database,
        reporter_user_id=recipient.id,
        thread_id=thread.id,
        message_id=reported.id,
        category=ReportCategory.HARASSMENT,
        **report_overrides,
    )
    return owner, recipient, thread, friendship, shadow, reported, reply, action, report


async def test_case_assembles_transcript_accounts_and_action_history(
    database: Database,
    client: httpx.AsyncClient,
    login,
    caplog,
) -> None:
    owner, recipient, thread, friendship, shadow, reported, reply, action, report = (
        await _case(database)
    )
    await create_user(
        database,
        display_name="Sam Okafor",
        email="sam@umbra.test",
        role=UserRole.SUPPORT,
    )
    headers = await login("sam@umbra.test")

    with caplog.at_level(logging.INFO, logger="app.admin.analytics"):
        response = await client.get(f"/v1/admin/reports/{report.id}", headers=headers)

    assert response.status_code == 200
    payload = response.json()
    assert payload["report"]["id"] == report.id
    assert payload["report"]["reporterUserId"] == recipient.id
    assert payload["report"]["category"] == "harassment"
    assert payload["report"]["status"] == "open"

    assert payload["thread"]["id"] == thread.id
    assert payload["thread"]["kind"] == "shadow_shadow"
    assert {row["role"] for row in payload["participants"]} == {"owner", "recipient"}

    assert [message["body"] for message in payload["messages"]] == [
        reported.body,
        reply.body,
    ]
    assert payload["messages"][0]["disclosureLabel"] == "Dana's shadow · AI"

    assert [row["id"] for row in payload["actions"]] == [action.id]
    assert payload["actions"][0]["description"] == action.description

    assert payload["friendship"]["id"] == friendship.id
    assert payload["friendship"]["status"] == "accepted"
    assert payload["reporter"]["id"] == recipient.id
    assert payload["reporter"]["displayName"] == "Jonas Weber"
    assert "email" not in payload["reporter"]
    assert payload["reporterAccountDeleted"] is False
    assert "hold" not in payload
    assert payload["owner"]["id"] == owner.id
    assert payload["owner"]["displayName"] == "Dana Whitfield"
    assert "email" not in payload["owner"]
    assert payload["shadow"]["id"] == shadow.id
    assert payload["shadow"]["status"] == "active"

    events = [
        record
        for record in caplog.records
        if getattr(record, "eventId", None) == EVT_ADMIN_CASE_OPENED
    ]
    assert len(events) == 1
    assert events[0].status == "open"
    assert events[0].category == "harassment"


async def test_case_without_a_thread_returns_empty_context(
    database: Database, client: httpx.AsyncClient, login
) -> None:
    reporter = await create_user(database, display_name="Jonas Weber")
    report = await create_report(
        database,
        reporter_user_id=reporter.id,
        category=ReportCategory.PRIVACY,
        detail="A privacy concern about the product.",
    )
    await create_user(
        database,
        display_name="Sam Okafor",
        email="sam@umbra.test",
        role=UserRole.SUPPORT,
    )
    headers = await login("sam@umbra.test")

    response = await client.get(f"/v1/admin/reports/{report.id}", headers=headers)

    assert response.status_code == 200
    payload = response.json()
    assert "thread" not in payload
    assert payload["participants"] == []
    assert payload["messages"] == []
    assert payload["actions"] == []
    assert payload["reporter"]["id"] == reporter.id
    assert payload["reporterAccountDeleted"] is False
    assert "owner" not in payload
    assert "shadow" not in payload


async def test_a_safety_hold_case_projects_the_hold_and_withheld_messages(
    database: Database, client: httpx.AsyncClient, login
) -> None:
    owner = await create_user(database, display_name="Dana Whitfield")
    thread = await create_thread(database, participant_ids=[owner.id])
    shadow = await get_shadow(database, owner.id)
    held = await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.SHADOW,
        sender_shadow_id=shadow.id,
        body="A reply the safety check withheld.",
        disclosure_label="Dana's shadow · AI",
        status=MessageStatus.HELD,
    )
    blocked = await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.SHADOW,
        sender_shadow_id=shadow.id,
        body="A reply a reviewer kept from sending.",
        disclosure_label="Dana's shadow · AI",
        status=MessageStatus.BLOCKED,
    )
    hold = await create_hold(
        database,
        message_id=held.id,
        category=MessageHoldCategory.VIOLENCE,
        severity=0.83,
        reason="The reply was classified as violence above the delivery threshold.",
    )
    report = await create_report(
        database,
        reporter_user_id=None,
        source=ReportSource.SAFETY_CHECK,
        hold_id=hold.id,
        thread_id=thread.id,
        message_id=held.id,
        category=ReportCategory.SAFETY,
        detail=hold.reason,
    )
    await create_user(
        database,
        display_name="Sam Okafor",
        email="sam@umbra.test",
        role=UserRole.SUPPORT,
    )
    headers = await login("sam@umbra.test")

    response = await client.get(f"/v1/admin/reports/{report.id}", headers=headers)

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["report"]["source"] == "safety_check"
    assert payload["report"]["holdId"] == hold.id

    assert payload["hold"]["id"] == hold.id
    assert payload["hold"]["messageId"] == held.id
    assert payload["hold"]["category"] == "violence"
    assert payload["hold"]["severity"] == 0.83
    assert payload["hold"]["status"] == "held"
    assert payload["hold"]["reason"] == hold.reason

    held_rows = {row["id"]: row for row in payload["messages"]}
    assert held_rows[held.id]["status"] == "held"
    assert held_rows[blocked.id]["status"] == "blocked"

    assert payload["reporterAccountDeleted"] is False
    assert "reporter" not in payload


async def test_a_reporter_deleted_case_has_no_reporter_identity(
    database: Database, client: httpx.AsyncClient, login
) -> None:
    report = await create_report(
        database,
        reporter_user_id=None,
        reporter_ref="case-ref-7f3a",
        source=ReportSource.USER,
        detail="A report that outlived its reporter.",
    )
    await create_user(
        database,
        display_name="Sam Okafor",
        email="sam@umbra.test",
        role=UserRole.SUPPORT,
    )
    headers = await login("sam@umbra.test")

    response = await client.get(f"/v1/admin/reports/{report.id}", headers=headers)

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["reporterAccountDeleted"] is True
    assert "reporter" not in payload
    assert payload["report"]["reporterRef"] == "case-ref-7f3a"
    assert "reporterUserId" not in payload["report"]


async def test_support_can_read_but_cannot_enforce(
    database: Database, client: httpx.AsyncClient, login
) -> None:
    _owner, _recipient, _thread, _friendship, _shadow, _reported, _reply, _action, report = (
        await _case(database)
    )
    await create_user(
        database,
        display_name="Sam Okafor",
        email="sam@umbra.test",
        role=UserRole.SUPPORT,
    )
    headers = await login("sam@umbra.test")

    assert (
        await client.get(f"/v1/admin/reports/{report.id}", headers=headers)
    ).status_code == 200

    resolution = await client.post(
        f"/v1/admin/reports/{report.id}/resolution",
        json={"status": "resolved", "reason": "Reviewed and closed."},
        headers=headers,
    )
    assert resolution.status_code == 403

    hold = await client.post(
        f"/v1/admin/holds/{uuid4()}/decision",
        json={"status": "cleared", "reason": "False positive."},
        headers=headers,
    )
    assert hold.status_code == 403


async def test_case_requires_a_staff_second_factor(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    support = await create_user(
        database, display_name="Sam Okafor", role=UserRole.SUPPORT
    )
    report = await create_report(database, reporter_user_id=support.id)

    no_second_factor = await auth(support, second_factor=False)
    denied = await client.get(
        f"/v1/admin/reports/{report.id}", headers=no_second_factor
    )
    assert denied.status_code == 403

    owner = await create_user(database, display_name="Dana Whitfield")
    owner_headers = await auth(owner)
    forbidden = await client.get(
        f"/v1/admin/reports/{report.id}", headers=owner_headers
    )
    assert forbidden.status_code == 403


async def test_missing_case_is_not_found(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    support = await create_user(
        database, display_name="Sam Okafor", role=UserRole.TRUST_SAFETY
    )
    headers = await auth(support)

    response = await client.get(f"/v1/admin/reports/{uuid4()}", headers=headers)

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
