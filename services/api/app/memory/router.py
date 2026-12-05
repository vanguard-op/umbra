"""HTTP surfaces for owner memories (C-001, C-005; FEAT-002, Screen 17).

``router`` is the owner surface mounted on ``/v1`` and owns the
``/shadow-memories`` paths. ``internal_router`` is the private C-005 retrieval
operation the Shadow Runtime calls; it is mounted at the application root, never
under ``/v1``. Every handler returns a typed schema declared by
``response_model`` and lets the service own the transaction; the router never
commits.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response
from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.gateway.dependencies import Principal, get_current_principal, get_redis
from app.gateway.rate_limit import rate_limit
from app.memory.config import get_memory_settings
from app.memory.dependencies import get_memory_service
from app.memory.problem import DomainProblem, MemoryProblem, MemoryRetrievalRoute
from app.memory.schemas import (
    CreateShadowMemoryRequest,
    MemoryRetrievalRequest,
    MemoryRetrievalResponse,
    ShadowMemoryPage,
    ShadowMemoryRead,
    UpdateShadowMemoryRequest,
)
from app.memory.service import MemoryService
from app.persistence.models.enums import MemoryKind, MemoryStatus

router = APIRouter(prefix="/shadow-memories", tags=["Memories"])

# C-005: private service-network boundary. It is never included in ``router``, so
# the public owner and recipient surface cannot reach it.
internal_router = APIRouter(
    prefix="/internal/v1",
    tags=["Memory retrieval"],
    route_class=MemoryRetrievalRoute,
)

_read_limit = rate_limit(limit=120, window_seconds=60, scope="shadow-memories:read")
_write_limit = rate_limit(limit=60, window_seconds=60, scope="shadow-memories:write")

PrincipalDep = Annotated[Principal, Depends(get_current_principal)]
ServiceDep = Annotated[MemoryService, Depends(get_memory_service)]


@router.get(
    "",
    response_model=ShadowMemoryPage,
    operation_id="listShadowMemories",
    dependencies=[Depends(_read_limit)],
)
async def list_shadow_memories(
    principal: PrincipalDep,
    service: ServiceDep,
    kind: Annotated[MemoryKind | None, Query()] = None,
    status_filter: Annotated[MemoryStatus | None, Query(alias="status")] = None,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> ShadowMemoryPage:
    """List the owner's memories as a cursor page, newest first."""
    return await service.list_for_owner(
        principal.userId,
        kind=kind,
        status=status_filter,
        cursor=cursor,
        limit=limit,
    )


@router.post(
    "",
    response_model=ShadowMemoryRead,
    status_code=201,
    operation_id="createShadowMemory",
    dependencies=[Depends(_write_limit)],
)
async def create_shadow_memory(
    payload: CreateShadowMemoryRequest,
    principal: PrincipalDep,
    service: ServiceDep,
) -> ShadowMemoryRead:
    """Add a memory directly; the owner's add is its confirmation."""
    return await service.create_for_owner(principal.userId, payload)


@router.patch(
    "/{memoryId}",
    response_model=ShadowMemoryRead,
    operation_id="updateShadowMemory",
    dependencies=[Depends(_write_limit)],
)
async def update_shadow_memory(
    memoryId: Annotated[str, Path(min_length=1, max_length=64)],
    payload: UpdateShadowMemoryRequest,
    principal: PrincipalDep,
    service: ServiceDep,
) -> ShadowMemoryRead:
    """Confirm, correct, or remove one memory."""
    return await service.update_for_owner(principal.userId, memoryId, payload)


@router.delete(
    "/{memoryId}",
    status_code=204,
    response_class=Response,
    operation_id="deleteShadowMemory",
    dependencies=[Depends(_write_limit)],
)
async def delete_shadow_memory(
    memoryId: Annotated[str, Path(min_length=1, max_length=64)],
    principal: PrincipalDep,
    service: ServiceDep,
) -> Response:
    """Delete a memory; it leaves retrieval immediately."""
    await service.delete_for_owner(principal.userId, memoryId)
    return Response(status_code=204)


async def _retrieval_rate_limit(
    payload: MemoryRetrievalRequest,
    redis: Annotated[Redis, Depends(get_redis)],
) -> None:
    """Throttle internal retrieval per shadow (NFR-019, C-005).

    The caller is a service on the private network, not a bearer principal, so
    the counter is keyed by the shadow named in the validated body.
    """
    settings = get_memory_settings()
    key = f"ratelimit:memory-retrieval:{payload.shadow_id}"
    try:
        pipeline = redis.pipeline()
        pipeline.incr(key)
        pipeline.ttl(key)
        count, ttl = await pipeline.execute()
        if ttl < 0:
            await redis.expire(key, settings.retrieval_rate_window_seconds)
            ttl = settings.retrieval_rate_window_seconds
    except RedisError as exc:
        # The counter store is a dependency of this boundary; fail closed rather
        # than letting an unthrottled call through.
        raise MemoryProblem.dependency_unavailable() from exc
    if count > settings.retrieval_rate_limit:
        raise MemoryProblem.rate_limited(retry_after=int(ttl))


@internal_router.post(
    "/memories/retrieve",
    response_model=MemoryRetrievalResponse,
    operation_id="retrieveMemories",
    dependencies=[Depends(_retrieval_rate_limit)],
    responses={
        400: {
            "description": "The request does not match the declared shape.",
            "content": {"application/problem+json": {"schema": DomainProblem.model_json_schema()}},
        },
        429: {
            "description": "The caller exceeded the retrieval rate limit.",
            "content": {"application/problem+json": {"schema": DomainProblem.model_json_schema()}},
        },
        503: {
            "description": "The memory store could not answer.",
            "content": {"application/problem+json": {"schema": DomainProblem.model_json_schema()}},
        },
    },
)
async def retrieve_memories(
    payload: MemoryRetrievalRequest,
    service: ServiceDep,
) -> MemoryRetrievalResponse:
    """Return the active memories a turn may use, ranked for the turn (C-005)."""
    return await service.retrieve(payload)
