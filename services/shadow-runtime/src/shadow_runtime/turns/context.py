"""Context assembly: resolve the records and references one turn may use.

The runtime reads the thread context, memories, one policy decision, and one
safety classification through the C-005 domain-context boundary. It never copies
owner content into a log or a session record, and it writes no domain record.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime

from shadow_runtime.clients import ClientFailure, MemoryClient
from shadow_runtime.config import RuntimeCapability
from shadow_runtime.models.domain import (
    MemoryRetrievalRequest,
    ThreadContextResponse,
)
from shadow_runtime.models.entities import Message, ShadowMemory, Thread, ThreadView
from shadow_runtime.models.turns import Capability, TonePreviewVoice, TurnRequest

logger = logging.getLogger("shadow_runtime.turns.context")

_CAPABILITIES: dict[Capability, RuntimeCapability] = {
    "conversation": RuntimeCapability.CONVERSATION,
    "memory_extraction": RuntimeCapability.MEMORY_EXTRACTION,
    "action_planning": RuntimeCapability.ACTION_PLANNING,
    "tone_preview": RuntimeCapability.TONE,
}

@dataclass(frozen=True)
class AssembledContext:
    """Everything a turn may use, held in memory and never persisted."""

    thread: ThreadView
    messages: list[Message]
    memories: list[ShadowMemory] = field(default_factory=list)
    capability: RuntimeCapability = RuntimeCapability.CONVERSATION
    policy_decision_id: str | None = None
    connection_ids: list[str] = field(default_factory=list)
    triggering_message_id: str = ""
    degraded: bool = False
    voice: TonePreviewVoice | None = None


def resolve_capability(request: TurnRequest) -> RuntimeCapability:
    """Return the runtime capability the selector names (C-003 revision 1)."""
    return _CAPABILITIES[request.capability]


_PREVIEW_TIME = datetime(1970, 1, 1, tzinfo=UTC)


def preview_context(voice: TonePreviewVoice) -> AssembledContext:
    """Build the threadless context a tone preview is generated from (FEAT-013).

    A preview has no thread, history, memories, policy decision, or
    connections, so the context carries only the four voice values and the
    placeholder identity fields the prompt composer reads. Nothing here is
    persisted, gated as a deliverable, or telemetered.
    """
    view = ThreadView(
        thread=Thread(
            id="tone-preview",
            kind="owner_shadow",
            status="active",
            disclosureState="labeled",
            createdAt=_PREVIEW_TIME,
            lastMessageAt=_PREVIEW_TIME,
        ),
        participants=[],
        messages=[],
        shadowConsent=None,
        friendshipId=None,
        groupIds=[],
        ownerDisplayName="the owner",
        recipientDisplayName=None,
        shadowName="the shadow",
        firstShadowMessage=False,
        shadowId="tone-preview",
        tone=voice.tone,
    )
    return AssembledContext(
        thread=view,
        messages=[],
        capability=RuntimeCapability.TONE,
        triggering_message_id="tone-preview",
        voice=voice,
    )


def assemble_thread_view(response: ThreadContextResponse) -> ThreadView:
    """Build the intake and disclosure view from a C-005 revision 2 thread context.

    The contract carries the consent scope, both display names, the running
    shadow's identity, name, and tone, the first-message flag, and the
    relationship and group scope a policy decision carries back, so the view uses
    them verbatim. A shadow message always names the owner and the agent it
    represents (FEAT-009); there is no generic fallback label.
    """
    return ThreadView(
        thread=response.thread,
        participants=response.participants,
        messages=response.messages,
        shadowConsent=response.shadowConsent,
        friendshipId=response.friendshipId,
        groupIds=list(response.groupIds),
        friendCandidates=list(response.friendCandidates),
        ownerDisplayName=response.ownerDisplayName,
        recipientDisplayName=response.recipientDisplayName,
        shadowName=response.shadowName,
        firstShadowMessage=response.firstShadowMessage,
        shadowId=response.shadowId,
        ownerUserId=_owner_from_participants(response),
        tone=response.shadowTone,
    )


async def assemble_context(
    request: TurnRequest,
    view: ThreadView,
    *,
    memory: MemoryClient,
    memory_limit: int,
) -> AssembledContext:
    """Load the memories the turn context allows from the Memory Service."""
    memories: list[ShadowMemory] = []
    degraded = False
    allowed_ids = request.context.memoryIds
    if allowed_ids and view.shadowId and memory_limit > 0:
        query = _retrieval_query(request, view)
        limit = min(memory_limit, len(allowed_ids), 50)
        try:
            response = await memory.retrieve(
                MemoryRetrievalRequest(
                    shadowId=view.shadowId,
                    threadId=request.threadId,
                    query=query,
                    limit=limit,
                )
            )
        except ClientFailure:
            # FEAT-002: a memory-store failure continues with no memories rather
            # than fabricating a remembered statement.
            degraded = True
            logger.warning("memory context unavailable")
        else:
            allowed = set(allowed_ids)
            memories = [
                entry.memory for entry in response.memories if entry.memory.id in allowed
            ][:memory_limit]

    return AssembledContext(
        thread=view,
        messages=view.messages,
        memories=memories,
        capability=resolve_capability(request),
        policy_decision_id=request.context.policyDecisionId,
        connection_ids=list(request.context.connectionIds or ()),
        triggering_message_id=request.triggeringMessageId,
        degraded=degraded,
    )


def _retrieval_query(request: TurnRequest, view: ThreadView) -> str:
    """Compose the retrieval text from the triggering message without logging it."""
    for message in view.messages:
        if message.id == request.triggeringMessageId and message.body:
            return message.body[:4000]
    return request.threadId


def _owner_from_participants(response: ThreadContextResponse) -> str | None:
    """Return the owner participant, falling back to the first participant."""
    for participant in response.participants:
        if participant.role == "owner":
            return participant.userId
    if response.participants:
        return response.participants[0].userId
    return None
