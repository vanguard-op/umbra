"""C-001 report creation and listing (FEAT-010, Screen 8; EVT-023)."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from uuid import uuid4

import httpx

from app.persistence.models.enums import (
    ReportSource,
    ReportStatus,
    SenderType,
    ThreadKind,
)
from app.persistence.models.identity import User
from app.persistence.models.safety import Report
from app.safety.events import EVT_REPORT_SUBMITTED
from tests.safety.safety_helpers import (
    NOW,
    add_message,
    create_thread,
    create_user,
)


async def _pair(database):
    dana = await create_user(database, display_name="Dana Whitfield")
    jonas = await create_user(database, display_name="Jonas Weber")
    thread = await create_thread(
        database, kind=ThreadKind.SHADOW_SHADOW, participant_ids=[dana.id, jonas.id]
    )
    message = await add_message(
        database,
        thread_id=thread.id,
        sender_type=SenderType.HUMAN,
        body="The message I am reporting.",
        sender_user_id=dana.id,
    )
    return dana, jonas, thread, message


def _body(*, thread_id: str | None = None, message_id: str | None = None, **extra):
    payload: dict[str, object] = {
        "category": "harassment",
        "detail": "The agent kept pressuring me after I asked it to stop.",
    }
    if thread_id is not None:
        payload["threadId"] = thread_id
    if message_id is not None:
        payload["messageId"] = message_id
    payload.update(extra)
    return payload


async def test_report_records_category_message_and_thread(
    database, client: httpx.AsyncClient, auth, caplog
) -> None:
    _dana, jonas, thread, message = await _pair(database)
    headers = await auth(jonas.id)

    with caplog.at_level(logging.INFO, logger="app.safety.analytics"):
        response = await client.post(
            "/v1/reports",
            json=_body(
                thread_id=thread.id,
                message_id=message.id,
                category="self_harm",
                detail="The message encouraged me to hurt myself.",
            ),
            headers=headers,
        )

    assert response.status_code == 201
    payload = response.json()
    assert payload["reporterUserId"] == jonas.id
    assert payload["threadId"] == thread.id
    assert payload["messageId"] == message.id
    assert payload["category"] == "self_harm"
    assert payload["status"] == "open"
    assert payload["detail"] == "The message encouraged me to hurt myself."
    assert payload["createdAt"]
    assert "resolvedAt" not in payload
    events = [
        record
        for record in caplog.records
        if getattr(record, "eventId", None) == EVT_REPORT_SUBMITTED
    ]
    assert len(events) == 1
    assert events[0].category == "self_harm"
    assert events[0].userId == jonas.id


async def test_report_mints_a_pseudonymous_reporter_reference(
    database, client: httpx.AsyncClient, auth
) -> None:
    _dana, jonas, thread, _message = await _pair(database)
    headers = await auth(jonas.id)

    response = await client.post(
        "/v1/reports",
        json=_body(thread_id=thread.id, category="harassment"),
        headers=headers,
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["reporterUserId"] == jonas.id
    assert payload["source"] == "user"
    assert payload["reporterRef"]
    assert jonas.email not in str(payload)


async def test_deleting_the_reporter_keeps_the_anonymized_case(
    database, client: httpx.AsyncClient, auth
) -> None:
    _dana, jonas, thread, message = await _pair(database)
    headers = await auth(jonas.id)

    created = await client.post(
        "/v1/reports",
        json=_body(thread_id=thread.id, message_id=message.id, category="harassment"),
        headers=headers,
    )
    assert created.status_code == 201
    reporter_ref = created.json()["reporterRef"]

    async with database.session() as session:
        user = await session.get(User, jonas.id)
        await session.delete(user)
        await session.commit()
        retained = await session.get(Report, created.json()["id"])

    assert retained is not None
    assert retained.reporter_user_id is None
    assert retained.reporter_ref == reporter_ref
    assert retained.category == "harassment"
    assert retained.thread_id == thread.id
    assert retained.message_id == message.id
    assert retained.source == "user"


async def test_report_without_a_thread_is_allowed(
    database, client: httpx.AsyncClient, auth
) -> None:
    jonas = await create_user(database, display_name="Jonas Weber")
    headers = await auth(jonas.id)

    response = await client.post(
        "/v1/reports",
        json=_body(category="privacy", detail="A privacy concern about the product."),
        headers=headers,
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["reporterUserId"] == jonas.id
    assert "threadId" not in payload
    assert "messageId" not in payload


async def test_report_rejects_a_message_without_its_thread(
    database, client: httpx.AsyncClient, auth
) -> None:
    _dana, jonas, _thread, message = await _pair(database)
    headers = await auth(jonas.id)

    response = await client.post(
        "/v1/reports",
        json=_body(message_id=message.id, category="harassment"),
        headers=headers,
    )

    assert response.status_code == 422


async def test_report_about_a_thread_the_reporter_cannot_see_is_not_found(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _jonas, thread, _message = await _pair(database)
    outsider = await create_user(database, display_name="Outside Person")
    headers = await auth(outsider.id)

    response = await client.post(
        "/v1/reports",
        json=_body(thread_id=thread.id, category="harassment"),
        headers=headers,
    )

    assert response.status_code == 404
    assert dana.id not in response.text


async def test_report_message_must_belong_to_the_named_thread(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, jonas, thread, _message = await _pair(database)
    other_thread = await create_thread(
        database, kind=ThreadKind.SHADOW_SHADOW, participant_ids=[dana.id, jonas.id]
    )
    other_message = await add_message(
        database,
        thread_id=other_thread.id,
        sender_type=SenderType.HUMAN,
        body="A different message.",
        sender_user_id=jonas.id,
    )
    headers = await auth(jonas.id)

    response = await client.post(
        "/v1/reports",
        json=_body(thread_id=thread.id, message_id=other_message.id, category="spam"),
        headers=headers,
    )

    assert response.status_code == 404


async def test_list_reports_is_scoped_to_the_reporter_and_filters_status(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, jonas, thread, _message = await _pair(database)
    jonas_headers = await auth(jonas.id)
    dana_headers = await auth(dana.id)

    first = await client.post(
        "/v1/reports",
        json=_body(thread_id=thread.id, category="harassment"),
        headers=jonas_headers,
    )
    second = await client.post(
        "/v1/reports",
        json=_body(thread_id=thread.id, category="spam"),
        headers=jonas_headers,
    )
    await client.post(
        "/v1/reports",
        json=_body(thread_id=thread.id, category="privacy"),
        headers=dana_headers,
    )
    assert first.status_code == 201
    assert second.status_code == 201

    async with database.session() as session:
        row = await session.get(Report, second.json()["id"])
        assert row is not None
        row.status = ReportStatus.RESOLVED
        row.resolved_at = NOW
        await session.commit()

    listed = await client.get("/v1/reports", headers=jonas_headers)
    assert listed.status_code == 200
    items = listed.json()["items"]
    assert {item["id"] for item in items} == {first.json()["id"], second.json()["id"]}
    assert listed.json()["nextCursor"] is None

    resolved = await client.get("/v1/reports?status=resolved", headers=jonas_headers)
    assert resolved.status_code == 200
    assert [item["id"] for item in resolved.json()["items"]] == [second.json()["id"]]
    assert resolved.json()["items"][0]["resolvedAt"]


async def test_list_reports_uses_a_stable_cursor(database, client: httpx.AsyncClient, auth) -> None:
    jonas = await create_user(database, display_name="Jonas Weber")
    headers = await auth(jonas.id)
    ids: list[str] = []
    for offset in range(3):
        report = Report(
            id=str(uuid4()),
            reporter_user_id=jonas.id,
            reporter_ref=str(uuid4()),
            source=ReportSource.USER,
            category="spam",
            detail=f"Report {offset}",
            status=ReportStatus.OPEN,
            created_at=datetime(2026, 12, 5, 9, offset, tzinfo=UTC),
        )
        async with database.session() as session:
            session.add(report)
            await session.commit()
        ids.append(report.id)

    first = await client.get("/v1/reports?limit=2", headers=headers)
    assert first.status_code == 200
    assert [item["id"] for item in first.json()["items"]] == [ids[2], ids[1]]
    cursor = first.json()["nextCursor"]
    assert cursor

    second = await client.get(f"/v1/reports?limit=2&cursor={cursor}", headers=headers)
    assert second.status_code == 200
    assert [item["id"] for item in second.json()["items"]] == [ids[0]]
    assert second.json()["nextCursor"] is None


async def test_unreadable_cursor_is_a_bad_request(
    database, client: httpx.AsyncClient, auth
) -> None:
    jonas = await create_user(database, display_name="Jonas Weber")
    response = await client.get("/v1/reports?cursor=not-a-cursor", headers=await auth(jonas.id))
    assert response.status_code == 400


async def test_report_requires_authentication(client: httpx.AsyncClient) -> None:
    response = await client.get("/v1/reports")
    assert response.status_code == 401


async def test_report_rejects_an_unknown_field(database, client: httpx.AsyncClient, auth) -> None:
    jonas = await create_user(database, display_name="Jonas Weber")
    response = await client.post(
        "/v1/reports",
        json=_body(category="spam", reporterUserId=jonas.id),
        headers=await auth(jonas.id),
    )
    assert response.status_code == 422
