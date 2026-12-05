"""FastAPI application for the Umbra Model Gateway (C-004).

The service exposes one capability route and a process health probe. Provider
adapters, configuration, usage accounting, and typed failures stay behind this
package's boundary.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, Request
from pydantic import BaseModel, ConfigDict

from model_gateway import __version__
from model_gateway.adapters.base import ProviderAdapter, UnconfiguredProviderAdapter
from model_gateway.adapters.openai_compatible import OpenAICompatibleAdapter
from model_gateway.config import Settings, get_settings
from model_gateway.contract import CapabilityRequest, CapabilityResponse
from model_gateway.errors import register_exception_handlers
from model_gateway.middleware import RequestContextMiddleware
from model_gateway.resolution import InputResolver, UnconfiguredInputResolver
from model_gateway.service import CapabilityService
from model_gateway.telemetry import configure_logging


class HealthStatus(BaseModel):
    """Process health for the gateway's operational probe."""

    model_config = ConfigDict(extra="forbid")

    status: str
    service: str
    version: str


health_router = APIRouter()
capability_router = APIRouter()


@health_router.get("/health", response_model=HealthStatus, tags=["Health"])
async def read_health() -> HealthStatus:
    """Report that the gateway process is serving requests."""
    return HealthStatus(status="ok", service="model-gateway", version=__version__)


@capability_router.post(
    "/internal/v1/capabilities",
    response_model=CapabilityResponse,
    tags=["Capability"],
    summary="Invoke one pinned-model capability.",
)
async def invoke_capability(
    payload: CapabilityRequest,
    request: Request,
) -> CapabilityResponse:
    """Route one generation, classification, or embedding request to its pin."""
    service: CapabilityService = request.app.state.capability_service
    return await service.invoke(payload)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Configure process logging and release the provider client on shutdown."""
    settings: Settings = app.state.settings
    configure_logging(settings.log_level)
    try:
        yield
    finally:
        await app.state.capability_service.aclose()


def _provider_adapter(settings: Settings) -> ProviderAdapter:
    if (
        settings.provider_base_url is None
        or settings.provider_api_key is None
        or not settings.provider_api_key.get_secret_value()
    ):
        return UnconfiguredProviderAdapter()
    return OpenAICompatibleAdapter(
        base_url=str(settings.provider_base_url),
        api_key=settings.provider_api_key,
    )


def create_app(
    settings: Settings | None = None,
    *,
    adapter: ProviderAdapter | None = None,
    resolver: InputResolver | None = None,
) -> FastAPI:
    """Build the gateway around validated settings and injectable ports."""
    resolved = settings or get_settings()
    app = FastAPI(title="Umbra Model Gateway", version=resolved.build_version, lifespan=lifespan)
    app.state.settings = resolved
    app.state.capability_service = CapabilityService(
        settings=resolved,
        adapter=adapter or _provider_adapter(resolved),
        resolver=resolver or UnconfiguredInputResolver(),
    )

    app.add_middleware(RequestContextMiddleware)
    register_exception_handlers(app)

    app.include_router(health_router)
    app.include_router(capability_router)
    return app


app = create_app()
