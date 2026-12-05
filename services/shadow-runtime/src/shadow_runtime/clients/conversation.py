"""Typed Conversation Service client over the C-005 thread-context boundary.

The Conversation Service owns threads, participants, and messages. The runtime
reads them for intake and context assembly and never writes a domain record.
"""

from __future__ import annotations

import httpx

from shadow_runtime.clients.base import HttpServiceClient
from shadow_runtime.models.domain import ThreadContextRequest, ThreadContextResponse

THREAD_CONTEXT_PATH = "/internal/v1/thread-context"


class ConversationClient:
    """Fetch the thread context one turn needs (C-005)."""

    def __init__(self, base_url: str, http: httpx.AsyncClient, timeout: float) -> None:
        self._http = HttpServiceClient(base_url, http, timeout)

    async def fetch_thread_context(
        self, request: ThreadContextRequest
    ) -> ThreadContextResponse:
        """Return the thread, its participants, messages, and disclosure context."""
        return await self._http.post_model(THREAD_CONTEXT_PATH, request, ThreadContextResponse)
