"""The memory outcome one owner-shadow reply reports (FEAT-002, C-003 revision 4).

A conversation turn on an owner-shadow thread extracts durable memories from the
owner's statement in the same turn that answers it, so the reply can say what
the shadow did with that statement. The turn key is derived from the thread and
the triggering message, so a second turn for the same statement replays the
recorded result: the extraction has to run here, inside the reply turn, rather
than as a follow-up turn.

The reply, its candidate memories, and the outcome are committed as one turn
result by the pipeline. This module only decides the outcome and the candidates;
the Memory Service still owns every stored record.

The outcome is exactly one of the contract's three states, or null when the turn
ran no extraction:

- ``proposed`` when at least one candidate survives the confidence threshold and
  dedupe, so the client has something to confirm;
- ``nothing_extracted`` when extraction returns nothing or keeps nothing,
  including when every candidate falls below the threshold, and when the
  extraction call itself fails: a failed extraction fabricates no candidate and
  the conversation still continues;
- ``limited`` when the memory dependency failed while assembling context, so the
  reply used the owner's profile only.

A vector-index fallback is not ``limited``: the Memory Service answers it with
recent confirmed memories and the runtime sees an ordinary retrieval. Only a
failed memory call reaches the limited outcome.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, replace

from google.adk.sessions import BaseSessionService

from shadow_runtime.clients import ModelGatewayClient
from shadow_runtime.config import RuntimeCapability, Settings
from shadow_runtime.errors import ConfigurationError, ModelUnavailable, RateLimited
from shadow_runtime.memory import ExtractionOutcome, extract_candidates, extraction_failed
from shadow_runtime.models.capabilities import MemoryExtractionDraft
from shadow_runtime.models.turns import MemoryCandidate, MemoryOutcome, TurnRequest
from shadow_runtime.telemetry.events import Telemetry
from shadow_runtime.turns.artifacts import PromptRegistry
from shadow_runtime.turns.context import AssembledContext
from shadow_runtime.turns.generation import generate
from shadow_runtime.turns.validation import response_model_for, validate_generation

logger = logging.getLogger("shadow_runtime.turns.memory")


@dataclass(frozen=True)
class ReplyMemory:
    """What one reply did with the owner statement and the candidates it proposes."""

    outcome: MemoryOutcome | None
    candidates: list[MemoryCandidate]


def runs_extraction(request: TurnRequest, context: AssembledContext) -> bool:
    """Whether this turn answers an owner statement in the owner-shadow conversation.

    Only that turn reports an outcome (FEAT-002). A shadow-to-shadow reply, an
    opening or system message, a tone preview, and every non-conversation
    capability run no extraction and report null.
    """
    return (
        context.capability is RuntimeCapability.CONVERSATION
        and request.senderType == "human"
        and context.thread.thread.kind == "owner_shadow"
    )


async def extract_for_reply(
    request: TurnRequest,
    context: AssembledContext,
    *,
    settings: Settings,
    prompts: PromptRegistry,
    model_gateway: ModelGatewayClient,
    telemetry: Telemetry,
    agent_sessions: BaseSessionService,
) -> ReplyMemory:
    """Extract the owner's statement and return the outcome the reply reports."""
    if not runs_extraction(request, context):
        return ReplyMemory(outcome=None, candidates=[])

    if context.degraded:
        # FEAT-002: the memory store was unavailable, so the reply used the
        # owner's profile only and proposes nothing.
        logger.warning("memory store unavailable; the reply is limited")
        return ReplyMemory(outcome="limited", candidates=[])

    try:
        extraction = await _extract(
            context,
            settings=settings,
            prompts=prompts,
            model_gateway=model_gateway,
            telemetry=telemetry,
            agent_sessions=agent_sessions,
        )
    except ModelUnavailable, RateLimited:
        # FEAT-002 has no fourth state. An extraction that produced no usable
        # draft keeps nothing and never invents a candidate, so the reply says
        # nothing was extracted and the conversation continues.
        logger.warning("memory extraction produced no usable draft")
        return ReplyMemory(outcome="nothing_extracted", candidates=[])

    if extraction.candidates:
        return ReplyMemory(outcome="proposed", candidates=extraction.candidates)
    return ReplyMemory(outcome="nothing_extracted", candidates=[])


async def _extract(
    context: AssembledContext,
    *,
    settings: Settings,
    prompts: PromptRegistry,
    model_gateway: ModelGatewayClient,
    telemetry: Telemetry,
    agent_sessions: BaseSessionService,
) -> ExtractionOutcome:
    """Run the pinned extraction model for the triggering message and filter it."""
    extraction_context = replace(context, capability=RuntimeCapability.MEMORY_EXTRACTION)
    generation = await generate(
        extraction_context,
        capability=RuntimeCapability.MEMORY_EXTRACTION,
        pin=settings.capability_pins.for_capability(RuntimeCapability.MEMORY_EXTRACTION),
        settings=settings,
        prompts=prompts,
        model_gateway=model_gateway,
        telemetry=telemetry,
        agent_sessions=agent_sessions,
    )
    if generation.refused:
        return extraction_failed()

    model = response_model_for(prompts, RuntimeCapability.MEMORY_EXTRACTION)
    draft = validate_generation(generation.text, model=model)
    if not isinstance(draft, MemoryExtractionDraft):
        raise ConfigurationError("The extraction prompt resolved another response model.")

    return extract_candidates(
        draft=draft,
        thread_id=context.thread.thread.id,
        message_id=context.triggering_message_id,
        confidence_threshold=settings.confidence_threshold,
        existing_memories=context.memories,
    )
