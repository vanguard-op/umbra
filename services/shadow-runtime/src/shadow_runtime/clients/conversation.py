"""Typed Conversation Service client over the C-005 domain-context boundary.

The Conversation Service owns threads, participants, and messages. The runtime
reads them for intake and context assembly and never writes a domain record.
C-005 revision 6 adds the session-message search the harness uses, so a search
reads only the named session's messages and never another session's (FEAT-004,
Flow 12).
"""

from __future__ import annotations

import httpx
from pydantic import BaseModel, ConfigDict, Field

from shadow_runtime.clients.base import HttpServiceClient
from shadow_runtime.models.domain import ThreadContextRequest, ThreadContextResponse
from shadow_runtime.models.entities import Message

THREAD_CONTEXT_PATH = "/internal/v1/thread-context"
SESSION_SEARCH_PATH = "/internal/v1/session-messages/search"


class SessionMessageSearchRequest(BaseModel):
    """One request for a session's matching messages (C-005 revision 6).

    ``threadId`` names the session; before separate sessions ship, the
    owner-shadow thread is the session (FEAT-004, Flow 12).
    """

    model_config = ConfigDict(extra="forbid")

    threadId: str = Field(min_length=1)
    query: str = Field(min_length=1, max_length=200)
    limit: int = Field(ge=1, le=50)


class SessionMessageSearchResponse(BaseModel):
    """The named session's matching messages, newest first (C-005 revision 6)."""

    model_config = ConfigDict(extra="forbid")

    messages: list[Message] = Field(default_factory=list, max_length=50)


class ConversationClient:
    """Fetch the thread context one turn needs and search its session (C-005)."""

    def __init__(self, base_url: str, http: httpx.AsyncClient, timeout: float) -> None:
        self._http = HttpServiceClient(base_url, http, timeout)

    async def fetch_thread_context(
        self, request: ThreadContextRequest
    ) -> ThreadContextResponse:
        """Return the thread, its participants, messages, and disclosure context."""
        return await self._http.post_model(THREAD_CONTEXT_PATH, request, ThreadContextResponse)

    async def search_session_messages(
        self, request: SessionMessageSearchRequest
    ) -> SessionMessageSearchResponse:
        """Return only the named session's messages that match the query."""
        return await self._http.post_model(
            SESSION_SEARCH_PATH, request, SessionMessageSearchResponse
        )
