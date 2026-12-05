"""FastAPI application: health, correlation context, and the internal turn route.

The app holds no model, memory, or policy logic. It validates the request shape,
delegates to the turn pipeline, and renders one typed result or problem. The
``/internal/v1/turns`` route mirrors C-003.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, FastAPI, Request, Response
from pydantic import BaseModel, ConfigDict

from shadow_runtime.bootstrap import RuntimeServices, build_services
from shadow_runtime.config import Settings, get_settings
from shadow_runtime.errors import register_exception_handlers
from shadow_runtime.middleware import RequestContextMiddleware
from shadow_runtime.models.turns import TurnRequest, TurnResult
from shadow_runtime.telemetry.logging import configure_logging
from shadow_runtime.turns.pipeline import TurnPipeline

logger = logging.getLogger("shadow_runtime.lifecycle")


class HealthStatus(BaseModel):
    """Process health, including the session-cache probe and build version."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["ok", "degraded"]
    redis: Literal["reachable", "unreachable"]
    version: str


health_router = APIRouter()
turn_router = APIRouter()


def get_services(request: Request) -> RuntimeServices:
    """Return the services the application factory or lifespan resolved."""
    return request.app.state.services


def get_pipeline(request: Request) -> TurnPipeline:
    """Return the turn pipeline the services own."""
    return request.app.state.services.pipeline


def get_app_settings(request: Request) -> Settings:
    """Return the settings instance the application factory resolved."""
    return request.app.state.settings


@health_router.get("/health", response_model=HealthStatus, tags=["Health"])
async def read_health(
    response: Response,
    services: Annotated[RuntimeServices, Depends(get_services)],
    settings: Annotated[Settings, Depends(get_app_settings)],
) -> HealthStatus:
    """Report process health and the session-cache probe result."""
    reachable = await services.health()
    if not reachable:
        response.status_code = 503
    return HealthStatus(
        status="ok" if reachable else "degraded",
        redis="reachable" if reachable else "unreachable",
        version=settings.build_version,
    )


@turn_router.post(
    "/internal/v1/turns",
    operation_id="submitTurn",
    response_model=TurnResult,
    response_model_exclude_none=True,
    tags=["Turn"],
    responses={
        400: {"description": "The request is malformed."},
        403: {"description": "The thread or consent does not permit the turn."},
        409: {"description": "The turn is held for a safety review."},
        422: {"description": "A field value is rejected or the thread is not active."},
        429: {"description": "The caller or a dependency exceeded a rate limit."},
        500: {"description": "A configuration error prevented the turn."},
        503: {"description": "The pinned model or a domain dependency is unavailable."},
    },
)
async def submit_turn(
    payload: TurnRequest,
    pipeline: Annotated[TurnPipeline, Depends(get_pipeline)],
) -> TurnResult:
    """Submit one turn and return its typed result (C-003)."""
    return await pipeline.run(payload)


def create_app(
    settings: Settings | None = None,
    *,
    services: RuntimeServices | None = None,
) -> FastAPI:
    """Build the Shadow Runtime application around validated settings."""
    resolved = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        owns_services = app.state.services is None
        if owns_services:
            configure_logging(resolved.log_level)
            app.state.services = await build_services(resolved)
            logger.info(
                "shadow runtime started",
                extra={"environment": resolved.environment, "buildVersion": resolved.build_version},
            )
        try:
            yield
        finally:
            if owns_services:
                await app.state.services.aclose()
                logger.info("shadow runtime stopped")

    app = FastAPI(
        title="Umbra Shadow Runtime",
        version=resolved.build_version,
        lifespan=lifespan,
    )
    app.state.settings = resolved
    app.state.services = services

    app.add_middleware(RequestContextMiddleware)
    register_exception_handlers(app)
    app.include_router(health_router)
    app.include_router(turn_router)
    return app


app = create_app()
