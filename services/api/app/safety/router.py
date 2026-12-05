"""HTTP surfaces for safety and reports (C-001, C-005; FEAT-010, FEAT-011).

``router`` is the owner and recipient surface mounted under ``/v1`` and owns the
``/reports`` paths. ``internal_router`` is the private C-005 classification
operation the Shadow Runtime calls; it is mounted at the application root, never
under ``/v1``. Every handler returns a typed schema declared by
``response_model`` and lets the service own the transaction; the router never
commits.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.gateway.dependencies import get_current_principal, get_redis, rate_limit
from app.gateway.principal import Principal
from app.persistence.models.enums import ReportStatus
from app.safety.config import get_safety_settings
from app.safety.dependencies import get_report_service, get_safety_service
from app.safety.problem import SafetyCheckRoute, SafetyProblem
from app.safety.schemas import (
    CreateReportRequest,
    DomainProblem,
    ReportPage,
    ReportRead,
    SafetyCheckRequest,
    SafetyCheckResponse,
)
from app.safety.service import ReportService, SafetyService

router = APIRouter(prefix="/reports", tags=["Reports"])

# C-005: private service-network boundary. It is never included in ``router``, so
# the public owner and recipient surface cannot reach it.
internal_router = APIRouter(
    prefix="/internal/v1",
    tags=["Safety check"],
    route_class=SafetyCheckRoute,
)

# NFR-019 asks for per-principal, per-route limits; the specification sets no
# universal budget, so the safety module supplies its own.
_read_limit = rate_limit(limit=120, window_seconds=60, scope="reports:read")
_write_limit = rate_limit(limit=30, window_seconds=60, scope="reports:write")

PrincipalDep = Annotated[Principal, Depends(get_current_principal)]
ReportServiceDep = Annotated[ReportService, Depends(get_report_service)]
SafetyServiceDep = Annotated[SafetyService, Depends(get_safety_service)]


@router.get(
    "",
    response_model=ReportPage,
    operation_id="listReports",
    dependencies=[Depends(_read_limit)],
)
async def list_reports(
    principal: PrincipalDep,
    service: ReportServiceDep,
    status_filter: Annotated[ReportStatus | None, Query(alias="status")] = None,
    cursor: Annotated[str | None, Query(max_length=512)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
) -> ReportPage:
    """List the caller's own reports as a cursor page, newest first."""
    return await service.list(
        user_id=principal.userId,
        status=status_filter,
        cursor=cursor,
        limit=limit,
    )


@router.post(
    "",
    response_model=ReportRead,
    status_code=201,
    operation_id="createReport",
    dependencies=[Depends(_write_limit)],
)
async def create_report(
    payload: CreateReportRequest,
    principal: PrincipalDep,
    service: ReportServiceDep,
) -> ReportRead:
    """File one abuse or safety report with its category, thread, and message."""
    return await service.create(user_id=principal.userId, payload=payload)


async def _check_rate_limit(
    payload: SafetyCheckRequest,
    redis: Annotated[Redis, Depends(get_redis)],
) -> None:
    """Throttle internal checks per thread (NFR-019, C-005).

    The caller is a service on the private network, not a bearer principal, so
    the counter is keyed by the thread named in the validated body.
    """
    settings = get_safety_settings()
    key = f"ratelimit:safety-check:{payload.thread_id}"
    try:
        pipeline = redis.pipeline()
        pipeline.incr(key)
        pipeline.ttl(key)
        count, ttl = await pipeline.execute()
        if ttl < 0:
            await redis.expire(key, settings.check_rate_window_seconds)
            ttl = settings.check_rate_window_seconds
    except RedisError as exc:
        # The counter store is a dependency of this boundary; fail closed rather
        # than letting an unthrottled call through.
        raise SafetyProblem.dependency_unavailable() from exc
    if count > settings.check_rate_limit:
        raise SafetyProblem.rate_limited(retry_after=int(ttl))


@internal_router.post(
    "/safety-checks",
    response_model=SafetyCheckResponse,
    operation_id="runSafetyCheck",
    dependencies=[Depends(_check_rate_limit)],
    responses={
        400: {
            "description": "The request does not match the declared shape.",
            "content": {"application/problem+json": {"schema": DomainProblem.model_json_schema()}},
        },
        429: {
            "description": "The caller exceeded the safety-check rate limit.",
            "content": {"application/problem+json": {"schema": DomainProblem.model_json_schema()}},
        },
        503: {
            "description": "The classifier is unavailable, so the caller must hold.",
            "content": {"application/problem+json": {"schema": DomainProblem.model_json_schema()}},
        },
    },
)
async def run_safety_check(
    payload: SafetyCheckRequest,
    service: SafetyServiceDep,
) -> SafetyCheckResponse:
    """Classify one message and return allow, hold, or block (C-005)."""
    return await service.check(payload)


__all__ = ["internal_router", "router"]
