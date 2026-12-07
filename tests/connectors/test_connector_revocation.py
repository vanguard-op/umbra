"""C-006 grant revocation and lifecycle webhook acceptance (NFR-035, FEAT-006).

One revocation path serves an owner revoke and a provider-reported revocation:
the grant becomes unusable first, then the vault secret is deleted. A repeated
revoke or a repeated provider notification changes nothing, and every later
execution fails closed before a provider call.
"""

from __future__ import annotations

import pytest
from connector_harness import (
    execution_payload,
    google_oidc_token,
    google_webhook_body,
    microsoft_webhook_body,
    redis_get,
    state_digest,
    utc_now_iso,
)

pytestmark = pytest.mark.connector_acceptance

CONNECTIONS = "/internal/v1/connections"
EXECUTIONS = "/internal/v1/executions"
WEBHOOKS = "/internal/v1/provider-webhooks"


def webhook_payload(raw_body: bytes, signature: str | None = None) -> dict:
    return {
        "rawBody": raw_body.decode("utf-8"),
        "signature": signature,
        "contentType": "application/json",
        "receivedAt": utc_now_iso(),
    }


def test_owner_revocation_marks_the_grant_and_deletes_the_vault_secret(stack, owners):
    owner_id = owners.new()
    connection = stack.connect(owner_id)
    row = stack.connection_row(connection["id"])
    assert row is not None
    reference = row["token_ref"]
    assert reference

    response = stack.client.delete(f"{CONNECTIONS}/{connection['id']}")

    assert response.status_code == 204
    assert response.content == b""
    revoked = stack.connection_row(connection["id"])
    assert revoked["status"] == "revoked"
    assert revoked["revoked_at"] is not None
    assert revoked["token_ref"] is None
    assert reference in stack.vault.deleted
    assert reference not in stack.vault.secrets

    read = stack.client.get(f"{CONNECTIONS}/{connection['id']}")
    assert read.status_code == 200
    assert read.json()["status"] == "revoked"
    assert read.json()["revokedAt"]
    assert "tokenRef" not in read.json()

    before = stack.providers.call_count()
    execution = stack.client.post(
        EXECUTIONS, json=execution_payload(connection, owner_id, "after-revoke")
    )
    assert execution.status_code == 409
    assert execution.json()["code"] == "grant_revoked"
    assert stack.providers.call_count() == before


def test_owner_revocation_is_idempotent(stack, owners):
    owner_id = owners.new()
    connection = stack.connect(owner_id)

    first = stack.client.delete(f"{CONNECTIONS}/{connection['id']}")
    assert first.status_code == 204
    after_first = stack.connection_row(connection["id"])
    deletions = stack.vault.delete_calls

    second = stack.client.delete(f"{CONNECTIONS}/{connection['id']}")

    assert second.status_code == 204
    assert stack.vault.delete_calls == deletions
    assert stack.connection_row(connection["id"]) == after_first


def test_provider_reported_revocation_takes_the_owner_revocation_path(stack, owners):
    owner_id = owners.new()
    connection = stack.connect(owner_id)
    row = stack.connection_row(connection["id"])
    reference = row["token_ref"]
    raw_body = google_webhook_body(
        kind="grant_revoked", connection_id=connection["id"], reason="user_revoked"
    )
    token = google_oidc_token(stack.providers.keys)

    response = stack.client.post(
        f"{WEBHOOKS}/google",
        json=webhook_payload(raw_body, f"Bearer {token}"),
    )

    assert response.status_code == 200, response.text
    ack = response.json()
    assert ack["accepted"] is True
    assert ack["duplicate"] is False
    assert ack["event"]["kind"] == "grant_revoked"
    assert ack["event"]["provider"] == "google"
    assert ack["event"]["connectionId"] == connection["id"]

    updated = stack.connection_row(connection["id"])
    assert updated["status"] == "error"
    assert updated["token_ref"] is None
    assert updated["revoked_at"] is None
    assert reference in stack.vault.deleted
    assert reference not in stack.vault.secrets

    before = stack.providers.call_count()
    execution = stack.client.post(
        EXECUTIONS, json=execution_payload(connection, owner_id, "after-provider-revoke")
    )
    assert execution.status_code == 409
    assert execution.json()["code"] == "connection_inactive"
    assert stack.providers.call_count() == before


def test_repeated_provider_webhook_changes_nothing(stack, owners):
    owner_id = owners.new()
    connection = stack.connect(owner_id, "microsoft")
    row = stack.connection_row(connection["id"])
    reference = row["token_ref"]
    raw_body = microsoft_webhook_body(connection_id=connection["id"])
    payload = webhook_payload(raw_body)

    first = stack.client.post(f"{WEBHOOKS}/microsoft", json=payload)

    assert first.status_code == 200, first.text
    assert first.json()["accepted"] is True
    assert first.json()["duplicate"] is False
    applied = stack.connection_row(connection["id"])
    deletions = stack.vault.delete_calls
    assert applied["status"] == "error"
    assert applied["token_ref"] is None

    second = stack.client.post(f"{WEBHOOKS}/microsoft", json=payload)

    assert second.status_code == 200, second.text
    assert second.json()["accepted"] is True
    assert second.json()["duplicate"] is True
    assert stack.connection_row(connection["id"]) == applied
    assert stack.vault.delete_calls == deletions == 1
    assert reference in stack.vault.deleted

    key = f"connector:webhook:seen:microsoft:{state_digest('microsoft', raw_body)}"
    assert redis_get(key) == "1"


def test_a_repeated_google_webhook_changes_nothing(stack, owners):
    """The OIDC path dedupes on the provider event, not the presented token."""
    owner_id = owners.new()
    connection = stack.connect(owner_id)
    raw_body = google_webhook_body(
        kind="grant_revoked", connection_id=connection["id"]
    )

    first = stack.client.post(
        f"{WEBHOOKS}/google",
        json=webhook_payload(raw_body, f"Bearer {google_oidc_token(stack.providers.keys)}"),
    )

    assert first.status_code == 200, first.text
    assert first.json()["accepted"] is True
    assert first.json()["duplicate"] is False
    applied = stack.connection_row(connection["id"])
    deletions = stack.vault.delete_calls
    assert applied["status"] == "error"
    assert applied["token_ref"] is None
    assert deletions == 1

    # A fresh OIDC token authenticates the relay but is not a new provider
    # event, so the repeated notification changes nothing.
    second = stack.client.post(
        f"{WEBHOOKS}/google",
        json=webhook_payload(raw_body, f"Bearer {google_oidc_token(stack.providers.keys)}"),
    )

    assert second.status_code == 200, second.text
    assert second.json()["accepted"] is True
    assert second.json()["duplicate"] is True
    assert stack.connection_row(connection["id"]) == applied
    assert stack.vault.delete_calls == deletions == 1
    key = f"connector:webhook:seen:google:{state_digest('google', raw_body)}"
    assert redis_get(key) == "1"


def test_an_unverified_webhook_changes_nothing(stack, owners):
    owner_id = owners.new()
    connection = stack.connect(owner_id)
    row = stack.connection_row(connection["id"])
    raw_body = google_webhook_body(
        kind="grant_revoked", connection_id=connection["id"]
    )
    wrong_audience = google_oidc_token(
        stack.providers.keys, audience="https://someone-else.example/hook"
    )

    response = stack.client.post(
        f"{WEBHOOKS}/google",
        json=webhook_payload(raw_body, f"Bearer {wrong_audience}"),
    )

    assert response.status_code == 401
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["code"] == "invalid_signature"
    assert stack.connection_row(connection["id"]) == row
    assert stack.vault.delete_calls == 0

    microsoft = stack.connect(owner_id, "microsoft")
    microsoft_row = stack.connection_row(microsoft["id"])
    forged = microsoft_webhook_body(
        connection_id=microsoft["id"], client_state="not-the-subscription-secret"
    )

    rejected = stack.client.post(f"{WEBHOOKS}/microsoft", json=webhook_payload(forged))

    assert rejected.status_code == 401
    assert rejected.json()["code"] == "invalid_signature"
    assert stack.connection_row(microsoft["id"]) == microsoft_row
    assert stack.vault.delete_calls == 0
