"""The memory write a conversation turn performs (C-003 revision 5; FEAT-002).

The Shadow Runtime answers an owner statement and, when it extracted durable
memories, returns the reply together with its candidates. FEAT-002 requires the
reply, its outcome, and the proposed memories to be one recorded result, so the
conversation service records the candidates through the Memory Service on the
turn's own session. This module is the port: it keeps the service independent of
the memory composition, and the adapter in the memory module binds
``MemoryService.record_candidates`` to a caller-owned unit of work.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from sqlalchemy.ext.asyncio import AsyncSession

from app.memory.schemas import MemoryCandidate, ShadowMemoryRead


class MemoryProposalsUnavailable(Exception):
    """This deployment has no memory writer wired into the turn path."""


class MemoryProposalWriter(Protocol):
    """Persist a reply's extracted candidates inside the caller's unit of work."""

    async def record_candidates(
        self,
        session: AsyncSession,
        *,
        shadow_id: str,
        candidates: Sequence[MemoryCandidate],
        source_thread_id: str | None = None,
    ) -> list[ShadowMemoryRead]: ...


class NoMemoryProposalWriter:
    """The default when memory is not composed into a deployment (FEAT-002)."""

    async def record_candidates(
        self,
        session: AsyncSession,
        *,
        shadow_id: str,
        candidates: Sequence[MemoryCandidate],
        source_thread_id: str | None = None,
    ) -> list[ShadowMemoryRead]:
        raise MemoryProposalsUnavailable("No memory writer is configured.")
