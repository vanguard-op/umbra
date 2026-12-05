"""Typed Memory Service client over the C-005 memory-retrieval boundary.

The Memory Service owns memory records, the pgvector index, and retrieval. The
runtime asks for the active memories a turn may use and never writes a record.
"""

from __future__ import annotations

import httpx

from shadow_runtime.clients.base import HttpServiceClient
from shadow_runtime.models.domain import MemoryRetrievalRequest, MemoryRetrievalResponse

RETRIEVE_PATH = "/internal/v1/memories/retrieve"


class MemoryClient:
    """Retrieve the active memories one turn may use (C-005)."""

    def __init__(self, base_url: str, http: httpx.AsyncClient, timeout: float) -> None:
        self._http = HttpServiceClient(base_url, http, timeout)

    async def retrieve(self, request: MemoryRetrievalRequest) -> MemoryRetrievalResponse:
        """Return active memories ranked for the retrieval text."""
        return await self._http.post_model(RETRIEVE_PATH, request, MemoryRetrievalResponse)
