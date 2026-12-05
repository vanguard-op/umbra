"""FEAT-001 age floor: the attestation that precedes an account (Screen 2)."""

from __future__ import annotations


def test_adult_statement_returns_a_token_and_expiry(client):
    response = client.post("/v1/auth/age-attestations", json={"isAdult": True})

    assert response.status_code == 201
    payload = response.json()
    assert payload["attestationToken"]
    assert payload["expiresAt"]


def test_under_eighteen_is_refused_without_creating_an_account(client, harness, problem):
    response = client.post("/v1/auth/age-attestations", json={"isAdult": False})

    payload = problem(response, 403, contains="18")
    assert "account" in payload["detail"].lower()
    assert harness.users.rows == {}


def test_age_attestation_rejects_unknown_fields(client, problem):
    response = client.post(
        "/v1/auth/age-attestations", json={"isAdult": True, "birthDate": "2000-01-01"}
    )

    problem(response, 422)
