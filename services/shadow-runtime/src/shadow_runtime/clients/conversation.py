"""Typed Conversation Service client.

The Conversation Service owns threads, participants, and messages. The runtime
reads them for intake and context assembly and never writes a message record.
"""

from __future__ import annotations

from urllib.parse import quote

import httpx

from shadow_runtime.clients.base import HttpServiceClient
from shadow_runtime.models.entities import Message, MessageList, ThreadView


class ConversationClient:
    """Load the thread view and message history one turn needs."""

    def __init__(self, base_url: str, http: httpx.AsyncClient, timeout: float) -> None:
        self._http = HttpServiceClient(base_url, http, timeout)

    async def load_thread(self, thread_id: str) -> ThreadView:
        """Return the thread, consent state, display names, and first-message flag."""
        path = f"/internal/v1/threads/{quote(thread_id, safe='')}"
        return await self._http.get_model(path, ThreadView)

    async def load_messages(self, thread_id: str) -> list[Message]:
        """Return the thread history in ascending creation order."""
        path = f"/internal/v1/threads/{quote(thread_id, safe='')}/messages"
        response = await self._http.get_model(path, MessageList)
        return response.messages
