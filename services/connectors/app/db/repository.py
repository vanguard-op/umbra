"""Persistence for connector-owned connection metadata (Connection, C-006).

The store interface keeps the OAuth flow and webhook handlers independent of
SQLAlchemy so unit tests can substitute an in-memory store. The SQL
implementation opens one transaction per write and commits before the caller
touches the vault, so a committed revocation is never rolled back by a failed
vault deletion (NFR-035).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from typing import Protocol

from sqlalchemy import select

from app.db.models import Connection, ConnectionProvider, ConnectionStatus, utcnow
from app.db.session import Database


@dataclass(frozen=True)
class ConnectionRecord:
    """Connection metadata as the rest of the service sees it."""

    id: str
    user_id: str
    provider: str
    scopes: str
    status: str
    token_ref: str | None
    connected_at: datetime
    revoked_at: datetime | None = None


class ConnectionStore(Protocol):
    """The metadata operations the flow, routes, and webhooks need."""

    async def add(
        self,
        *,
        user_id: str,
        provider: str,
        scopes: str,
        token_ref: str,
        connected_at: datetime,
    ) -> ConnectionRecord: ...

    async def get(self, connection_id: str) -> ConnectionRecord | None: ...

    async def list_for_owner(
        self, *, user_id: str, provider: str | None = None
    ) -> list[ConnectionRecord]: ...

    async def set_status(
        self,
        connection_id: str,
        *,
        status: str,
        revoked_at: datetime | None = None,
        clear_token_ref: bool = False,
    ) -> ConnectionRecord | None: ...


class SqlConnectionStore:
    """SQLAlchemy-backed connection metadata store."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def add(
        self,
        *,
        user_id: str,
        provider: str,
        scopes: str,
        token_ref: str,
        connected_at: datetime,
    ) -> ConnectionRecord:
        row = Connection(
            user_id=user_id,
            provider=ConnectionProvider(provider),
            scopes=scopes,
            status=ConnectionStatus.ACTIVE,
            token_ref=token_ref,
            connected_at=_as_utc(connected_at),
        )
        async with self._database.session() as session:
            session.add(row)
            await session.commit()
            await session.refresh(row)
            return _to_record(row)

    async def get(self, connection_id: str) -> ConnectionRecord | None:
        async with self._database.session() as session:
            row = await session.get(Connection, connection_id)
            return _to_record(row) if row is not None else None

    async def list_for_owner(
        self, *, user_id: str, provider: str | None = None
    ) -> list[ConnectionRecord]:
        statement = select(Connection).where(Connection.user_id == user_id)
        if provider is not None:
            statement = statement.where(Connection.provider == ConnectionProvider(provider))
        statement = statement.order_by(Connection.connected_at.desc(), Connection.id.desc())
        async with self._database.session() as session:
            rows = (await session.execute(statement)).scalars().all()
            return [_to_record(row) for row in rows]

    async def set_status(
        self,
        connection_id: str,
        *,
        status: str,
        revoked_at: datetime | None = None,
        clear_token_ref: bool = False,
    ) -> ConnectionRecord | None:
        async with self._database.session() as session:
            row = await session.get(Connection, connection_id)
            if row is None:
                return None
            row.status = ConnectionStatus(status)
            if revoked_at is not None:
                row.revoked_at = _as_utc(revoked_at)
            if clear_token_ref:
                row.token_ref = None
            await session.commit()
            await session.refresh(row)
            return _to_record(row)


class MemoryConnectionStore:
    """In-memory store for unit and route tests; never used at runtime."""

    def __init__(self) -> None:
        self.records: dict[str, ConnectionRecord] = {}

    async def add(
        self,
        *,
        user_id: str,
        provider: str,
        scopes: str,
        token_ref: str,
        connected_at: datetime,
    ) -> ConnectionRecord:
        identifier = str(uuid.uuid4())
        record = ConnectionRecord(
            id=identifier,
            user_id=user_id,
            provider=provider,
            scopes=scopes,
            status=ConnectionStatus.ACTIVE.value,
            token_ref=token_ref,
            connected_at=connected_at,
        )
        self.records[identifier] = record
        return record

    async def get(self, connection_id: str) -> ConnectionRecord | None:
        return self.records.get(connection_id)

    async def list_for_owner(
        self, *, user_id: str, provider: str | None = None
    ) -> list[ConnectionRecord]:
        rows = [
            record
            for record in self.records.values()
            if record.user_id == user_id and (provider is None or record.provider == provider)
        ]
        return sorted(rows, key=lambda item: (item.connected_at, item.id), reverse=True)

    async def set_status(
        self,
        connection_id: str,
        *,
        status: str,
        revoked_at: datetime | None = None,
        clear_token_ref: bool = False,
    ) -> ConnectionRecord | None:
        record = self.records.get(connection_id)
        if record is None:
            return None
        updated = replace(
            record,
            status=status,
            revoked_at=revoked_at if revoked_at is not None else record.revoked_at,
            token_ref=None if clear_token_ref else record.token_ref,
        )
        self.records[connection_id] = updated
        return updated


def _to_record(row: Connection) -> ConnectionRecord:
    return ConnectionRecord(
        id=row.id,
        user_id=row.user_id,
        provider=row.provider.value,
        scopes=row.scopes,
        status=row.status.value,
        token_ref=row.token_ref,
        connected_at=_as_utc(row.connected_at),
        revoked_at=_as_utc(row.revoked_at) if row.revoked_at is not None else None,
    )


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def now() -> datetime:
    """Return the current UTC time through one seam for tests."""
    return utcnow()


__all__ = [
    "ConnectionRecord",
    "ConnectionStore",
    "MemoryConnectionStore",
    "SqlConnectionStore",
    "now",
]
