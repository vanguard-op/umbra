"""Async persistence for accounts.

The repository is the only place identity SQL lives. Every lookup by identifier is
an owner-scoped query: the caller's ``user_id`` is a predicate, never a Python
check after a row is fetched (services/api/AGENTS.md).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from sqlalchemy import and_, delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.identity.models import DEFAULT_TIME_ZONE, PasskeyCredential, User
from app.identity.pagination import decode_cursor
from app.identity.passkeys import StoredCredential, b64url_decode, b64url_encode
from app.persistence.models._common import utcnow
from app.persistence.models.enums import UserLocale, UserRole, UserStatus


class UserStore(Protocol):
    """Account persistence the identity service depends on."""

    async def get_by_id(self, user_id: str) -> User | None: ...

    async def get_by_email(self, email: str) -> User | None: ...

    async def add(self, user: User) -> None: ...

    async def delete(self, user: User) -> None: ...


@dataclass(frozen=True)
class PasskeyCredentialSummary:
    """The owner-visible projection of one registered passkey (C-001 revision 4).

    ``id`` is the stable ``PasskeyCredential.id``; the WebAuthn credential id,
    public key, and signature counter stay server-side (NFR-013, NFR-019).
    """

    id: str
    transports: str
    created_at: datetime
    last_used_at: datetime


class PasskeyStore(Protocol):
    """The stored passkeys the WebAuthn verifier and the account service use."""

    async def save(self, credential: StoredCredential) -> None: ...

    async def get(self, credential_id: str) -> StoredCredential | None: ...

    async def record_assertion(
        self, credential_id: str, *, sign_count: int, used_at: datetime
    ) -> None: ...

    async def delete_for_user(self, user_id: str) -> None: ...

    async def list_for_user(
        self, user_id: str, *, cursor: str | None, limit: int
    ) -> list[PasskeyCredentialSummary]: ...

    async def delete_owned(self, user_id: str, passkey_id: str) -> bool: ...


class SqlUserStore:
    """``User`` reads and writes bound to one request session."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, user_id: str) -> User | None:
        return await self._session.get(User, user_id)

    async def get_by_email(self, email: str) -> User | None:
        normalized = email.strip().lower()
        result = await self._session.scalars(
            select(User).where(User.email == normalized).limit(1)
        )
        return result.one_or_none()

    async def add(self, user: User) -> None:
        self._session.add(user)
        await self._session.flush()

    async def delete(self, user: User) -> None:
        """Remove the account and let the foreign keys cascade its history.

        The deletion window has passed, so the address may start a fresh account
        (FEAT-001, NFR-031). A bulk delete keeps the cascade in the database and
        does not load the relationships the account no longer needs.
        """
        await self._session.execute(delete(User).where(User.id == user.id))
        await self._session.flush()


class SqlPasskeyStore:
    """``PasskeyCredential`` reads and writes bound to one request session."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save(self, credential: StoredCredential) -> None:
        created_at = credential.created_at or utcnow()
        self._session.add(
            PasskeyCredential(
                user_id=credential.user_id,
                credential_id=credential.credential_id,
                public_key=b64url_encode(credential.public_key),
                signature_counter=credential.sign_count,
                transports=" ".join(credential.transports)[:120],
                created_at=created_at,
                last_used_at=credential.last_used_at or created_at,
            )
        )
        await self._session.flush()

    async def get(self, credential_id: str) -> StoredCredential | None:
        row = await self._session.scalar(
            select(PasskeyCredential)
            .where(PasskeyCredential.credential_id == credential_id)
            .limit(1)
        )
        if row is None:
            return None
        return StoredCredential(
            credential_id=row.credential_id,
            user_id=row.user_id,
            public_key=b64url_decode(row.public_key),
            sign_count=row.signature_counter,
            transports=tuple(row.transports.split()) if row.transports else (),
            created_at=row.created_at,
            last_used_at=row.last_used_at,
        )

    async def record_assertion(
        self, credential_id: str, *, sign_count: int, used_at: datetime
    ) -> None:
        await self._session.execute(
            update(PasskeyCredential)
            .where(PasskeyCredential.credential_id == credential_id)
            .values(signature_counter=sign_count, last_used_at=used_at)
        )

    async def delete_for_user(self, user_id: str) -> None:
        await self._session.execute(
            delete(PasskeyCredential).where(PasskeyCredential.user_id == user_id)
        )

    async def list_for_user(
        self, user_id: str, *, cursor: str | None, limit: int
    ) -> list[PasskeyCredentialSummary]:
        """List one owner's passkeys newest first; ``limit`` is already bounded."""
        statement = (
            select(PasskeyCredential)
            .where(PasskeyCredential.user_id == user_id)
            .order_by(
                PasskeyCredential.created_at.desc(), PasskeyCredential.id.desc()
            )
            .limit(limit + 1)
        )
        if cursor is not None:
            timestamp, identifier = decode_cursor(cursor)
            statement = statement.where(
                or_(
                    PasskeyCredential.created_at < timestamp,
                    and_(
                        PasskeyCredential.created_at == timestamp,
                        PasskeyCredential.id < identifier,
                    ),
                )
            )
        rows = (await self._session.scalars(statement)).all()
        return [
            PasskeyCredentialSummary(
                id=row.id,
                transports=row.transports,
                created_at=row.created_at,
                last_used_at=row.last_used_at,
            )
            for row in rows
        ]

    async def delete_owned(self, user_id: str, passkey_id: str) -> bool:
        """Remove one credential the caller owns; another owner's id is absent."""
        result = await self._session.execute(
            delete(PasskeyCredential).where(
                PasskeyCredential.id == passkey_id,
                PasskeyCredential.user_id == user_id,
            )
        )
        return bool(result.rowcount)


@dataclass
class IdentityStores:
    """The stores one request's identity service composes."""

    users: UserStore
    passkeys: PasskeyStore


def new_user(
    *,
    email: str,
    display_name: str,
    locale: UserLocale,
    time_zone: str = DEFAULT_TIME_ZONE,
    age_attested_at: datetime | None = None,
    status: UserStatus | None = None,
    role: UserRole = UserRole.USER,
) -> User:
    """Build a ``User`` row with the server-owned defaults C-001 declares.

    An account without a recorded attestation is pending (FEAT-001). The time
    zone defaults to Etc/UTC until registration or Profile Setup records a zone.
    """
    if status is None:
        status = (
            UserStatus.PENDING if age_attested_at is None else UserStatus.ACTIVE
        )
    return User(
        email=email.strip().lower(),
        display_name=display_name,
        locale=locale,
        time_zone=time_zone,
        role=role,
        age_attested_at=age_attested_at,
        status=status,
        photo_url=None,
    )
