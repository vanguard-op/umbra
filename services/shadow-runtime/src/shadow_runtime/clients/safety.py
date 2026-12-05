"""Typed Safety Service client over the C-005 safety-check boundary (FEAT-011).

The Safety Service classifies one message and returns the delivery decision. The
runtime sends the final draft after its own gates, holds the turn when the
service holds or blocks it, and holds when the service cannot answer. The
rationale is never logged.
"""

from __future__ import annotations

import httpx

from shadow_runtime.clients.base import HttpServiceClient
from shadow_runtime.models.domain import SafetyCheckRequest, SafetyCheckResponse

CHECK_PATH = "/internal/v1/safety-checks"


class SafetyClient:
    """Classify one outgoing shadow draft before delivery (C-005)."""

    def __init__(self, base_url: str, http: httpx.AsyncClient, timeout: float) -> None:
        self._http = HttpServiceClient(base_url, http, timeout)

    async def check(self, request: SafetyCheckRequest) -> SafetyCheckResponse:
        """Return the risk classification and its delivery decision."""
        return await self._http.post_model(CHECK_PATH, request, SafetyCheckResponse)
