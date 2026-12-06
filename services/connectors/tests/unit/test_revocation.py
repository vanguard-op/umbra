"""Immediate, total grant revocation (C-006, NFR-035)."""

from __future__ import annotations

import json

from conftest import connection_record

from app.db.repository import MemoryConnectionStore
from app.revocation import RevocationService


def service(store: MemoryConnectionStore, vault, redis, queue="connector:vault:deletions"):
    return RevocationService(
        connections=store, vault=vault, redis=redis, deletion_queue=queue
    )


async def test_revocation_commits_status_before_deleting_the_secret(vault, redis):
    store = MemoryConnectionStore()
    record = connection_record()
    store.records[record.id] = record
    observed: list[str] = []

    def on_delete(_: str) -> None:
        observed.append(store.records[record.id].status)

    vault.on_delete = on_delete

    updated = await service(store, vault, redis).revoke(record.id)

    assert observed == ["revoked"]
    assert updated is not None
    assert updated.status == "revoked"
    assert updated.token_ref is None
    assert updated.revoked_at is not None
    assert vault.deleted == ["vault-ref-1"]


async def test_failed_vault_delete_leaves_the_grant_unusable_and_queues_a_retry(vault, redis):
    store = MemoryConnectionStore()
    record = connection_record()
    store.records[record.id] = record
    vault.fail_delete = True

    updated = await service(store, vault, redis).revoke(record.id)

    assert updated is not None
    assert updated.status == "revoked"
    assert updated.token_ref is None
    pending = redis.lists["connector:vault:deletions"]
    assert json.loads(pending[0])["tokenRef"] == "vault-ref-1"


async def test_a_repeated_revoke_does_not_delete_twice(vault, redis):
    store = MemoryConnectionStore()
    record = connection_record()
    store.records[record.id] = record
    revocation = service(store, vault, redis)

    await revocation.revoke(record.id)
    await revocation.revoke(record.id)

    assert vault.deleted == ["vault-ref-1"]


async def test_a_revoked_grant_is_never_reactivated_by_an_error_event(vault, redis):
    store = MemoryConnectionStore()
    record = connection_record(status="revoked", token_ref=None)
    store.records[record.id] = record

    updated = await service(store, vault, redis).revoke(record.id, reason="provider_error")

    assert updated is not None
    assert updated.status == "revoked"
