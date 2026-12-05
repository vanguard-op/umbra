"""FEAT-001 one-time email code fallback (Flow 1 alternate path B, Screen 3)."""

from __future__ import annotations


def _send(client, *, email: str = "dana@example.com", purpose: str = "sign_in"):
    return client.post(
        "/v1/auth/email-codes", json={"email": email, "purpose": purpose}
    )


def _code(harness, *, email: str = "dana@example.com") -> str:
    _kind, sent_to, code, minutes = harness.emails.sent[-1]
    assert sent_to == email
    assert minutes == 10
    return code


def test_code_request_is_always_accepted_without_revealing_an_account(client, harness):
    response = _send(client, email="nobody@example.com")

    assert response.status_code == 202
    assert response.content == b""
    assert harness.emails.sent


def test_sign_in_code_returns_a_session_for_an_existing_account(client, harness):
    user = harness.add_user()
    _send(client)

    response = client.post(
        "/v1/auth/email-code-sessions",
        json={"email": "dana@example.com", "code": _code(harness)},
    )

    assert response.status_code == 201
    assert response.json()["user"]["id"] == user.id


def test_registration_code_creates_the_account_with_an_attestation(client, harness):
    attestation = client.post(
        "/v1/auth/age-attestations", json={"isAdult": True}
    ).json()["attestationToken"]
    _send(client, email="new@example.com", purpose="registration")

    response = client.post(
        "/v1/auth/email-code-sessions",
        json={
            "email": "new@example.com",
            "code": _code(harness, email="new@example.com"),
            "attestationToken": attestation,
        },
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["user"]["email"] == "new@example.com"
    assert [rule for rule in harness.policies.rules if rule.user_id == payload["user"]["id"]]
    assert [event[0] for event in harness.analytics.events] == [
        "EVT-001",
        "EVT-002",
        "EVT-003",
    ]


def test_registration_code_without_attestation_creates_a_pending_account(
    client, harness
):
    """C-001 revision 4: the email-code path takes the same pending fallback."""
    _send(client, email="new@example.com", purpose="registration")

    response = client.post(
        "/v1/auth/email-code-sessions",
        json={
            "email": "new@example.com",
            "code": _code(harness, email="new@example.com"),
        },
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["user"]["email"] == "new@example.com"
    assert payload["user"]["status"] == "pending"
    assert "ageAttestedAt" not in payload["user"]
    assert [rule for rule in harness.policies.rules if rule.user_id == payload["user"]["id"]]
    assert [event[0] for event in harness.analytics.events] == [
        "EVT-001",
        "EVT-003",
    ]


def test_registration_code_for_an_existing_address_resumes_sign_in(
    client, harness, problem
):
    harness.add_user()
    _send(client, purpose="registration")

    response = client.post(
        "/v1/auth/email-code-sessions",
        json={"email": "dana@example.com", "code": _code(harness)},
    )

    problem(response, 409, contains="sign in")


def test_sign_in_code_for_an_unknown_address_is_rejected(client, harness, problem):
    _send(client, email="nobody@example.com")

    response = client.post(
        "/v1/auth/email-code-sessions",
        json={
            "email": "nobody@example.com",
            "code": _code(harness, email="nobody@example.com"),
        },
    )

    problem(response, 401)


def test_a_code_is_single_use(client, harness, problem):
    harness.add_user()
    _send(client)
    code = _code(harness)

    first = client.post(
        "/v1/auth/email-code-sessions",
        json={"email": "dana@example.com", "code": code},
    )
    second = client.post(
        "/v1/auth/email-code-sessions",
        json={"email": "dana@example.com", "code": code},
    )

    assert first.status_code == 201
    problem(second, 401)


def test_six_wrong_guesses_invalidate_the_code(client, harness, problem):
    harness.add_user()
    _send(client)
    code = _code(harness)

    for _ in range(5):
        wrong = "000000" if code != "000000" else "111111"
        response = client.post(
            "/v1/auth/email-code-sessions",
            json={"email": "dana@example.com", "code": wrong},
        )
        problem(response, 401)

    response = client.post(
        "/v1/auth/email-code-sessions",
        json={"email": "dana@example.com", "code": code},
    )
    problem(response, 401)


def test_delivery_failure_is_reported_as_unavailable(client, harness, problem):
    harness.emails.fail = True

    response = _send(client)

    problem(response, 503)


def test_purpose_is_required_and_declared(client, problem):
    response = client.post("/v1/auth/email-codes", json={"email": "dana@example.com"})

    problem(response, 422)
