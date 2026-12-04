"""Liveness and readiness reporting for the API gateway.

This endpoint is operational infrastructure rather than a product route, so it is
not part of C-001 or C-002. It reports the gateway state, whether the primary
relational store answers, and the build version.
"""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel, ConfigDict

from app.gateway.dependencies import get_app_settings, get_database
from app.persistence.database import Database
from app.settings import Settings


class HealthStatus(BaseModel):
    """Current gateway health, including database reachability and build version."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["ok", "degraded"]
    database: Literal["reachable", "unreachable"]
    version: str


router = APIRouter()


@router.get("/health", response_model=HealthStatus, tags=["Health"])
async def read_health(
    response: Response,
    database: Annotated[Database, Depends(get_database)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> HealthStatus:
    """Report gateway health and the database probe result.

    A degraded database returns 503 while keeping the health body, so a load
    balancer and an operator read the same two fields.
    """
    reachable = await database.ping()
    if not reachable:
        response.status_code = 503
    return HealthStatus(
        status="ok" if reachable else "degraded",
        database="reachable" if reachable else "unreachable",
        version=settings.build_version,
    )
