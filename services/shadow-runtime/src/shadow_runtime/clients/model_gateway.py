"""Typed Model Gateway client (C-004).

The runtime sends references, never copied content, and never retries a model
call: the gateway owns retries and returns a final typed failure.
"""

from __future__ import annotations

import httpx

from shadow_runtime.clients.base import HttpServiceClient
from shadow_runtime.models.capabilities import CapabilityRequest, CapabilityResponse

PATH = "/internal/v1/capabilities"


class ModelGatewayClient:
    """Invoke one pinned-model capability through C-004."""

    def __init__(self, base_url: str, http: httpx.AsyncClient, timeout: float) -> None:
        self._http = HttpServiceClient(base_url, http, timeout)

    async def invoke(self, request: CapabilityRequest) -> CapabilityResponse:
        """Send one capability invocation and return its typed result."""
        return await self._http.post_model(PATH, request, CapabilityResponse)
