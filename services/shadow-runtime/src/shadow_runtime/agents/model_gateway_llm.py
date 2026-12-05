"""ADK model adapter over the Model Gateway (C-004 revision 1).

ADK calls this adapter for one model turn. It converts the final ``LlmRequest``
into the typed capability request, invokes the Model Gateway, and returns an
``LlmResponse``. Provider SDKs and credentials never enter the runtime: the
gateway owns the provider call, retries, and pinned model resolution.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Annotated, Any

from google.adk.models import BaseLlm, LlmRequest, LlmResponse
from google.genai import types
from pydantic import ConfigDict, SkipValidation

from shadow_runtime.agents.prompting import compose_capability_request
from shadow_runtime.clients import (
    ClientFailure,
    MalformedUpstream,
    ModelGatewayClient,
    ServiceUnavailable,
    UpstreamRejected,
)
from shadow_runtime.config import GenerationPin, RuntimeCapability, Settings
from shadow_runtime.models.capabilities import GenerationOutput
from shadow_runtime.telemetry.events import ModelCallRecord, Telemetry


class ModelGatewayLlm(BaseLlm):
    """One capability's ADK model, backed by the Model Gateway."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    capability: RuntimeCapability
    pin: GenerationPin
    settings: Settings
    gateway: Annotated[ModelGatewayClient, SkipValidation]
    telemetry: Telemetry

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse]:
        """Run the pinned model once and return its text or typed failure."""
        del stream  # The gateway returns one complete generation per turn.
        request = compose_capability_request(
            system_instruction=_system_text(llm_request.config.system_instruction),
            contents=list(llm_request.contents),
            pin=self.pin,
            settings=self.settings,
        )

        try:
            response = await self.gateway.invoke(request)
        except UpstreamRejected as exc:
            self.telemetry.model_call_completed(
                ModelCallRecord(
                    status="failed",
                    capability=self.capability.value,
                    modelVersion=self.pin.model_version,
                    failureClass=exc.code or "rejected",
                )
            )
            if exc.code == "refusal":
                yield _refusal(pin=self.pin)
                return
            if exc.status == 429 or exc.code == "rate_limited":
                yield LlmResponse(
                    error_code="rate_limited",
                    error_message=str(exc.retry_after or ""),
                )
                return
            yield LlmResponse(
                error_code="model_unavailable",
                error_message="The pinned model rejected the turn.",
            )
            return
        except (ServiceUnavailable, MalformedUpstream) as exc:
            self.telemetry.model_call_completed(
                ModelCallRecord(
                    status="failed",
                    capability=self.capability.value,
                    modelVersion=self.pin.model_version,
                    failureClass=type(exc).__name__,
                )
            )
            yield LlmResponse(
                error_code="model_unavailable",
                error_message="The pinned model is unavailable.",
            )
            return
        except ClientFailure as exc:  # pragma: no cover - defensive
            self.telemetry.model_call_completed(
                ModelCallRecord(
                    status="failed",
                    capability=self.capability.value,
                    modelVersion=self.pin.model_version,
                    failureClass=type(exc).__name__,
                )
            )
            yield LlmResponse(
                error_code="model_unavailable",
                error_message="The pinned model call failed.",
            )
            return

        self.telemetry.model_call_completed(
            ModelCallRecord(
                status="completed",
                capability=self.capability.value,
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
            yield LlmResponse(
                error_code="model_unavailable",
                error_message="The model returned the wrong capability output.",
            )
            return
        if output.finishReason == "refusal":
            yield _refusal(pin=self.pin, model_version=response.modelVersion)
            return

        yield LlmResponse(
            content=types.Content(
                role="model",
                parts=[types.Part(text=output.text)],
            ),
            model_version=response.modelVersion,
            finish_reason=_finish_reason(output.finishReason),
            usage_metadata=types.GenerateContentResponseUsageMetadata(
                prompt_token_count=response.usage.inputTokens,
                candidates_token_count=response.usage.outputTokens,
                total_token_count=response.usage.totalTokens,
            ),
        )


def _system_text(system_instruction: Any) -> str:
    """Extract the instruction text ADK placed on the request."""
    if system_instruction is None:
        return ""
    if isinstance(system_instruction, str):
        return system_instruction
    if isinstance(system_instruction, types.Content):
        return "\n".join(
            part.text for part in system_instruction.parts or [] if part.text
        )
    if isinstance(system_instruction, list):
        return "\n".join(
            part.text for part in system_instruction if getattr(part, "text", None)
        )
    return str(system_instruction)


def _finish_reason(reason: str) -> types.FinishReason:
    if reason == "length":
        return types.FinishReason.MAX_TOKENS
    return types.FinishReason.STOP


def _refusal(
    *, pin: GenerationPin, model_version: str | None = None
) -> LlmResponse:
    return LlmResponse(
        error_code="refusal",
        error_message="",
        model_version=model_version or pin.model_version,
    )
