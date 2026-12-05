"""Pinned-model generation through the Model Gateway (C-004 revision 1).

The caller composes every instruction and every item of content before the call;
the gateway resolves no reference. The runtime sends the active prompt as the
system item and thread content only as user/assistant data items, and never
retries a model call: the gateway owns retries and returns a final typed failure.
"""

from __future__ import annotations

from dataclasses import dataclass

from shadow_runtime.clients import (
    ClientFailure,
    MalformedUpstream,
    ModelGatewayClient,
    ServiceUnavailable,
    UpstreamRejected,
)
from shadow_runtime.config import GenerationPin, RuntimeCapability, Settings
from shadow_runtime.errors import ModelUnavailable, RateLimited
from shadow_runtime.models.capabilities import (
    CapabilityRequest,
    ContentItem,
    ContentRole,
    GenerationOutput,
    GenerationParameters,
    ModelCapability,
)
from shadow_runtime.models.entities import Message
from shadow_runtime.telemetry.events import ModelCallRecord, Telemetry
from shadow_runtime.turns.artifacts import PromptRegistry
from shadow_runtime.turns.context import AssembledContext

MAX_INPUT_ITEMS = 64
MAX_ITEM_TEXT = 32000


@dataclass(frozen=True)
class Generation:
    """The typed outcome of one model call."""

    text: str
    modelVersion: str
    refused: bool


def build_capability_request(
    context: AssembledContext,
    *,
    capability: RuntimeCapability,
    pin: GenerationPin,
    settings: Settings,
    prompts: PromptRegistry,
) -> CapabilityRequest:
    """Compose the C-004 request from the active prompt and typed context."""
    system_prompt = prompts.render(capability, _slot_values(context, capability))
    items = [
        ContentItem(role=ContentRole.SYSTEM, kind="text", text=system_prompt[:MAX_ITEM_TEXT])
    ]

    for message in _selected_messages(context, capability, settings.context_message_limit):
        if len(items) >= MAX_INPUT_ITEMS:
            break
        role = ContentRole.ASSISTANT if message.senderType == "shadow" else ContentRole.USER
        items.append(ContentItem(role=role, kind="text", text=message.body[:MAX_ITEM_TEXT]))

    for memory in context.memories:
        if len(items) >= MAX_INPUT_ITEMS:
            break
        label = f"Memory ({memory.kind}): "
        items.append(
            ContentItem(
                role=ContentRole.USER,
                kind="text",
                text=f"{label}{memory.content}"[:MAX_ITEM_TEXT],
            )
        )

    return CapabilityRequest(
        capability=ModelCapability.GENERATION,
        modelVersion=pin.model_version,
        input=items,
        parameters=GenerationParameters(
            temperature=pin.temperature,
            topP=pin.top_p,
            seed=pin.seed,
            maxOutputTokens=settings.max_output_tokens,
        ),
    )


def _slot_values(
    context: AssembledContext, capability: RuntimeCapability
) -> dict[str, str]:
    """Return the transport-only values every active prompt names."""
    policy_context = (
        f"decision {context.policy_decision_id}"
        if context.policy_decision_id
        else "no decision scopes this turn"
    )
    return {
        "policyContext": policy_context,
        "tone": context.thread.tone,
        "connections": ", ".join(context.connection_ids) or "none",
        "sourceMessageId": context.triggering_message_id,
    }


def _selected_messages(
    context: AssembledContext, capability: RuntimeCapability, limit: int
) -> list[Message]:
    """Select the history each capability may use as data items."""
    trigger = next(
        (item for item in context.messages if item.id == context.triggering_message_id),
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


async def generate(
    context: AssembledContext,
    *,
    capability: RuntimeCapability,
    pin: GenerationPin,
    settings: Settings,
    prompts: PromptRegistry,
    model_gateway: ModelGatewayClient,
    telemetry: Telemetry,
) -> Generation:
    """Run one model call and return its text or typed refusal."""
    request = build_capability_request(
        context,
        capability=capability,
        pin=pin,
        settings=settings,
        prompts=prompts,
    )
    try:
        response = await model_gateway.invoke(request)
    except UpstreamRejected as exc:
        telemetry.model_call_completed(
            ModelCallRecord(
                status="failed",
                capability=capability.value,
                modelVersion=pin.model_version,
                failureClass=exc.code or "rejected",
            )
        )
        if exc.code == "refusal":
            return Generation(text="", modelVersion=pin.model_version, refused=True)
        if exc.status == 429 or exc.code == "rate_limited":
            raise RateLimited(
                "The pinned model is rate limited.", retry_after=exc.retry_after
            ) from exc
        raise ModelUnavailable("The pinned model rejected the turn.") from exc
    except (ServiceUnavailable, MalformedUpstream) as exc:
        telemetry.model_call_completed(
            ModelCallRecord(
                status="failed",
                capability=capability.value,
                modelVersion=pin.model_version,
                failureClass=type(exc).__name__,
            )
        )
        raise ModelUnavailable("The pinned model is unavailable.") from exc
    except ClientFailure as exc:  # pragma: no cover - defensive
        telemetry.model_call_completed(
            ModelCallRecord(
                status="failed",
                capability=capability.value,
                modelVersion=pin.model_version,
                failureClass=type(exc).__name__,
            )
        )
        raise ModelUnavailable("The pinned model call failed.") from exc

    telemetry.model_call_completed(
        ModelCallRecord(
            status="completed",
            capability=capability.value,
            modelVersion=response.modelVersion,
            inputTokens=response.usage.inputTokens,
            outputTokens=response.usage.outputTokens,
            totalTokens=response.usage.totalTokens,
            costMicros=response.cost.amountMicros,
            latencyMs=response.latencyMs,
        )
    )

    output = response.output
    if not isinstance(output, GenerationOutput):
        raise ModelUnavailable("The model returned the wrong capability output.")
    if output.finishReason == "refusal":
        return Generation(text="", modelVersion=response.modelVersion, refused=True)
    return Generation(text=output.text, modelVersion=response.modelVersion, refused=False)
