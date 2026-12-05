"""FEAT-001 account creation with a passkey (Screen 3) and the account defaults."""

from __future__ import annotations

from app.persistence.models.enums import ShadowStatus, ShadowTone


def _attest(client) -> str:
    response = client.post("/v1/auth/age-attestations", json={"isAdult": True})
    assert response.status_code == 201
    return response.json()["attestationToken"]


def _register(
    client,
    *,
    email: str = "dana@example.com",
    token: str | None = None,
    time_zone: str | None = None,
    attest: bool = True,
):
    body = {
        "email": email,
        "challengeId": "registration-challenge",
        "credential": {"id": "credential-1", "type": "public-key", "response": {}},
    }
    if attest:
        # C-001 revision 4: the token is optional; without it the account is pending.
        body["attestationToken"] = token or _attest(client)
    if time_zone is not None:
        body["timeZone"] = time_zone
    return client.post("/v1/auth/registrations", json=body)


def test_registration_options_return_a_creation_challenge(client):
    response = client.post(
        "/v1/auth/registration-options", json={"email": "dana@example.com"}
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["challengeId"] == "registration-challenge"
    assert payload["publicKey"]["rp"]["id"] == "localhost"
    assert payload["expiresAt"]


def test_registration_creates_account_shadow_policy_and_session(client, harness):
    response = _register(client)

    assert response.status_code == 201
    payload = response.json()
    assert payload["tokenType"] == "Bearer"
    assert payload["expiresIn"] == 1800
    assert payload["accessToken"] and payload["refreshToken"]

    user = payload["user"]
    assert user["email"] == "dana@example.com"
    assert user["role"] == "user"
    assert user["status"] == "active"
    assert user["locale"] == "en-US"
    assert user["timeZone"] == "Etc/UTC"
    assert user["ageAttestedAt"]
    assert "photoUrl" not in user

    assert [row.email for row in harness.users.rows.values()] == ["dana@example.com"]
    shadow = next(iter(harness.shadows.rows.values()))
    assert shadow.status is ShadowStatus.ACTIVE
    assert shadow.tone is ShadowTone.PLAIN
    assert shadow.name == "Your shadow"

    seeded = [rule for rule in harness.policies.rules if rule.user_id == user["id"]]
    assert len(seeded) == 4
    decisions = {rule.action_category.value: rule.decision.value for rule in seeded}
    assert decisions == {
        "messaging": "allow",
        "scheduling": "allow",
        "purchases": "ask",
        "data_sharing": "block",
    }
    purchases = next(
        rule for rule in seeded if rule.action_category.value == "purchases"
    )
    assert purchases.approval_window_minutes == 1440
    assert all(rule.scope_type.value == "global" for rule in seeded)

    assert harness.passkeys.registered
    assert harness.analytics.events[0][0] == "EVT-001"
    assert harness.analytics.events[1][0] == "EVT-002"
    assert harness.analytics.events[2][0] == "EVT-003"
    assert harness.analytics.events[2][1]["tone"] == "plain"


def test_registered_session_reads_the_owner(client, harness):
    payload = _register(client).json()
    headers = {"Authorization": f"Bearer {payload['accessToken']}"}

    me = client.get("/v1/users/me", headers=headers)

    assert me.status_code == 200
    assert me.json()["id"] == payload["user"]["id"]


def test_registration_stores_the_device_time_zone(client, harness):
    """FEAT-001: the session user carries the zone the device reported."""
    payload = _register(client, time_zone="America/New_York").json()

    assert payload["user"]["timeZone"] == "America/New_York"
    assert [row.time_zone for row in harness.users.rows.values()] == [
        "America/New_York"
    ]
    headers = {"Authorization": f"Bearer {payload['accessToken']}"}
    assert client.get("/v1/users/me", headers=headers).json()["timeZone"] == (
        "America/New_York"
    )


def test_registration_rejects_an_unknown_time_zone(client, harness, problem):
    response = _register(client, time_zone="Atlantis/Lost")

    problem(response, 422)
    assert harness.users.rows == {}


def test_registration_without_an_attestation_creates_a_pending_account(
    client, harness
):
    """C-001 revision 4, FEAT-001 path C: no token holds the account pending."""
    response = _register(client, attest=False)

    assert response.status_code == 201
    payload = response.json()
    user = payload["user"]
    assert user["status"] == "pending"
    assert "ageAttestedAt" not in user
    assert user["email"] == "dana@example.com"
    assert harness.passkeys.registered
    assert next(iter(harness.shadows.rows.values())).status is ShadowStatus.ACTIVE
    # The pending account has not attested, so EVT-002 has not fired.
    assert [event[0] for event in harness.analytics.events] == [
        "EVT-001",
        "EVT-003",
    ]


def test_the_pending_account_completes_its_attestation_in_the_same_session(
    client, harness
):
    payload = _register(client, attest=False).json()
    headers = {"Authorization": f"Bearer {payload['accessToken']}"}

    attested = client.post(
        "/v1/auth/age-attestations", json={"isAdult": True}, headers=headers
    )

    assert attested.status_code == 201
    me = client.get("/v1/users/me", headers=headers).json()
    assert me["status"] == "active"
    assert me["ageAttestedAt"]
    assert [event[0] for event in harness.analytics.events].count("EVT-002") == 1


def test_duplicate_email_resumes_sign_in_instead_of_creating(client, harness, problem):
    _register(client)

    response = _register(client)

    problem(response, 409, contains="sign in")
    assert len(harness.users.rows) == 1


def test_missing_or_expired_attestation_is_rejected(client, problem):
    response = client.post(
        "/v1/auth/registrations",
        json={
            "email": "dana@example.com",
            "attestationToken": "not-a-real-token",
            "challengeId": "registration-challenge",
            "credential": {"id": "credential-1"},
        },
    )

    problem(response, 400, contains="attestation")


def test_rejected_passkey_does_not_create_an_account(client, harness, problem):
    harness.passkeys.registration_error = "The credential signature is not valid."

    response = _register(client)

    problem(response, 400, contains="signature")
    assert harness.users.rows == {}


def test_duplicate_email_race_maps_to_conflict(client, harness, problem):
    harness.users.conflict_on_add = True

    response = _register(client)

    problem(response, 409)


def test_registration_requires_every_declared_field(client, problem):
    response = client.post("/v1/auth/registrations", json={"email": "dana@example.com"})

    problem(response, 422)


def test_underage_refusal_is_not_bypassed_by_registration(client, problem):
    response = client.post("/v1/auth/age-attestations", json={"isAdult": False})
    problem(response, 403)
    assert client.get("/v1/users/me").status_code == 401
