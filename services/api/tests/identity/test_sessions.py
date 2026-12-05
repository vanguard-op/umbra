"""Passkey sign-in and the bearer session lifecycle (NFR-019, Screen 1)."""

from __future__ import annotations

import asyncio


def test_sign_in_options_do_not_reveal_an_account(client):
    response = client.post(
        "/v1/auth/sign-in-options", json={"email": "nobody@example.com"}
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["publicKey"]["allowCredentials"] == []
    assert payload["challengeId"] == "sign-in-challenge"


def test_passkey_assertion_returns_a_session(client, harness):
    user = harness.add_user()
    harness.passkeys.assertion_user_id = user.id

    response = client.post(
        "/v1/auth/sessions",
        json={"challengeId": "sign-in-challenge", "credential": {"id": "credential-1"}},
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["user"]["id"] == user.id
    assert payload["expiresIn"] == 1800


def test_rejected_assertion_returns_unauthorized(client, harness, problem):
    harness.passkeys.assertion_error = "The credential signature is not valid."

    response = client.post(
        "/v1/auth/sessions",
        json={"challengeId": "sign-in-challenge", "credential": {"id": "credential-1"}},
    )

    problem(response, 401)


def test_refresh_rotates_the_credential(client, harness, problem):
    user = harness.add_user()
    harness.passkeys.assertion_user_id = user.id
    first = client.post(
        "/v1/auth/sessions",
        json={"challengeId": "sign-in-challenge", "credential": {"id": "credential-1"}},
    ).json()

    refreshed = client.post(
        "/v1/auth/refresh", json={"refreshToken": first["refreshToken"]}
    )

    assert refreshed.status_code == 200
    second = refreshed.json()
    assert second["refreshToken"] != first["refreshToken"]
    assert second["user"]["id"] == user.id

    replay = client.post(
        "/v1/auth/refresh", json={"refreshToken": first["refreshToken"]}
    )
    problem(replay, 401)


def test_refresh_rejects_an_unknown_token(client, problem):
    response = client.post("/v1/auth/refresh", json={"refreshToken": "not-a-token"})

    problem(response, 401)


def test_sign_out_revokes_the_access_and_refresh_credentials(client, harness, problem):
    user = harness.add_user()
    issued = asyncio.run(_issue(harness, user))
    headers = {"Authorization": f"Bearer {issued['accessToken']}"}

    signed_out = client.post("/v1/auth/sign-out", headers=headers)

    assert signed_out.status_code == 204
    problem(client.get("/v1/users/me", headers=headers), 401)
    problem(
        client.post(
            "/v1/auth/refresh", json={"refreshToken": issued["refreshToken"]}
        ),
        401,
    )


def test_sign_out_requires_a_session(client, problem):
    problem(client.post("/v1/auth/sign-out"), 401)


async def _issue(harness, user) -> dict:
    token, principal = await harness.sessions.create(user_id=user.id, role=user.role)
    refresh, _ = await harness.refresh_tokens.issue(
        user_id=user.id, session_id=principal.sessionId
    )
    return {"accessToken": token, "refreshToken": refresh}
