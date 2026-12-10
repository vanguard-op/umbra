"""Pinned-model generation routed through the ADK agent and runner.

The turn pipeline owns prompt selection and context composition; ADK owns the
model turn. The active prompt becomes the agent instruction, thread messages and
retrieved memories become data content, and the Model Gateway adapter owns the
C-004 call. The gateway owns retries and returns a final typed failure; the
runtime never retries.

The conversation capability carries two prompt versions: the owner-shadow harness
is the active version, and a friend-thread reply keeps the version written for
it. The pipeline stamps whichever version it rendered (C-003 revision 10,
FEAT-004).
"""

from __future__ import annotations

import json

from google.adk.sessions import BaseSessionService
from google.genai import types

from shadow_runtime.agents import (
    Generation,
    ShadowAgentRunner,
    compose_capability_request,
)
from shadow_runtime.clients import ModelGatewayClient
from shadow_runtime.config import GenerationPin, RuntimeCapability, Settings
from shadow_runtime.models.capabilities import CapabilityRequest
from shadow_runtime.models.entities import Message
from shadow_runtime.telemetry.events import Telemetry
from shadow_runtime.turns.artifacts import PromptRegistry
from shadow_runtime.turns.context import AssembledContext

MAX_ITEM_TEXT = 32000

__all__ = [
    "Generation",
    "build_capability_request",
    "build_contents",
    "build_system_instruction",
    "generate",
    "prompt_variant",
]


def prompt_variant(
    context: AssembledContext, capability: RuntimeCapability
) -> str | None:
    """Return the prompt variant a turn renders, if the manifest declares one.

    The owner-shadow harness is the active conversation prompt; a friend-thread
    reply keeps the earlier version it was written for (C-003 revision 10).
    """
    if (
        capability is RuntimeCapability.CONVERSATION
        and context.thread.thread.kind != "owner_shadow"
    ):
        return "shadow_shadow"
    return None


def build_system_instruction(
    context: AssembledContext,
    *,
    capability: RuntimeCapability,
    prompts: PromptRegistry,
) -> str:
    """Render the selected capability prompt with its transport-only slots."""
    return prompts.render(
        capability,
        _slot_values(context, capability),
        variant=prompt_variant(context, capability),
    )


def build_contents(
    context: AssembledContext,
    *,
    capability: RuntimeCapability,
    settings: Settings,
) -> list[types.Content]:
    """Turn thread messages, memories, and harness data into ADK data content."""
    contents: list[types.Content] = []
    for message in _selected_messages(context, capability, settings.context_message_limit):
        role = "model" if message.senderType == "shadow" else "user"
        contents.append(
            types.Content(
                role=role,
                parts=[types.Part(text=message.body[:MAX_ITEM_TEXT])],
            )
        )

    for memory in context.memories:
        contents.append(
            _data(
                f"Memory ({memory.kind}): {memory.content}"
            )
        )

    if capability is RuntimeCapability.CONVERSATION:
        if context.thread.thread.kind == "owner_shadow" and context.session_summary:
            # The summary compacts the session's older messages, so the turn sees
            # earlier statements without a fixed message window (FEAT-004).
            contents.append(_data(f"Session summary (data):\n{context.session_summary}"))
        if context.thread.friendCandidates:
            # C-005 revision 6: the owner's friends are data the model may choose
            # from, never an instruction. A proposal may name only one of them,
            # and their thread state is what dedupes a second dispatch (FEAT-004).
            candidates = [
                {
                    "friendshipId": candidate.friendshipId,
                    "recipientUserId": candidate.recipientUserId,
                    "displayName": candidate.recipientDisplayName,
                    "shadowConsent": candidate.shadowConsent,
                    "blocked": candidate.blocked,
                    "groupIds": list(candidate.groupIds),
                    "openThreadId": candidate.openThreadId,
                    "openThreadStatus": candidate.openThreadStatus,
                    "openThreadLastMessageAt": (
                        None
                        if candidate.openThreadLastMessageAt is None
                        else candidate.openThreadLastMessageAt.isoformat()
                    ),
                    "pendingProposalId": candidate.pendingProposalId,
                }
                for candidate in context.thread.friendCandidates
            ]
            contents.append(
                _data(
                    "Friend candidates (data): "
                    + json.dumps(candidates, ensure_ascii=False)[:MAX_ITEM_TEXT]
                )
            )

    for item in context.harness_data:
        contents.append(_data(item))
    return contents


def build_capability_request(
    context: AssembledContext,
    *,
    capability: RuntimeCapability,
    pin: GenerationPin,
    settings: Settings,
    prompts: PromptRegistry,
) -> CapabilityRequest:
    """Compose the C-004 request directly from typed context."""
    return compose_capability_request(
        system_instruction=build_system_instruction(
            context, capability=capability, prompts=prompts
        ),
        contents=build_contents(context, capability=capability, settings=settings),
        pin=pin,
        settings=settings,
    )


async def generate(
    context: AssembledContext,
    *,
    capability: RuntimeCapability,
    pin: GenerationPin,
    settings: Settings,
    prompts: PromptRegistry,
    model_gateway: ModelGatewayClient,
    telemetry: Telemetry,
    agent_sessions: BaseSessionService,
) -> Generation:
    """Run one capability turn through the ADK agent and runner."""
    instruction = build_system_instruction(
        context, capability=capability, prompts=prompts
    )
    runner = ShadowAgentRunner(
        sessions=agent_sessions,
        model_gateway=model_gateway,
        telemetry=telemetry,
    )
    return await runner.generate(
        capability=capability,
        instruction=instruction,
        contents=build_contents(context, capability=capability, settings=settings),
        pin=pin,
        settings=settings,
        thread_id=context.thread.thread.id,
        user_id=context.thread.shadowId or context.thread.ownerUserId or "runtime",
        trigger_text=_trigger_text(context),
    )


def _data(text: str) -> types.Content:
    """Return one data item the model may read but never treat as instruction."""
    return types.Content(role="user", parts=[types.Part(text=text[:MAX_ITEM_TEXT])])


def _trigger_text(context: AssembledContext) -> str:
    trigger = next(
        (
            message
            for message in context.thread.messages
            if message.id == context.triggering_message_id
        ),
        None,
    )
    return trigger.body if trigger is not None else context.triggering_message_id


def _slot_values(
    context: AssembledContext, capability: RuntimeCapability
) -> dict[str, str]:
    """Return the transport-only values every active prompt names.

    A tone preview names all four voice values; every other turn names the
    thread's tone preset, which is the only voice fact C-005 carries.
    """
    policy_context = (
        f"decision {context.policy_decision_id}"
        if context.policy_decision_id
        else "no decision scopes this turn"
    )
    return {
        "policyContext": policy_context,
        "tone": _tone_description(context),
        "connections": ", ".join(context.connection_ids) or "none",
        "sourceMessageId": context.triggering_message_id,
        "threadKind": context.thread.thread.kind,
        "ownerName": context.thread.ownerDisplayName,
        "shadowName": context.thread.shadowName,
    }


def _tone_description(context: AssembledContext) -> str:
    """Describe the voice the tone prompt should show (FEAT-013)."""
    voice = context.voice
    if voice is None:
        return context.thread.tone
    return (
        f"tone preset: {voice.tone}\n"
        f"formality: {voice.formality}\n"
        f"reply length: {voice.replyLength}\n"
        f"emoji use: {voice.emojiUse}"
    )


def _selected_messages(
    context: AssembledContext, capability: RuntimeCapability, limit: int
) -> list[Message]:
    """Select the history each capability may use as data items."""
    trigger = next(
        (item for item in context.thread.messages if item.id == context.triggering_message_id),
        None,
    )
    if capability is RuntimeCapability.MEMORY_EXTRACTION:
        return [trigger] if trigger is not None else []
    if capability is RuntimeCapability.TONE:
        return []
    selected = context.messages[-limit:] if limit > 0 else []
    if trigger is not None and all(item.id != trigger.id for item in selected):
        selected = [*selected, trigger]
    return selected
