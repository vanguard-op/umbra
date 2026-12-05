"""Typed Policy Engine client over the C-005 policy-decision boundary.

The Policy Engine owns decisions and creates no Approval. The runtime asks for
one deterministic decision for a proposed action and never resolves a rule.
"""

from __future__ import annotations

import httpx

from shadow_runtime.clients.base import HttpServiceClient
from shadow_runtime.models.domain import PolicyDecisionRequest, PolicyDecisionResponse

DECISION_PATH = "/internal/v1/policy-decisions"


class PolicyClient:
    """Request one policy decision for a proposed action (C-005)."""

    def __init__(self, base_url: str, http: httpx.AsyncClient, timeout: float) -> None:
        self._http = HttpServiceClient(base_url, http, timeout)

    async def request_decision(
        self, request: PolicyDecisionRequest
    ) -> PolicyDecisionResponse:
        """Return allow, ask, or block with the matched rule, when one applies."""
        return await self._http.post_model(DECISION_PATH, request, PolicyDecisionResponse)
