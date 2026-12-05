"""The owner profile: read, edit, and account deletion (Screens 4 and 18)."""

from __future__ import annotations

import asyncio

from app.identity.passkeys import StoredCredential
from app.persistence.models.enums import UserRole, UserStatus


def _auth(harness, user) -> dict[str, str]:
    return asyncio.run(harness.headers_for(user))


def test_get_me_returns_the_contract_projection(client, harness):
    user = harness.add_user(photo_url="users/dana/photo/one.png")

    response = client.get("/v1/users/me", headers=_auth(harness, user))

    assert response.status_code == 200
    payload = response.json()
    assert payload == {
        "id": user.id,
        "displayName": "Dana Whitfield",
        "email": "dana@example.com",
        "photoUrl": "/v1/users/me/photo",
        "locale": "en-US",
        "timeZone": "Etc/UTC",
        "role": "user",
        "ageAttestedAt": payload["ageAttestedAt"],
        "status": "active",
        "createdAt": payload["createdAt"],
    }


def test_me_requires_a_session(client, problem):
    problem(client.get("/v1/users/me"), 401)


def test_a_staff_role_uses_the_admin_surface(client, harness, problem):
    staff = harness.add_user(role=UserRole.TRUST_SAFETY)

    problem(client.get("/v1/users/me", headers=_auth(harness, staff)), 403)


def test_update_changes_name_and_locale_and_emits_profile_completed(client, harness):
    user = harness.add_user()

    response = client.patch(
        "/v1/users/me",
        headers=_auth(harness, user),
        json={"displayName": "Dana W.", "locale": "en-GB"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["displayName"] == "Dana W."
    assert payload["locale"] == "en-GB"
    completed = [event for event in harness.analytics.events if event[0] == "EVT-004"]
    assert completed
    assert completed[0][1]["locale"] == "en-GB"


def test_update_accepts_one_field(client, harness):
    user = harness.add_user()

    response = client.patch(
        "/v1/users/me", headers=_auth(harness, user), json={"displayName": "Dana"}
    )

    assert response.status_code == 200
    assert response.json()["locale"] == "en-US"


def test_update_records_the_time_zone_alone(client, harness):
    """FEAT-005, FEAT-012: Settings can change the zone without other edits."""
    user = harness.add_user()

    response = client.patch(
        "/v1/users/me",
        headers=_auth(harness, user),
        json={"timeZone": "Europe/Berlin"},
    )

    assert response.status_code == 200
    assert response.json()["timeZone"] == "Europe/Berlin"
    assert harness.users.rows[user.id].time_zone == "Europe/Berlin"


def test_every_valid_iana_time_zone_is_accepted(client, harness):
    user = harness.add_user()
    headers = _auth(harness, user)

    for zone in ("Etc/UTC", "America/Argentina/Buenos_Aires", "Etc/GMT+5"):
        response = client.patch(
            "/v1/users/me", headers=headers, json={"timeZone": zone}
        )
        assert response.status_code == 200, response.text
        assert response.json()["timeZone"] == zone


def test_unknown_time_zone_is_rejected(client, harness, problem):
    """A syntactically valid key the IANA database does not resolve is a 422."""
    user = harness.add_user()

    response = client.patch(
        "/v1/users/me",
        headers=_auth(harness, user),
        json={"timeZone": "Mars/Olympus"},
    )

    problem(response, 422)
    assert harness.users.rows[user.id].time_zone == "Etc/UTC"


def test_malformed_time_zone_is_rejected(client, harness, problem):
    user = harness.add_user()

    response = client.patch(
        "/v1/users/me",
        headers=_auth(harness, user),
        json={"timeZone": "../../etc/passwd"},
    )

    problem(response, 422)


def test_empty_update_is_rejected(client, harness, problem):
    user = harness.add_user()

    problem(
        client.patch("/v1/users/me", headers=_auth(harness, user), json={}), 422
    )


def test_display_name_over_eighty_characters_is_rejected(client, harness, problem):
    user = harness.add_user()

    response = client.patch(
        "/v1/users/me",
        headers=_auth(harness, user),
        json={"displayName": "x" * 81},
    )

    problem(response, 422)


def test_email_is_server_owned(client, harness, problem):
    user = harness.add_user()

    response = client.patch(
        "/v1/users/me",
        headers=_auth(harness, user),
        json={"email": "other@example.com"},
    )

    problem(response, 422)


def test_deletion_request_moves_the_account_out_of_use(client, harness, problem):
    user = harness.add_user()
    headers = _auth(harness, user)

    accepted = client.delete("/v1/users/me", headers=headers)

    assert accepted.status_code == 202
    assert harness.users.rows[user.id].status is UserStatus.DELETED
    problem(client.get("/v1/users/me", headers=headers), 403)
    problem(client.delete("/v1/users/me", headers=headers), 409)


def test_deletion_revokes_every_refresh_credential(client, harness, problem):
    user = harness.add_user()

    async def issue():
        token, principal = await harness.sessions.create(user_id=user.id, role=user.role)
        refresh, _ = await harness.refresh_tokens.issue(
            user_id=user.id, session_id=principal.sessionId
        )
        return token, refresh

    access, refresh = asyncio.run(issue())
    accepted = client.delete(
        "/v1/users/me", headers={"Authorization": f"Bearer {access}"}
    )
    assert accepted.status_code == 202

    problem(client.post("/v1/auth/refresh", json={"refreshToken": refresh}), 401)


def test_deletion_removes_every_registered_passkey(client, harness):
    user = harness.add_user()
    asyncio.run(
        harness.passkey_store.save(
            StoredCredential(
                credential_id="credential-1",
                user_id=user.id,
                public_key=b"cose-key",
                sign_count=2,
                transports=("internal",),
            )
        )
    )

    accepted = client.delete("/v1/users/me", headers=_auth(harness, user))

    assert accepted.status_code == 202
    assert harness.passkey_store.rows == {}
    assert harness.passkey_store.deleted_for_user == [user.id]


def test_suspended_account_is_blocked(client, harness, problem):
    user = harness.add_user(status=UserStatus.SUSPENDED)

    problem(client.get("/v1/users/me", headers=_auth(harness, user)), 403)


def test_stale_session_is_rejected(client, harness, problem):
    user = harness.add_user()
    headers = _auth(harness, user)
    del harness.users.rows[user.id]

    problem(client.get("/v1/users/me", headers=headers), 401)
