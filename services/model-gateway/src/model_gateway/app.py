"""FastAPI application for the Umbra Model Gateway (C-004).

Only the health endpoint is implemented in this scaffold. The generation,
classification, and embedding operations, provider adapters, cost accounting,
and model pinning arrive with C-004.
"""

from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel

from model_gateway import __version__


class HealthStatus(BaseModel):
    """Process health for the gateway's operational probe."""

    status: str
    service: str
    version: str


def create_app() -> FastAPI:
    """Build the Model Gateway application."""
    app = FastAPI(title="Umbra Model Gateway", version=__version__)

    @app.get("/health", response_model=HealthStatus, tags=["Health"])
    async def read_health() -> HealthStatus:
        """Report that the gateway process is serving requests."""
        return HealthStatus(status="ok", service="model-gateway", version=__version__)

    return app


app = create_app()
