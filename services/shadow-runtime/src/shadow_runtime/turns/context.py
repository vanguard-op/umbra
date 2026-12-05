"""Context assembly: resolve the records and references one turn may use.

The runtime reads the thread context, memories, one policy decision, and one
safety classification through the C-005 domain-context boundary. It never copies
owner content into a log or a session record, and it writes no domain record.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from shadow_runtime.clients import ClientFailure, MemoryClient
from shadow_runtime.config import RuntimeCapability
from shadow_runtime.errors import ConfigurationError
from shadow_runtime.models.domain import (
    MemoryRetrievalRequest,
    ThreadContextEnvelope,
)
from shadow_runtime.models.entities import Message, ShadowMemory, ThreadView
from shadow_runtime.models.turns import Capability, TurnRequest

logger = logging.getLogger("shadow_runtime.turns.context")

_CAPABILITIES: dict[Capability, RuntimeCapability] = {
    "conversation": RuntimeCapability.CONVERSATION,
    "memory_extraction": RuntimeCapability.MEMORY_EXTRACTION,
    "action_planning": RuntimeCapability.ACTION_PLANNING,
    "tone_preview": RuntimeCapability.TONE,
}

_DISCLOSURE_CAPABILITIES = frozenset(
    {RuntimeCapability.CONVERSATION, RuntimeCapability.TONE}
)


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


def resolve_capability(request: TurnRequest) -> RuntimeCapability:
    """Return the runtime capability the selector names (C-003 revision 1)."""
    return _CAPABILITIES[request.capability]


def assemble_thread_view(
    response: ThreadContextEnvelope,
    *,
    capability: RuntimeCapability,
) -> ThreadView:
    """Build the intake and disclosure view from a C-005 thread context.

    Consent, display names, the running shadow, and the first-message flag are
    not C-005 members. The Conversation Service may return them as enrichment;
    when it does not, the runtime derives the shadow, owner, and first-message
    state from the participants and history. A disclosure-capable turn without
    display names is a configuration error, because a shadow message must name
    the owner it represents (FEAT-009).
    """
    shadow_id = response.shadowId or _shadow_from_history(response.messages)
    owner_user_id = response.ownerUserId or _owner_from_participants(response)
    first_shadow_message = (
        response.firstShadowMessage
        if response.firstShadowMessage is not None
        else not any(message.senderType == "shadow" for message in response.messages)
    )

    owner_display_name = response.ownerDisplayName
    shadow_name = response.shadowName
    if capability in _DISCLOSURE_CAPABILITIES and not (owner_display_name and shadow_name):
        raise ConfigurationError("The thread context carries no display names for disclosure.")

    return ThreadView(
        thread=response.thread,
        participants=response.participants,
        messages=response.messages,
        shadowConsent=response.shadowConsent,
        ownerDisplayName=owner_display_name or "the owner",
        shadowName=shadow_name or "the shadow",
        firstShadowMessage=first_shadow_message,
        shadowId=shadow_id,
        ownerUserId=owner_user_id,
        tone=response.tone or "plain",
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


def _shadow_from_history(messages: list[Message]) -> str | None:
    """Return the shadow that last spoke in the thread, when one did."""
    for message in reversed(messages):
        if message.senderShadowId:
            return message.senderShadowId
    return None


def _owner_from_participants(response: ThreadContextEnvelope) -> str | None:
    """Return the owner participant, falling back to the first participant."""
    for participant in response.participants:
        if participant.role == "owner":
            return participant.userId
    if response.participants:
        return response.participants[0].userId
    return None
