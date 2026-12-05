"""Context assembly: resolve the references a turn may use.

The runtime resolves typed references through the owning services and passes
identifiers to the Model Gateway; it never copies content into the request. A
failed memory or policy lookup degrades the context (FEAT-002, FEAT-005) while
the model and safety calls remain hard dependencies.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from shadow_runtime.clients import ClientFailure, ConversationClient, MemoryClient, PolicyClient
from shadow_runtime.config import RuntimeCapability
from shadow_runtime.models.entities import Message, PolicyDecisionView, ShadowMemory, ThreadView
from shadow_runtime.models.turns import TurnRequest

logger = logging.getLogger("shadow_runtime.turns.context")


@dataclass(frozen=True)
class AssembledContext:
    """Everything a turn may use, held in memory and never persisted."""

    thread: ThreadView
    messages: list[Message]
    memories: list[ShadowMemory] = field(default_factory=list)
    policy_decision: PolicyDecisionView | None = None
    capability: RuntimeCapability = RuntimeCapability.CONVERSATION
    degraded: bool = False


def resolve_capability(request: TurnRequest) -> RuntimeCapability:
    """Return the capability this turn runs.

    C-003 carries no capability selector, so a submitted turn is a conversation
    turn. Extraction and planning branches land with their owning capability
    issues; they cannot be selected until the contract names a selector.
    """
    return RuntimeCapability.CONVERSATION


async def assemble_context(
    request: TurnRequest,
    thread: ThreadView,
    *,
    conversation: ConversationClient,
    memory: MemoryClient,
    policy: PolicyClient,
    memory_limit: int,
) -> AssembledContext:
    """Load messages, memories, and the named policy decision for one turn."""
    messages = await conversation.load_messages(request.threadId)

    memories: list[ShadowMemory] = []
    degraded = False
    if request.context.memoryIds:
        try:
            memories = await memory.resolve(request.context.memoryIds[:memory_limit])
        except ClientFailure:
            # FEAT-002: a memory-store failure continues with no memories rather
            # than fabricating a remembered statement.
            degraded = True
            logger.warning("memory context unavailable")

    decision: PolicyDecisionView | None = None
    if request.context.policyDecisionId:
        try:
            decision = await policy.get_decision(request.context.policyDecisionId)
        except ClientFailure:
            # FEAT-005: a policy-store failure degrades to ask; the turn may still
            # converse, but no action path is opened without the decision.
            degraded = True
            logger.warning("policy context unavailable")

    return AssembledContext(
        thread=thread,
        messages=messages,
        memories=memories,
        policy_decision=decision,
        capability=resolve_capability(request),
        degraded=degraded,
    )
