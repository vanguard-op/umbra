"""The pending account state (FEAT-001, Screen 2).

An account whose adult attestation has not been recorded may sign in, read and
edit its profile, and complete Age Attestation. It may not reach contact,
messaging, consent, connections, or a delegated action; another module applies
the identity gate to those routes.
"""

from __future__ import annotations

import asyncio

import pytest

from app.errors import ProblemException
from app.persistence.models.enums import UserStatus


def _auth(harness, user) -> dict[str, str]:
    return asyncio.run(harness.headers_for(user))


def test_pending_account_signs_in_and_reads_its_profile(client, harness):
    user = harness.add_user(pending=True)
    harness.passkeys.assertion_user_id = user.id

    session = client.post(
        "/v1/auth/sessions",
        json={"challengeId": "sign-in-challenge", "credential": {}},
    )

    assert session.status_code == 201
    assert session.json()["user"]["status"] == "pending"
    me = client.get("/v1/users/me", headers=_auth(harness, user))
    assert me.status_code == 200
    assert me.json()["status"] == "pending"
    assert "ageAttestedAt" not in me.json()


def test_pending_account_edits_its_profile(client, harness):
    user = harness.add_user(pending=True)

    response = client.patch(
        "/v1/users/me",
        headers=_auth(harness, user),
        json={"displayName": "Dana W."},
    )

    assert response.status_code == 200
    assert response.json()["displayName"] == "Dana W."
    assert response.json()["status"] == "pending"


def test_recording_the_attestation_moves_the_account_to_active(client, harness):
    user = harness.add_user(pending=True)
    headers = _auth(harness, user)

    response = client.post(
        "/v1/auth/age-attestations", json={"isAdult": True}, headers=headers
    )

    assert response.status_code == 201
    assert response.json()["attestationToken"]
    me = client.get("/v1/users/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["status"] == "active"
    assert me.json()["ageAttestedAt"]
    attested = [event for event in harness.analytics.events if event[0] == "EVT-002"]
    assert attested
    assert attested[-1][1]["status"] == "active"


def test_an_under_eighteen_statement_leaves_the_account_pending(client, harness, problem):
    user = harness.add_user(pending=True)

    response = client.post(
        "/v1/auth/age-attestations",
        json={"isAdult": False},
        headers=_auth(harness, user),
    )

    problem(response, 403, contains="18")
    assert user.status is UserStatus.PENDING
    assert user.age_attested_at is None


def test_an_invalid_bearer_token_is_not_ignored(client, problem):
    response = client.post(
        "/v1/auth/age-attestations",
        json={"isAdult": True},
        headers={"Authorization": "Bearer not-a-session"},
    )

    problem(response, 401)


def test_attesting_an_active_account_is_a_no_op(client, harness):
    user = harness.add_user()
    original = user.age_attested_at

    response = client.post(
        "/v1/auth/age-attestations",
        json={"isAdult": True},
        headers=_auth(harness, user),
    )

    assert response.status_code == 201
    assert user.status is UserStatus.ACTIVE
    assert user.age_attested_at == original


def test_the_active_account_gate_refuses_a_pending_account(harness):
    user = harness.add_user(pending=True)

    with pytest.raises(ProblemException) as refused:
        asyncio.run(harness.service.ensure_active(user_id=user.id))

    assert refused.value.status == 403
    assert "18" in refused.value.detail
