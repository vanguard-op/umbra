"""ADK agent construction and the one-turn runner.

Each capability has one named ADK agent built over the Model Gateway adapter.
The runner creates a session in the Redis-backed service, lets ADK drive the
model turn, and reads the typed result back. Instruction and content are
supplied by the turn pipeline; this module holds no instruction text.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from google.adk.agents import LlmAgent
from google.adk.models import LlmRequest
from google.adk.runners import Runner
from google.adk.sessions import BaseSessionService
from google.genai import types

from shadow_runtime.agents.model_gateway_llm import ModelGatewayLlm
from shadow_runtime.clients import ModelGatewayClient
from shadow_runtime.config import GenerationPin, RuntimeCapability, Settings
from shadow_runtime.errors import ModelUnavailable, RateLimited
from shadow_runtime.telemetry.events import Telemetry

APP_NAME = "umbra-shadow-runtime"

AGENT_NAME_BY_CAPABILITY: dict[RuntimeCapability, str] = {
    RuntimeCapability.CONVERSATION: "umbra_conversation",
    RuntimeCapability.MEMORY_EXTRACTION: "umbra_memory_extraction",
    RuntimeCapability.ACTION_PLANNING: "umbra_action_planning",
    RuntimeCapability.TONE: "umbra_tone_preview",
}


@dataclass(frozen=True)
class Generation:
    """The typed outcome of one model call."""

    text: str
    modelVersion: str
    refused: bool


def build_agent(
    *,
    capability: RuntimeCapability,
    model: ModelGatewayLlm,
    instruction: str,
    contents: list[types.Content],
    pin: GenerationPin,
    settings: Settings,
) -> LlmAgent:
    """Build the named ADK agent for one capability turn.

    The callback replaces ADK's assembled request with the runtime's rendered
    instruction, selected data content, and pinned generation parameters. This
    keeps framework identity text out of the prompt and thread content in data
    fields only.
    """

    async def install_turn(
        _callback_context: Any, llm_request: LlmRequest
    ) -> None:
        llm_request.contents = [
            types.Content(role=content.role, parts=list(content.parts or []))
            for content in contents
        ]
        llm_request.config.system_instruction = instruction
        llm_request.config.temperature = pin.temperature
        llm_request.config.top_p = pin.top_p
        llm_request.config.seed = pin.seed
        llm_request.config.max_output_tokens = settings.max_output_tokens
        return None

    return LlmAgent(
        name=AGENT_NAME_BY_CAPABILITY[capability],
        model=model,
        instruction=instruction,
        mode="chat",
        include_contents="none",
        before_model_callback=install_turn,
    )


class ShadowAgentRunner:
    """Run one capability turn through an ADK agent and runner."""

    def __init__(
        self,
        *,
        sessions: BaseSessionService,
        model_gateway: ModelGatewayClient,
        telemetry: Telemetry,
    ) -> None:
        self.sessions = sessions
        self.model_gateway = model_gateway
        self.telemetry = telemetry

    async def generate(
        self,
        *,
        capability: RuntimeCapability,
        instruction: str,
        contents: list[types.Content],
        pin: GenerationPin,
        settings: Settings,
        thread_id: str,
        user_id: str,
        trigger_text: str,
    ) -> Generation:
        """Run the ADK agent for ``capability`` and return its generation."""
        model = ModelGatewayLlm(
            model=pin.model_version,
            capability=capability,
            pin=pin,
            settings=settings,
            gateway=self.model_gateway,
            telemetry=self.telemetry,
        )
        agent = build_agent(
            capability=capability,
            model=model,
            instruction=instruction,
            contents=contents,
            pin=pin,
            settings=settings,
        )
        runner = Runner(app_name=APP_NAME, agent=agent, session_service=self.sessions)

        existing = await self.sessions.get_session(
            app_name=APP_NAME, user_id=user_id, session_id=thread_id
        )
        if existing is None:
            await self.sessions.create_session(
                app_name=APP_NAME,
                user_id=user_id,
                session_id=thread_id,
                state={"threadId": thread_id},
            )

        text = ""
        model_version = pin.model_version
        refused = False
        error_code: str | None = None
        error_message: str | None = None

        async for event in runner.run_async(
            user_id=user_id,
            session_id=thread_id,
            new_message=types.Content(
                role="user", parts=[types.Part(text=trigger_text)]
            ),
        ):
            if event.error_code:
                if event.error_code == "refusal":
                    refused = True
                    if event.model_version:
                        model_version = event.model_version
                    continue
                error_code = event.error_code
                error_message = event.error_message
                continue
            if event.is_final_response():
                if event.model_version:
                    model_version = event.model_version
                event_text = _event_text(event)
                if event_text:
                    text = event_text

        if error_code is not None:
            raise _failure(error_code, error_message)
        if refused:
            return Generation(text="", modelVersion=model_version, refused=True)
        if not text:
            raise ModelUnavailable("The pinned model returned no text.")
        return Generation(text=text, modelVersion=model_version, refused=False)


def _event_text(event: Any) -> str:
    """Read the model text from one ADK event, ignoring internal thoughts."""
    if event.content is None:
        return ""
    return "".join(
        part.text
        for part in event.content.parts or []
        if part.text and not part.thought
    )


def _failure(code: str, message: str | None) -> ModelUnavailable | RateLimited:
    if code == "rate_limited":
        retry_after = int(message) if message and message.isdigit() else None
        return RateLimited("The pinned model is rate limited.", retry_after=retry_after)
    return ModelUnavailable(message or "The pinned model is unavailable.")
