"""The deletion window governs address reuse (FEAT-001, FEAT-015, NFR-031).

A deletion request records when its 30-day removal window closes. The address is
refused while that time is in the future and may start a fresh account once it
passes; the owner projection carries the scheduled date for the pending-deletion
notice (C-001 revision 20, Screens 3 and 24).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.persistence.models.enums import UserStatus


def _attest(client) -> str:
    response = client.post("/v1/auth/age-attestations", json={"isAdult": True})
    assert response.status_code == 201
    return response.json()["attestationToken"]


def _register(client, *, email: str = "dana@example.com"):
    return client.post(
        "/v1/auth/registrations",
        json={
            "email": email,
            "attestationToken": _attest(client),
            "challengeId": "registration-challenge",
            "credential": {"id": "credential-1", "type": "public-key", "response": {}},
        },
    )


def _auth(harness, user) -> dict[str, str]:
    import asyncio

    return asyncio.run(harness.headers_for(user))


def _as_utc(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    assert parsed.tzinfo is not None
    return parsed.astimezone(UTC)


def test_deletion_records_the_removal_window_and_returns_it_to_the_owner(
    client, harness, problem
) -> None:
    user = harness.add_user()
    headers = _auth(harness, user)

    accepted = client.delete("/v1/users/me", headers=headers)

    assert accepted.status_code == 202
    payload = accepted.json()
    assert payload["id"] == user.id
    assert payload["status"] == "deleted"
    scheduled = _as_utc(payload["deletionScheduledFor"])
    window = scheduled - datetime.now(UTC)
    assert timedelta(days=29, hours=23) < window < timedelta(days=30, minutes=1)
    assert harness.users.rows[user.id].deletion_scheduled_for is not None
    problem(client.delete("/v1/users/me", headers=headers), 409)


def test_a_registration_inside_the_window_is_refused(client, harness, problem) -> None:
    harness.add_user(
        status=UserStatus.DELETED,
        deletion_scheduled_for=datetime.now(UTC) + timedelta(days=1),
    )

    response = _register(client)

    problem(response, 409, contains="deletion")
    assert len(harness.users.rows) == 1


def test_a_registration_after_the_window_removes_the_old_account(
    client, harness
) -> None:
    old = harness.add_user(
        status=UserStatus.DELETED,
        deletion_scheduled_for=datetime.now(UTC) - timedelta(minutes=1),
    )

    response = _register(client)

    assert response.status_code == 201
    payload = response.json()["user"]
    assert payload["id"] != old.id
    assert old.id not in harness.users.rows
    assert [row.email for row in harness.users.rows.values()] == ["dana@example.com"]
    assert payload["status"] == "active"
    assert "deletionScheduledFor" not in payload


def test_the_email_code_registration_follows_the_same_window(
    client, harness, problem
) -> None:
    harness.add_user(
        status=UserStatus.DELETED,
        deletion_scheduled_for=datetime.now(UTC) + timedelta(days=1),
    )
    client.post(
        "/v1/auth/email-codes",
        json={"email": "dana@example.com", "purpose": "registration"},
    )
    _kind, _email, code, _minutes = harness.emails.sent[-1]

    response = client.post(
        "/v1/auth/email-code-sessions",
        json={"email": "dana@example.com", "code": code},
    )

    problem(response, 409, contains="deletion")
    assert len(harness.users.rows) == 1
