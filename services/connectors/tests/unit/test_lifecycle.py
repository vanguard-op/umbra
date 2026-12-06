"""Provider lifecycle webhook verification and replay handling (C-006)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from conftest import connection_record, webhook_body, webhook_token

from app.problems import ProblemError


async def test_unsigned_notification_is_rejected(harness):
    with pytest.raises(ProblemError) as error:
        await harness.webhooks.receive(
            provider="google",
            raw_body=b'{"kind":"grant_revoked"}',
            signature=None,
            received_at=datetime.now(UTC),
        )

    assert error.value.status == 401
    assert error.value.code == "invalid_signature"


async def test_a_provider_revocation_marks_the_grant_errored(harness):
    record = connection_record()
    harness.connections.records[record.id] = record
    raw = webhook_body({"kind": "grant_revoked", "connectionId": record.id})
    signature = webhook_token("google")

    ack = await harness.webhooks.receive(
        provider="google",
        raw_body=raw,
        signature=signature,
        received_at=datetime.now(UTC),
    )

    assert ack.accepted is True
    assert ack.duplicate is False
    updated = await harness.connections.get(record.id)
    assert updated is not None
    # A provider revocation keeps the record in the reconnect state; only an
    # owner revocation is final (NFR-035).
    assert updated.status == "error"
    assert updated.revoked_at is None
    assert updated.token_ref is None
    assert harness.vault.deleted == ["vault-ref-1"]


async def test_a_repeated_notification_is_a_no_op(harness):
    record = connection_record()
    harness.connections.records[record.id] = record
    raw = webhook_body({"kind": "grant_revoked", "connectionId": record.id})
    signature = webhook_token("google")

    first = await harness.webhooks.receive(
        provider="google",
        raw_body=raw,
        signature=signature,
        received_at=datetime.now(UTC),
    )
    second = await harness.webhooks.receive(
        provider="google",
        raw_body=raw,
        signature=signature,
        received_at=datetime.now(UTC),
    )

    assert first.duplicate is False
    assert second.duplicate is True
    assert len(harness.vault.deleted) == 1


async def test_unknown_provider_is_a_typed_problem(harness):
    with pytest.raises(ProblemError) as error:
        await harness.webhooks.receive(
            provider="stripe",
            raw_body=b"{}",
            signature="sig",
            received_at=datetime.now(UTC),
        )

    assert error.value.status == 422


async def test_a_provider_invalidation_marks_the_grant_errored(harness):
    record = connection_record()
    harness.connections.records[record.id] = record
    raw = webhook_body({"kind": "payment_method_expired", "connectionId": record.id})

    ack = await harness.webhooks.receive(
        provider="google",
        raw_body=raw,
        signature=webhook_token("google"),
        received_at=datetime.now(UTC),
    )

    assert ack.accepted is True
    updated = await harness.connections.get(record.id)
    assert updated is not None
    assert updated.status == "error"
    assert updated.revoked_at is None
    assert updated.token_ref is None
    assert harness.vault.deleted == ["vault-ref-1"]


async def test_provider_revocation_takes_the_same_path_as_owner_revocation(harness):
    notified = connection_record(identifier="connection-notified")
    revoked = connection_record(identifier="connection-owner")
    harness.connections.records[notified.id] = notified
    harness.connections.records[revoked.id] = revoked

    await harness.webhooks.receive(
        provider="google",
        raw_body=webhook_body({"kind": "grant_revoked", "connectionId": notified.id}),
        signature=webhook_token("google"),
        received_at=datetime.now(UTC),
    )
    await harness.revocation.revoke(revoked.id, reason="owner_revoked")

    by_notification = await harness.connections.get(notified.id)
    by_owner = await harness.connections.get(revoked.id)
    assert by_notification is not None and by_owner is not None
    assert by_notification.status == "error"
    assert by_owner.status == "revoked"
    assert by_notification.token_ref is by_owner.token_ref is None
    assert by_notification.revoked_at is None
    assert by_owner.revoked_at is not None
    assert harness.vault.deleted == ["vault-ref-1", "vault-ref-1"]


async def test_an_unparseable_notification_is_a_typed_problem(harness):
    with pytest.raises(ProblemError) as error:
        await harness.webhooks.receive(
            provider="google",
            raw_body=b"not-json",
            signature=webhook_token("google"),
            received_at=datetime.now(UTC),
        )

    assert error.value.status == 400
    assert error.value.code == "malformed_request"


async def test_a_revocation_for_an_unknown_connection_is_still_accepted(harness):
    ack = await harness.webhooks.receive(
        provider="google",
        raw_body=webhook_body({"kind": "grant_revoked", "connectionId": "missing"}),
        signature=webhook_token("google"),
        received_at=datetime.now(UTC),
    )

    assert ack.accepted is True
    assert ack.duplicate is False
    assert harness.connections.records == {}


async def test_a_failed_apply_releases_the_replay_reservation(harness, monkeypatch):
    record = connection_record()
    harness.connections.records[record.id] = record
    raw = webhook_body({"kind": "grant_revoked", "connectionId": record.id})

    async def _fail(*args, **kwargs):
        raise RuntimeError("state store down")

    monkeypatch.setattr(harness.revocation, "revoke", _fail)

    with pytest.raises(RuntimeError):
        await harness.webhooks.receive(
            provider="google",
            raw_body=raw,
            signature=webhook_token("google"),
            received_at=datetime.now(UTC),
        )

    assert not any(
        key.startswith("connector:webhook:seen:google:")
        for key in harness.redis.values
    )