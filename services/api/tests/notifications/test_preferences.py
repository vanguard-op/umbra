"""Notification preference read and replace (C-001; Screen 18)."""

from __future__ import annotations

import httpx
from notification_helpers import create_preference, create_user

from app.persistence.models.enums import NotificationChannel, UserRole


async def test_missing_preference_is_not_found(client: httpx.AsyncClient, auth, database) -> None:
    dana = await create_user(database)

    response = await client.get(
        "/v1/notification-preference", headers=await auth(dana.id)
    )

    assert response.status_code == 404
    problem = response.json()
    assert problem["status"] == 404
    assert problem["correlationId"]


async def test_put_creates_and_get_reads_the_preference(
    client: httpx.AsyncClient, auth, database
) -> None:
    dana = await create_user(database)

    saved = await client.put(
        "/v1/notification-preference",
        json={
            "digestHour": 18,
            "channels": "both",
            "quietStart": "22:00",
            "quietEnd": "07:00",
        },
        headers=await auth(dana.id),
    )

    assert saved.status_code == 200
    body = saved.json()
    assert body["userId"] == dana.id
    assert body["digestHour"] == 18
    assert body["channels"] == "both"
    assert body["quietStart"] == "22:00"
    assert body["quietEnd"] == "07:00"
    assert body["id"]

    read = await client.get(
        "/v1/notification-preference", headers=await auth(dana.id)
    )
    assert read.status_code == 200
    assert read.json() == body


async def test_preference_omits_absent_quiet_fields(
    client: httpx.AsyncClient, auth, database
) -> None:
    dana = await create_user(database)

    response = await client.put(
        "/v1/notification-preference",
        json={"digestHour": 8, "channels": "email"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 200
    assert "quietStart" not in response.json()
    assert "quietEnd" not in response.json()


async def test_put_replaces_the_same_row(client: httpx.AsyncClient, auth, database) -> None:
    dana = await create_user(database)
    original = await create_preference(
        database,
        user_id=dana.id,
        digest_hour=9,
        channels=NotificationChannel.PUSH,
        quiet_start="23:00",
        quiet_end="06:00",
    )

    response = await client.put(
        "/v1/notification-preference",
        json={"digestHour": 7, "channels": "none"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == original.id
    assert body["digestHour"] == 7
    assert body["channels"] == "none"
    assert "quietStart" not in body
    assert "quietEnd" not in body


async def test_preference_is_owner_scoped(client: httpx.AsyncClient, auth, database) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    dana_saved = await client.put(
        "/v1/notification-preference",
        json={"digestHour": 9, "channels": "push"},
        headers=await auth(dana.id),
    )
    assert dana_saved.status_code == 200

    jonas_read = await client.get(
        "/v1/notification-preference", headers=await auth(jonas.id)
    )
    assert jonas_read.status_code == 404

    jonas_saved = await client.put(
        "/v1/notification-preference",
        json={"digestHour": 20, "channels": "email"},
        headers=await auth(jonas.id),
    )
    assert jonas_saved.status_code == 200
    assert jonas_saved.json()["userId"] == jonas.id

    dana_read = await client.get(
        "/v1/notification-preference", headers=await auth(dana.id)
    )
    assert dana_read.json()["id"] == dana_saved.json()["id"]
    assert dana_read.json()["digestHour"] == 9


async def test_quiet_hours_may_wrap_midnight(
    client: httpx.AsyncClient, auth, database
) -> None:
    dana = await create_user(database)

    response = await client.put(
        "/v1/notification-preference",
        json={
            "digestHour": 9,
            "channels": "push",
            "quietStart": "22:30",
            "quietEnd": "07:15",
        },
        headers=await auth(dana.id),
    )

    assert response.status_code == 200
    assert response.json()["quietStart"] == "22:30"


async def test_equal_quiet_bounds_are_saved_as_no_window(
    client: httpx.AsyncClient, auth, database
) -> None:
    dana = await create_user(database)

    response = await client.put(
        "/v1/notification-preference",
        json={
            "digestHour": 9,
            "channels": "push",
            "quietStart": "22:00",
            "quietEnd": "22:00",
        },
        headers=await auth(dana.id),
    )

    assert response.status_code == 200
    assert response.json()["quietStart"] == "22:00"
    assert response.json()["quietEnd"] == "22:00"


async def test_invalid_preference_values_are_rejected(
    client: httpx.AsyncClient, auth, database
) -> None:
    dana = await create_user(database)
    headers = await auth(dana.id)

    cases = [
        {"digestHour": 24, "channels": "push"},
        {"digestHour": -1, "channels": "push"},
        {"digestHour": 9, "channels": "sms"},
        {"digestHour": 9, "channels": "push", "quietStart": "22:00"},
        {"digestHour": 9, "channels": "push", "quietStart": "25:00", "quietEnd": "07:00"},
        {"digestHour": 9, "channels": "push", "quietStart": "22:00", "quietEnd": "7am"},
        {"digestHour": 9, "channels": "push", "unexpected": True},
    ]

    for payload in cases:
        response = await client.put(
            "/v1/notification-preference", json=payload, headers=headers
        )
        assert response.status_code == 422, payload


async def test_preference_requires_a_user_session(
    client: httpx.AsyncClient, auth, database
) -> None:
    await create_user(database)

    anonymous = await client.get("/v1/notification-preference")
    assert anonymous.status_code == 401

    staff = await create_user(database, display_name="Reviewer", role=UserRole.TRUST_SAFETY)
    forbidden = await client.get(
        "/v1/notification-preference", headers=await auth(staff.id, UserRole.TRUST_SAFETY)
    )
    assert forbidden.status_code == 403
