"""Execute the harness tools a session turn may call (FEAT-004, C-003 rev 10).

The catalog declares five orchestration tools; one turn executes only the read
tools. A search reads the current session's messages through the C-005 session
search and never another session's. A thread read reports a dispatched thread's
state from the friend candidate the thread context carried, so the model can
continue or report that thread instead of proposing a second (C-003 revision 10,
C-005 revision 6, Flow 12).

The runtime has no create, send, or cancel path here: dispatching waits for the
owner's confirmation and the Conversation Service performs it, a run is cancelled
from the Threads sheet, and a handoff reply notifies the owner. A call to one of
those tools returns its declared guarantee and executes nothing.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict, Field

from shadow_runtime.clients import (
    ClientFailure,
    MalformedUpstream,
    ServiceUnavailable,
    UpstreamRejected,
)
from shadow_runtime.clients.conversation import (
    SessionMessageSearchRequest,
    SessionMessageSearchResponse,
)
from shadow_runtime.errors import ConfigurationError, DependencyUnavailable, RateLimited
from shadow_runtime.models.entities import FriendCandidate, Message, ThreadView
from shadow_runtime.tools.errors import (
    ToolCallRejected,
    ToolRejection,
    ToolSchemaError,
)
from shadow_runtime.tools.orchestration import (
    ORCHESTRATION_SCHEMAS_ROOT,
    OrchestrationCatalog,
    OrchestrationTool,
)
from shadow_runtime.tools.schema import validate_arguments

# A search result is context, not a transcript: each matching message keeps its
# opening so several matches fit the turn budget (FEAT-004).
_MESSAGE_BODY_CHARS = 600


class SessionSearchClient(Protocol):
    """The C-005 session search the harness calls."""

    async def search_session_messages(
        self, request: SessionMessageSearchRequest
    ) -> SessionMessageSearchResponse: ...


class HarnessToolCall(BaseModel):
    """One tool the model asked the harness to run."""

    model_config = ConfigDict(extra="forbid")

    tool: str = Field(min_length=1, max_length=64)
    arguments: dict[str, Any] = Field(default_factory=dict)


class HarnessToolResult(BaseModel):
    """One tool outcome the turn returns to the model as data."""

    model_config = ConfigDict(extra="forbid")

    tool: str = Field(min_length=1, max_length=64)
    executed: bool
    data: dict[str, Any] = Field(default_factory=dict)


class HarnessToolbox:
    """Gate and run the declared harness tools for one turn."""

    def __init__(
        self,
        catalog: OrchestrationCatalog,
        conversation: SessionSearchClient,
        *,
        search_limit: int,
        schemas_root: Path | None = None,
    ) -> None:
        self.catalog = catalog
        self.conversation = conversation
        self.search_limit = search_limit
        self._root = (schemas_root or ORCHESTRATION_SCHEMAS_ROOT).resolve()
        self._entries: dict[str, OrchestrationTool] = {
            entry.name: entry for entry in catalog.tools
        }
        self._schemas: dict[str, dict[str, Any]] = {
            entry.name: self._load_schema(entry) for entry in catalog.tools
        }

    async def execute(self, call: HarnessToolCall, *, thread: ThreadView) -> HarnessToolResult:
        """Run one declared tool or return what the declaration guarantees."""
        entry = self._entries.get(call.tool)
        if entry is None:
            raise ToolCallRejected(ToolRejection.UNKNOWN_TOOL, call.tool)
        try:
            validate_arguments(self._schemas[entry.name], call.arguments)
        except ToolSchemaError as exc:
            raise ToolCallRejected(ToolRejection.INVALID_ARGUMENTS, call.tool) from exc

        if not entry.executesInTurn:
            return HarnessToolResult(
                tool=entry.name,
                executed=False,
                data={
                    "scope": entry.scope,
                    "requiresOwnerConfirmation": entry.requiresOwnerConfirmation,
                    "sendsMessage": entry.sendsMessage,
                    "guarantee": entry.description,
                },
            )

        if entry.name == "search_session_messages":
            return await self._search(thread, call.arguments)
        return self._read_thread_status(thread, call.arguments)

    async def _search(
        self, thread: ThreadView, arguments: dict[str, Any]
    ) -> HarnessToolResult:
        """Search only the current session's messages (C-005 revision 6)."""
        limit = max(1, min(int(arguments["limit"]), self.search_limit))
        request = SessionMessageSearchRequest(
            threadId=thread.thread.id,
            query=str(arguments["query"]),
            limit=limit,
        )
        search = getattr(self.conversation, "search_session_messages", None)
        if search is None:
            raise ConfigurationError("The Conversation Service client cannot search a session.")
        try:
            response = await search(request)
        except UpstreamRejected as exc:
            if exc.status == 429 or exc.code == "rate_limited":
                raise RateLimited(
                    "The Conversation Service is rate limited.", retry_after=exc.retry_after
                ) from exc
            raise DependencyUnavailable("The Conversation Service rejected the search.") from exc
        except (ServiceUnavailable, MalformedUpstream) as exc:
            raise DependencyUnavailable("The Conversation Service is unavailable.") from exc
        except ClientFailure as exc:  # pragma: no cover - defensive
            raise DependencyUnavailable("The Conversation Service is unavailable.") from exc

        return HarnessToolResult(
            tool="search_session_messages",
            executed=True,
            data={
                "resultCount": len(response.messages),
                "messages": [_message_datum(message) for message in response.messages],
            },
        )

    def _read_thread_status(
        self, thread: ThreadView, arguments: dict[str, Any]
    ) -> HarnessToolResult:
        """Report a dispatched thread's state from the friend candidate it belongs to."""
        thread_id = str(arguments["threadId"])
        candidate = _candidate_for_thread(thread, thread_id)
        if candidate is None:
            return HarnessToolResult(
                tool="read_thread_status",
                executed=True,
                data={"threadId": thread_id, "found": False},
            )
        return HarnessToolResult(
            tool="read_thread_status",
            executed=True,
            data={"threadId": thread_id, "found": True, **thread_state(candidate)},
        )

    def _load_schema(self, entry: OrchestrationTool) -> dict[str, Any]:
        """Load the closed argument schema the catalog validated for ``entry``."""
        path = (self._root / entry.name / f"{entry.schemaVersion}.json").resolve()
        if self._root not in path.parents:
            raise ConfigurationError(f"Harness tool {entry.name} has an unsafe schema path.")
        try:
            schema = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ConfigurationError(f"Harness tool {entry.name} is missing its schema.") from exc
        if not isinstance(schema, dict):
            raise ConfigurationError(f"Harness tool {entry.name} has a malformed schema.")
        return schema


def _candidate_for_thread(thread: ThreadView, thread_id: str) -> FriendCandidate | None:
    """Return the listed friend whose open thread is ``thread_id``, or ``None``."""
    for candidate in thread.friendCandidates:
        if candidate.openThreadId == thread_id:
            return candidate
    return None


def thread_state(candidate: FriendCandidate) -> dict[str, Any]:
    """Return the dedupe state one friend candidate carries (C-005 revision 6)."""
    return {
        "recipientUserId": candidate.recipientUserId,
        "recipientDisplayName": candidate.recipientDisplayName,
        "openThreadId": candidate.openThreadId,
        "openThreadStatus": candidate.openThreadStatus,
        "openThreadLastMessageAt": (
            None
            if candidate.openThreadLastMessageAt is None
            else candidate.openThreadLastMessageAt.isoformat()
        ),
        "pendingProposalId": candidate.pendingProposalId,
    }


def _message_datum(message: Message) -> dict[str, Any]:
    """Return the allowlisted message fields a search result carries as data."""
    return {
        "id": message.id,
        "senderType": message.senderType,
        "body": message.body[:_MESSAGE_BODY_CHARS],
        "createdAt": message.createdAt.isoformat(),
    }


__all__ = [
    "HarnessToolCall",
    "HarnessToolResult",
    "HarnessToolbox",
    "SessionSearchClient",
    "thread_state",
]
