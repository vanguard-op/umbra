"""Typed Memory Service client.

The Memory Service owns memory records and retrieval. The runtime resolves the
identifiers its turn context names; it never writes a memory record.
"""

from __future__ import annotations

import httpx
from pydantic import BaseModel, ConfigDict

from shadow_runtime.clients.base import HttpServiceClient
from shadow_runtime.models.entities import ShadowMemory

RESOLVE_PATH = "/internal/v1/memories/resolve"


class MemoryResolveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ids: list[str]


class MemoryResolveResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    memories: list[ShadowMemory]


class MemoryClient:
    """Resolve the memory identifiers one turn may use."""

    def __init__(self, base_url: str, http: httpx.AsyncClient, timeout: float) -> None:
        self._http = HttpServiceClient(base_url, http, timeout)

    async def resolve(self, ids: list[str]) -> list[ShadowMemory]:
        """Return the memories the Memory Service resolves for ``ids``."""
        if not ids:
            return []
        response = await self._http.post_model(
            RESOLVE_PATH,
            MemoryResolveRequest(ids=ids),
            MemoryResolveResponse,
        )
        return response.memories
