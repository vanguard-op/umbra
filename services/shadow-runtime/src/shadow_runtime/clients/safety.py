"""Typed Safety Service client (FEAT-011).

The Safety Service classifies message text. The runtime sends the final draft
after its own gates and holds the turn when the service flags it or cannot
answer. The classification rationale is never logged.
"""

from __future__ import annotations

from typing import Literal

import httpx
from pydantic import BaseModel, ConfigDict

from shadow_runtime.clients.base import HttpServiceClient
from shadow_runtime.models.entities import SafetyClassification

CLASSIFY_PATH = "/internal/v1/safety/classify"


class SafetyCheckRequest(BaseModel):
    """Transport-only classification input; never persisted or logged."""

    model_config = ConfigDict(extra="forbid")

    text: str
    threadId: str
    senderType: Literal["shadow"]


class SafetyClient:
    """Classify one outgoing shadow draft before delivery."""

    def __init__(self, base_url: str, http: httpx.AsyncClient, timeout: float) -> None:
        self._http = HttpServiceClient(base_url, http, timeout)

    async def classify(self, request: SafetyCheckRequest) -> SafetyClassification:
        """Return the risk classification for one draft."""
        return await self._http.post_model(CLASSIFY_PATH, request, SafetyClassification)
