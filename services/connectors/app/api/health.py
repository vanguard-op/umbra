"""Readiness reporting for the connector service (C-006).

Health reports process, database, Redis, and vault readiness. Provider
reachability is deliberately not a readiness condition: a provider failure
returns a retryable typed result so the action queues and the service stays
ready (services/connectors/AGENTS.md).
"""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Response
from pydantic import BaseModel, ConfigDict
from redis.exceptions import RedisError

from app.api.dependencies import DatabaseDep, RedisDep, SettingsDep, VaultDep

router = APIRouter(tags=["Health"])


class HealthStatus(BaseModel):
    """The connector's readiness report."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["ok", "degraded"]
    process: Literal["ready"]
    database: Literal["reachable", "unreachable"]
    redis: Literal["reachable", "unreachable"]
    vault: Literal["reachable", "unreachable"]
    version: str


@router.get("/health", response_model=HealthStatus)
async def read_health(
    response: Response,
    database: DatabaseDep,
    redis: RedisDep,
    vault: VaultDep,
    settings: SettingsDep,
) -> HealthStatus:
    """Report every dependency once; any failure degrades readiness."""
    database_ok = await database.ping()
    redis_ok = await _redis_ok(redis)
    vault_ok = await vault.ping()
    ready = database_ok and redis_ok and vault_ok
    if not ready:
        response.status_code = 503
    return HealthStatus(
        status="ok" if ready else "degraded",
        process="ready",
        database="reachable" if database_ok else "unreachable",
        redis="reachable" if redis_ok else "unreachable",
        vault="reachable" if vault_ok else "unreachable",
        version=settings.build_version,
    )


async def _redis_ok(redis) -> bool:
    try:
        return bool(await redis.ping())
    except (RedisError, OSError, TimeoutError):
        return False


__all__ = ["HealthStatus", "router"]
