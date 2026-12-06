"""Account and shadow enforcement writes (C-002; FEAT-014, NFR-021).

A suspension or warning writes its append-only audit entry before the effect in
one unit of work. Support can read the case but every enforcement route rejects
it, and a failed audit write blocks the action with the contract's 503.
"""

from __future__ import annotations

from uuid import uuid4

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.admin import service as admin_service
from app.audit.models import AuditEvent
from app.persistence.database import Database
from app.persistence.models.enums import (
    ActorRole,
    AuditTargetType,
    ShadowStatus,
    UserRole,
    UserStatus,
)
from app.persistence.models.identity import Shadow, User
from tests.admin.helpers import create_user, get_shadow


async def _targets(database: Database):
    target = await create_user(database, display_name="Dana Whitfield")
    shadow = await get_shadow(database, target.id)
    staff = await create_user(
        database, display_name="Sam Okafor", role=UserRole.TRUST_SAFETY
    )
    support = await create_user(
        database, display_name="Rae Lin", role=UserRole.SUPPORT
    )
    return target, shadow, staff, support


async def _events(database: Database) -> list[AuditEvent]:
    async with database.session() as session:
        return list((await session.scalars(select(AuditEvent))).all())


async def _stored_user(database: Database, user_id: str) -> User:
    async with database.session() as session:
        row = await session.get(User, user_id)
        assert row is not None
        return row


async def _stored_shadow(database: Database, shadow_id: str) -> Shadow:
    async with database.session() as session:
        row = await session.get(Shadow, shadow_id)
        assert row is not None
        return row


async def test_suspending_a_user_audits_before_the_status_change(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    target, _shadow, staff, _support = await _targets(database)
    headers = await auth(staff)

    response = await client.post(
        f"/v1/admin/users/{target.id}/suspension",
        json={"reason": "  Repeated harassment after a warning.  "},
        headers=headers,
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["id"] == target.id
    assert payload["status"] == "suspended"
    assert payload["email"] == target.email
    assert (await _stored_user(database, target.id)).status is UserStatus.SUSPENDED

    events = await _events(database)
    assert len(events) == 1
    event = events[0]
    assert event.actor_id == staff.id
    assert event.actor_role is ActorRole.TRUST_SAFETY
    assert event.action == "suspend_user"
    assert event.target_type is AuditTargetType.USER
    assert event.target_id == target.id
    assert event.reason == "Repeated harassment after a warning."


async def test_suspending_a_shadow_revokes_it_and_audits_the_shadow(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    _target, shadow, staff, _support = await _targets(database)
    headers = await auth(staff)

    response = await client.post(
        f"/v1/admin/shadows/{shadow.id}/suspension",
        json={"reason": "The shadow kept sending after consent was withdrawn."},
        headers=headers,
    )

    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["id"] == shadow.id
    assert payload["status"] == "revoked"
    assert (await _stored_shadow(database, shadow.id)).status is ShadowStatus.REVOKED

    events = await _events(database)
    assert len(events) == 1
    assert events[0].action == "suspend_shadow"
    assert events[0].target_type is AuditTargetType.SHADOW
    assert events[0].target_id == shadow.id


async def test_warning_returns_its_audit_entry_and_changes_no_status(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    target, _shadow, staff, _support = await _targets(database)
    headers = await auth(staff)

    response = await client.post(
        f"/v1/admin/users/{target.id}/warnings",
        json={"reason": "The account shared another person's private details."},
        headers=headers,
    )

    assert response.status_code == 201, response.text
    payload = response.json()
    assert payload["action"] == "warn_user"
    assert payload["actorId"] == staff.id
    assert payload["actorRole"] == "trust_safety"
    assert payload["targetType"] == "user"
    assert payload["targetId"] == target.id
    assert payload["reason"] == (
        "The account shared another person's private details."
    )
    assert (await _stored_user(database, target.id)).status is UserStatus.ACTIVE
    assert len(await _events(database)) == 1


async def test_a_failed_audit_write_blocks_suspension_and_warning(
    database: Database,
    client: httpx.AsyncClient,
    auth,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    target, shadow, staff, _support = await _targets(database)
    headers = await auth(staff)

    def refuse(*_args: object, **_kwargs: object) -> None:
        raise SQLAlchemyError("audit store down")

    monkeypatch.setattr(admin_service.audit_service, "record", refuse)

    user_response = await client.post(
        f"/v1/admin/users/{target.id}/suspension",
        json={"reason": "Repeated harassment."},
        headers=headers,
    )
    shadow_response = await client.post(
        f"/v1/admin/shadows/{shadow.id}/suspension",
        json={"reason": "The shadow kept sending."},
        headers=headers,
    )
    warning_response = await client.post(
        f"/v1/admin/users/{target.id}/warnings",
        json={"reason": "A first warning."},
        headers=headers,
    )

    for response in (user_response, shadow_response, warning_response):
        assert response.status_code == 503
        assert response.headers["content-type"].startswith(
            "application/problem+json"
        )
    assert (await _stored_user(database, target.id)).status is UserStatus.ACTIVE
    assert (await _stored_shadow(database, shadow.id)).status is ShadowStatus.ACTIVE
    assert await _events(database) == []


async def test_support_cannot_enforce(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    target, shadow, _staff, support = await _targets(database)
    headers = await auth(support)

    responses = [
        await client.post(
            f"/v1/admin/users/{target.id}/suspension",
            json={"reason": "Support cannot suspend."},
            headers=headers,
        ),
        await client.post(
            f"/v1/admin/shadows/{shadow.id}/suspension",
            json={"reason": "Support cannot suspend."},
            headers=headers,
        ),
        await client.post(
            f"/v1/admin/users/{target.id}/warnings",
            json={"reason": "Support cannot warn."},
            headers=headers,
        ),
        await client.get("/v1/admin/audit-events/export", headers=headers),
    ]

    for response in responses:
        assert response.status_code == 403
        assert response.headers["content-type"].startswith(
            "application/problem+json"
        )
    assert (await _stored_user(database, target.id)).status is UserStatus.ACTIVE
    assert (await _stored_shadow(database, shadow.id)).status is ShadowStatus.ACTIVE
    assert await _events(database) == []


async def test_missing_targets_are_not_found(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    _target, _shadow, staff, _support = await _targets(database)
    headers = await auth(staff)

    responses = [
        await client.post(
            f"/v1/admin/users/{uuid4()}/suspension",
            json={"reason": "Suspending an absent account."},
            headers=headers,
        ),
        await client.post(
            f"/v1/admin/shadows/{uuid4()}/suspension",
            json={"reason": "Suspending an absent shadow."},
            headers=headers,
        ),
        await client.post(
            f"/v1/admin/users/{uuid4()}/warnings",
            json={"reason": "Warning an absent account."},
            headers=headers,
        ),
    ]

    for response in responses:
        assert response.status_code == 404
    assert await _events(database) == []


async def test_a_reason_is_required_at_the_boundary(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    target, shadow, staff, _support = await _targets(database)
    headers = await auth(staff)

    assert (
        await client.post(
            f"/v1/admin/users/{target.id}/suspension",
            json={"reason": "   "},
            headers=headers,
        )
    ).status_code == 422
    assert (
        await client.post(
            f"/v1/admin/shadows/{shadow.id}/suspension",
            json={},
            headers=headers,
        )
    ).status_code == 422
    assert (
        await client.post(
            f"/v1/admin/users/{target.id}/warnings",
            json={"reason": ""},
            headers=headers,
        )
    ).status_code == 422
    assert await _events(database) == []


async def test_a_second_suspension_is_a_conflict(
    database: Database, client: httpx.AsyncClient, auth
) -> None:
    target, shadow, staff, _support = await _targets(database)
    headers = await auth(staff)

    first_user = await client.post(
        f"/v1/admin/users/{target.id}/suspension",
        json={"reason": "Repeated harassment."},
        headers=headers,
    )
    second_user = await client.post(
        f"/v1/admin/users/{target.id}/suspension",
        json={"reason": "Suspending again."},
        headers=headers,
    )
    first_shadow = await client.post(
        f"/v1/admin/shadows/{shadow.id}/suspension",
        json={"reason": "The shadow kept sending."},
        headers=headers,
    )
    second_shadow = await client.post(
        f"/v1/admin/shadows/{shadow.id}/suspension",
        json={"reason": "Suspending again."},
        headers=headers,
    )

    assert first_user.status_code == 200
    assert second_user.status_code == 409
    assert first_shadow.status_code == 200
    assert second_shadow.status_code == 409
    assert len(await _events(database)) == 2
