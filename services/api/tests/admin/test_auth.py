"""Staff second-factor sign-in and the role-scoped session (C-002; NFR-013)."""

from __future__ import annotations

from uuid import uuid4

import httpx

from app.identity.tokens import RefreshTokenStore
from app.persistence.database import Database
from app.persistence.models.enums import UserRole, UserStatus
from tests.admin.conftest import FakeEmailSender
from tests.admin.helpers import create_user


async def test_active_staff_receives_a_code_and_a_role_scoped_session(
    database: Database,
    client: httpx.AsyncClient,
    emails: FakeEmailSender,
) -> None:
    staff = await create_user(
        database,
        display_name="Sam Okafor",
        email="sam@umbra.test",
        role=UserRole.TRUST_SAFETY,
    )

    challenge = await client.post(
        "/v1/admin/auth/challenges", json={"email": staff.email}
    )

    assert challenge.status_code == 202
    payload = challenge.json()
    assert set(payload) == {"challengeId", "expiresAt"}
    assert payload["challengeId"]
    assert payload["expiresAt"]
    assert len(emails.sent) == 1
    sent_email, code, minutes = emails.sent[0]
    assert sent_email == staff.email
    assert len(code) == 6
    assert minutes >= 1

    wrong = await client.post(
        "/v1/admin/auth/sessions",
        json={"challengeId": payload["challengeId"], "code": "000000"},
    )
    assert wrong.status_code == 401
    assert wrong.headers["content-type"].startswith("application/problem+json")
    assert wrong.json()["detail"] == "Access denied."

    session = await client.post(
        "/v1/admin/auth/sessions",
        json={"challengeId": payload["challengeId"], "code": code},
    )

    assert session.status_code == 201
    body = session.json()
    assert body["tokenType"] == "Bearer"
    assert body["expiresIn"] > 0
    assert body["accessToken"] and body["refreshToken"]
    assert body["user"]["id"] == staff.id
    assert body["user"]["role"] == "trust_safety"
    assert body["user"]["email"] == staff.email

    # A second-factor staff session reaches a case route; a missing case is 404,
    # never the 401/403 a missing session or role would produce.
    reachable = await client.get(
        f"/v1/admin/reports/{uuid4()}",
        headers={"Authorization": f"Bearer {body['accessToken']}"},
    )
    assert reachable.status_code == 404


async def test_unknown_and_non_staff_addresses_get_the_same_challenge(
    database: Database, client: httpx.AsyncClient, emails: FakeEmailSender
) -> None:
    await create_user(
        database,
        display_name="Dana Whitfield",
        email="dana@umbra.test",
        role=UserRole.USER,
    )

    unknown = await client.post(
        "/v1/admin/auth/challenges", json={"email": "nobody@umbra.test"}
    )
    owner = await client.post(
        "/v1/admin/auth/challenges", json={"email": "dana@umbra.test"}
    )

    assert unknown.status_code == owner.status_code == 202
    assert set(unknown.json()) == set(owner.json())
    assert emails.sent == []

    for challenge in (unknown, owner):
        denied = await client.post(
            "/v1/admin/auth/sessions",
            json={"challengeId": challenge.json()["challengeId"], "code": "123456"},
        )
        assert denied.status_code == 401
        assert denied.json()["detail"] == "Access denied."


async def test_suspended_staff_receives_no_code_and_cannot_sign_in(
    database: Database, client: httpx.AsyncClient, emails: FakeEmailSender
) -> None:
    staff = await create_user(
        database,
        display_name="Sam Okafor",
        email="sam@umbra.test",
        role=UserRole.TRUST_SAFETY,
        status=UserStatus.SUSPENDED,
    )

    challenge = await client.post(
        "/v1/admin/auth/challenges", json={"email": staff.email}
    )
    assert challenge.status_code == 202
    assert emails.sent == []

    denied = await client.post(
        "/v1/admin/auth/sessions",
        json={"challengeId": challenge.json()["challengeId"], "code": "123456"},
    )
    assert denied.status_code == 401
    assert denied.json()["detail"] == "Access denied."


async def test_mail_failure_is_a_typed_unavailable_problem(
    database: Database, client: httpx.AsyncClient, emails: FakeEmailSender
) -> None:
    staff = await create_user(
        database,
        display_name="Sam Okafor",
        email="sam@umbra.test",
        role=UserRole.SUPPORT,
    )
    emails.fail = True

    response = await client.post(
        "/v1/admin/auth/challenges", json={"email": staff.email}
    )

    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/problem+json")


async def test_refresh_rotates_and_rejects_an_owner_credential(
    database: Database,
    client: httpx.AsyncClient,
    fake_redis,
    settings,
    staff_session,
) -> None:
    await create_user(
        database,
        display_name="Sam Okafor",
        email="sam@umbra.test",
        role=UserRole.TRUST_SAFETY_LEAD,
    )
    issued = await staff_session("sam@umbra.test")
    refresh_token = issued["refreshToken"]

    refreshed = await client.post(
        "/v1/admin/auth/refresh", json={"refreshToken": refresh_token}
    )
    assert refreshed.status_code == 200
    body = refreshed.json()
    assert body["accessToken"]
    assert body["refreshToken"] != refresh_token
    assert body["user"]["role"] == "trust_safety_lead"

    replay = await client.post(
        "/v1/admin/auth/refresh", json={"refreshToken": refresh_token}
    )
    assert replay.status_code == 401

    # An owner refresh credential lives in the identity namespace and can never
    # be rotated into a staff session here.
    owner_tokens = RefreshTokenStore(fake_redis, settings.refresh_token_ttl_days)
    owner_token, _ = await owner_tokens.issue(user_id="owner-1", session_id="owner-session")
    rejected = await client.post(
        "/v1/admin/auth/refresh", json={"refreshToken": owner_token}
    )
    assert rejected.status_code == 401

    reachable = await client.get(
        f"/v1/admin/reports/{uuid4()}",
        headers={"Authorization": f"Bearer {body['accessToken']}"},
    )
    assert reachable.status_code == 404


async def test_refresh_re_checks_the_current_staff_role(
    database: Database, client: httpx.AsyncClient, staff_session
) -> None:
    staff = await create_user(
        database,
        display_name="Sam Okafor",
        email="sam@umbra.test",
        role=UserRole.TRUST_SAFETY,
    )
    issued = await staff_session("sam@umbra.test")

    async with database.session() as session:
        row = await session.get(type(staff), staff.id)
        assert row is not None
        row.role = UserRole.USER
        await session.commit()

    rejected = await client.post(
        "/v1/admin/auth/refresh", json={"refreshToken": issued["refreshToken"]}
    )
    assert rejected.status_code == 401
    assert rejected.json()["detail"] == "Access denied."


async def test_sign_out_revokes_the_access_and_refresh_credentials(
    database: Database, client: httpx.AsyncClient, staff_session
) -> None:
    await create_user(
        database,
        display_name="Sam Okafor",
        email="sam@umbra.test",
        role=UserRole.SUPPORT,
    )
    issued = await staff_session("sam@umbra.test")
    headers = {"Authorization": f"Bearer {issued['accessToken']}"}

    signed_out = await client.post("/v1/admin/auth/sign-out", headers=headers)
    assert signed_out.status_code == 204

    revoked = await client.get(f"/v1/admin/reports/{uuid4()}", headers=headers)
    assert revoked.status_code == 401

    refreshed = await client.post(
        "/v1/admin/auth/refresh", json={"refreshToken": issued["refreshToken"]}
    )
    assert refreshed.status_code == 401
