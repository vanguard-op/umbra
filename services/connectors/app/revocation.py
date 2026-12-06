"""Immediate, total grant revocation (C-006, NFR-035).

Revocation commits ``status = revoked`` (or ``error`` for a dead grant) with
``revokedAt`` and clears the metadata's token reference first. Only then is the
vault secret deleted. A failed vault deletion leaves the grant unusable and
queues a retry; it never restores the grant to active.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime

from app.db.models import ConnectionStatus
from app.db.repository import ConnectionRecord, ConnectionStore, now
from app.vault.client import VaultClient, VaultError

logger = logging.getLogger("app.revocation")


class RevocationService:
    """One revocation path for owner revocation and provider notifications."""

    def __init__(
        self,
        *,
        connections: ConnectionStore,
        vault: VaultClient,
        redis,
        deletion_queue: str,
    ) -> None:
        self._connections = connections
        self._vault = vault
        self._redis = redis
        self._deletion_queue = deletion_queue

    async def revoke(
        self,
        connection_id: str,
        *,
        status: ConnectionStatus = ConnectionStatus.REVOKED,
        reason: str = "owner_revoked",
    ) -> ConnectionRecord | None:
        """Mark a grant unusable, then delete its vault secret."""
        record = await self._connections.get(connection_id)
        if record is None:
            return None
        if record.status == ConnectionStatus.REVOKED.value:
            # A revoked grant never becomes active or error again. A leftover
            # reference (a previously failed vault delete) is retried.
            if record.token_ref:
                await self._delete_or_queue(connection_id, record.token_ref, reason)
            return record

        revoked_at: datetime | None = now() if status is ConnectionStatus.REVOKED else None
        updated = await self._connections.set_status(
            connection_id,
            status=status.value,
            revoked_at=revoked_at,
            clear_token_ref=True,
        )
        if record.token_ref:
            await self._delete_or_queue(connection_id, record.token_ref, reason)
        if status is ConnectionStatus.REVOKED:
            logger.info(
                "connection revoked",
                extra={"connectionId": connection_id, "provider": record.provider},
            )
        return updated

    async def _delete_or_queue(self, connection_id: str, token_ref: str, reason: str) -> None:
        try:
            await self._vault.delete(token_ref)
        except VaultError:
            await self._queue_deletion(connection_id, token_ref, reason)

    async def _queue_deletion(self, connection_id: str, token_ref: str, reason: str) -> None:
        payload = json.dumps(
            {"connectionId": connection_id, "tokenRef": token_ref, "reason": reason},
            separators=(",", ":"),
        )
        try:
            await self._redis.lpush(self._deletion_queue, payload)
        except Exception:
            # Never log the reference itself; it is a capability secret.
            logger.error(
                "vault deletion could not be queued",
                extra={"connectionId": connection_id},
            )


__all__ = ["RevocationService"]
