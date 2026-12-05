"""Pinned-model generation through the Model Gateway (C-004).

The runtime sends one capability invocation and never retries it; the gateway
owns retries and returns a final typed failure. The Model Gateway receives
typed references, never copied message or memory text.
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
from shadow_runtime.errors import ModelUnavailable
from shadow_runtime.models.capabilities import (
    CapabilityRequest,
    GenerationOutput,
    GenerationParameters,
    InputReference,
    ModelCapability,
)
from shadow_runtime.telemetry.events import ModelCallRecord, Telemetry
from shadow_runtime.turns.artifacts import PromptRegistry, TemplateStore
from shadow_runtime.turns.context import AssembledContext

MAX_INPUT_REFERENCES = 64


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
    templates: TemplateStore,
) -> CapabilityRequest:
    """Build the C-004 request from identifiers only."""
    references: list[InputReference] = [
        InputReference(kind="prompt", id=prompts.reference(capability)),
        InputReference(kind="template", id=templates.reference("message_label")),
    ]

    remaining = MAX_INPUT_REFERENCES - len(references)
    memory_ids = [memory.id for memory in context.memories][: settings.context_memory_limit]
    for memory_id in memory_ids[:remaining]:
        references.append(InputReference(kind="memory", id=memory_id))
    remaining = MAX_INPUT_REFERENCES - len(references)

    message_ids = [message.id for message in context.messages]
    if settings.context_message_limit and remaining > 0:
        limit = min(len(message_ids), settings.context_message_limit, remaining)
        if limit:
            for message_id in message_ids[-limit:]:
                references.append(InputReference(kind="message", id=message_id))

    return CapabilityRequest(
        capability=ModelCapability.GENERATION,
        modelVersion=pin.model_version,
        inputReferences=references,
        parameters=GenerationParameters(
            temperature=pin.temperature,
            topP=pin.top_p,
            seed=pin.seed,
            maxOutputTokens=settings.max_output_tokens,
        ),
    )


async def generate(
    context: AssembledContext,
    *,
    capability: RuntimeCapability,
    pin: GenerationPin,
    settings: Settings,
    prompts: PromptRegistry,
    templates: TemplateStore,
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
        templates=templates,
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
