"""Typed Policy Engine client.

The Policy Engine owns decisions. The runtime reads the decision the turn context
names and never resolves a policy rule itself.
"""

from __future__ import annotations

from urllib.parse import quote

import httpx

from shadow_runtime.clients.base import HttpServiceClient
from shadow_runtime.models.entities import PolicyDecisionView


class PolicyClient:
    """Read one policy decision by its opaque identifier."""

    def __init__(self, base_url: str, http: httpx.AsyncClient, timeout: float) -> None:
        self._http = HttpServiceClient(base_url, http, timeout)

    async def get_decision(self, decision_id: str) -> PolicyDecisionView:
        """Return the decision the Policy Engine recorded for ``decision_id``."""
        path = f"/internal/v1/policy-decisions/{quote(decision_id, safe='')}"
        return await self._http.get_model(path, PolicyDecisionView)
