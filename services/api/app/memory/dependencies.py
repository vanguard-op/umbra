"""Composition for the memory routes and the C-005 retrieval boundary.

The owner's shadow is resolved through the shadow service, so the memory module
never reads the shadow module's table itself. The memory write runs in its own
unit of work. The embedding client and the vector index are request-scoped
adapters; a test or a deployment may place replacements on ``app.state`` before
the first request. A caller that already owns a transaction, such as the
conversation turn recording its extracted candidates, binds the same service to
its session with :func:`build_memory_service_for_session`.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Sequence
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.gateway.dependencies import get_database
from app.memory.config import get_memory_settings
from app.memory.embeddings import Embedder, ModelGatewayEmbeddingClient
from app.memory.index import MemoryIndex, build_memory_index
from app.memory.repository import SqlMemoryRepository
from app.memory.schemas import MemoryCandidate, ShadowMemoryRead
from app.memory.service import MemoryService, ShadowLookup
from app.persistence.database import Database
from app.shadows.dependencies import get_shadow_service
from app.shadows.service import ShadowService


def _embedder_for(request: Request) -> Embedder:
    embedder = getattr(request.app.state, "memory_embedder", None)
    if embedder is not None:
        return embedder
    settings = get_memory_settings()
    embedder = ModelGatewayEmbeddingClient(
        base_url=settings.model_gateway_url,
        model_version=settings.embedding_model_version,
        timeout_seconds=settings.embedding_timeout_seconds,
    )
    request.app.state.memory_embedder = embedder
    return embedder


def _index_for(request: Request, database: Database) -> MemoryIndex:
    index = getattr(request.app.state, "memory_index", None)
    if index is not None:
        return index
    settings = get_memory_settings()
    index = build_memory_index(database.engine, dimensions=settings.embedding_dimensions)
    request.app.state.memory_index = index
    return index


async def get_memory_service(
    request: Request,
    database: Annotated[Database, Depends(get_database)],
    shadow_service: Annotated[ShadowService, Depends(get_shadow_service)],
) -> AsyncIterator[MemoryService]:
    """Build the memory service around one request-scoped unit of work."""
    settings = get_memory_settings()
    async with database.unit_of_work() as unit:
        yield MemoryService(
            repository=SqlMemoryRepository(unit.session),
            shadows=shadow_service,
            embedder=_embedder_for(request),
            index=_index_for(request, database),
            settings=settings,
            commit=unit.session.commit,
        )


def build_memory_service_for_session(
    session: AsyncSession,
    *,
    request: Request,
    database: Database,
    shadows: ShadowLookup,
) -> MemoryService:
    """Bind the memory service to a caller-owned unit of work (C-003 revision 5).

    A conversation turn records the reply and the memories it proposes as one
    result, so it passes its own session here. The memory writes flush into that
    transaction and the caller commits them with the reply; nothing opens a
    second unit of work.
    """
    return MemoryService(
        repository=SqlMemoryRepository(session),
        shadows=shadows,
        embedder=_embedder_for(request),
        index=_index_for(request, database),
        settings=get_memory_settings(),
        commit=session.flush,
    )


class SessionMemoryCandidateRecorder:
    """Record extracted candidates through the Memory Service on a caller's session.

    The conversation turn owns the transaction that stores the reply, so this
    adapter binds the service to that session instead of committing on its own.
    """

    def __init__(
        self,
        *,
        request: Request,
        database: Database,
        shadows: ShadowLookup,
    ) -> None:
        self._request = request
        self._database = database
        self._shadows = shadows

    async def record_candidates(
        self,
        session: AsyncSession,
        *,
        shadow_id: str,
        candidates: Sequence[MemoryCandidate],
        source_thread_id: str | None = None,
    ) -> list[ShadowMemoryRead]:
        """Record the candidates and let the caller commit them with the reply."""
        service = build_memory_service_for_session(
            session,
            request=self._request,
            database=self._database,
            shadows=self._shadows,
        )
        return await service.record_candidates(
            shadow_id=shadow_id,
            candidates=candidates,
            source_thread_id=source_thread_id,
        )
