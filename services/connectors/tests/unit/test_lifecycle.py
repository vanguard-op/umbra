"""Provider lifecycle webhook verification and replay handling (C-006)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from conftest import connection_record, signed_webhook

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


async def test_revocation_notification_revokes_the_grant(harness):
    record = connection_record()
    harness.connections.records[record.id] = record
    raw, signature = signed_webhook(
        "google-webhook-secret",
        {"kind": "grant_revoked", "connectionId": record.id},
    )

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
    assert updated.status == "revoked"
    assert harness.vault.deleted == ["vault-ref-1"]


async def test_a_repeated_notification_is_a_no_op(harness):
    record = connection_record()
    harness.connections.records[record.id] = record
    raw, signature = signed_webhook(
        "google-webhook-secret",
        {"kind": "grant_revoked", "connectionId": record.id},
    )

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
