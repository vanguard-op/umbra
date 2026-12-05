"""Async persistence for the owner's shadow.

Every read is filtered by the owning ``user_id`` in SQL; a shadow is never fetched
by identifier and ownership-checked in Python.
"""

from __future__ import annotations

from typing import Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.persistence.models import Shadow


class ShadowStore(Protocol):
    async def get_for_user(self, user_id: str) -> Shadow | None: ...

    async def add(self, shadow: Shadow) -> None: ...


class SqlShadowStore:
    """``Shadow`` reads and writes bound to one request session."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_for_user(self, user_id: str) -> Shadow | None:
        result = await self._session.scalars(
            select(Shadow).where(Shadow.user_id == user_id).limit(1)
        )
        return result.one_or_none()

    async def add(self, shadow: Shadow) -> None:
        self._session.add(shadow)
        await self._session.flush()
