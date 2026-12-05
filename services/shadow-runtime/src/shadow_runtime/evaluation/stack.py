"""Build the production turn pipeline for one offline scenario.

The hook runs the same ``TurnPipeline`` production serves: prompt registry,
versioned templates, tool catalog, ADK runner, and the C-004 Model Gateway
client. Only the C-005 domain-context sources are replaced with synthetic
scenario data so no owner record or live Conversation Service is needed, and
session state stays in memory for the run (``services/shadow-runtime/AGENTS.md``).
"""

from __future__ import annotations

from typing import Protocol

import httpx
from pydantic import BaseModel

from shadow_runtime.agents import RedisAgentSessionService
from shadow_runtime.clients import ModelGatewayClient, PolicyClient, SafetyClient
from shadow_runtime.config import Settings
from shadow_runtime.models.capabilities import CapabilityRequest, CapabilityResponse
from shadow_runtime.models.domain import (
    MemoryRetrievalRequest,
    MemoryRetrievalResponse,
    PolicyDecisionRequest,
    PolicyDecisionResponse,
    SafetyCheckRequest,
    SafetyCheckResponse,
    ThreadContextRequest,
    ThreadContextResponse,
)
from shadow_runtime.sessions.store import SessionStore
from shadow_runtime.telemetry.events import Telemetry
from shadow_runtime.tools import load_tool_catalog
from shadow_runtime.turns.artifacts import PromptRegistry, TemplateStore
from shadow_runtime.turns.pipeline import TurnPipeline


class ModelGatewayLike(Protocol):
    """The C-004 call the pipeline's ADK runner makes."""

    async def invoke(self, request: CapabilityRequest) -> CapabilityResponse: ...


class PolicyLike(Protocol):
    """The C-005 policy decision a planning turn requests."""

    async def request_decision(
        self, request: PolicyDecisionRequest
    ) -> PolicyDecisionResponse: ...


class SafetyLike(Protocol):
    """The C-005 safety check the delivery gates make."""

    async def check(self, request: SafetyCheckRequest) -> SafetyCheckResponse: ...


class InMemoryRedis:
    """The session surface the store and ADK session service use, in memory."""

    def __init__(self) -> None:
        self.values: dict[str, str] = {}

    async def get(self, key: str) -> str | None:
        return self.values.get(key)

    async def set(self, key: str, value: str, *, ex: int | None = None) -> object:
        del ex
        self.values[key] = value
        return True

    async def delete(self, key: str) -> object:
        self.values.pop(key, None)
        return 1

    async def ping(self) -> bool:
        return True


class ScenarioConversation:
    """Return the synthetic thread context the scenario declares (C-005)."""

    def __init__(self, context: ThreadContextResponse) -> None:
        self._context = context

    async def fetch_thread_context(
        self, request: ThreadContextRequest
    ) -> ThreadContextResponse:
        if request.threadId != self._context.thread.id:
            raise ValueError("the scenario requested another thread")
        return self._context


class EmptyMemory:
    """Return no stored memories; scenarios carry no owner memory records."""

    async def retrieve(self, request: MemoryRetrievalRequest) -> MemoryRetrievalResponse:
        del request
        return MemoryRetrievalResponse(memories=[])


def build_scenario_pipeline(
    settings: Settings,
    context: ThreadContextResponse,
    *,
    model_gateway: ModelGatewayLike | None = None,
    safety: SafetyLike | None = None,
    policy: PolicyLike | None = None,
) -> tuple[TurnPipeline, httpx.AsyncClient | None]:
    """Build the production pipeline around one scenario's thread context.

    Returns the pipeline and the HTTP client it owns, if one was created. The
    caller closes the client after the turn.
    """
    http: httpx.AsyncClient | None = None
    if model_gateway is None or safety is None or policy is None:
        http = httpx.AsyncClient()
    resolved_model_gateway = model_gateway or ModelGatewayClient(
        settings.model_gateway_url, http, settings.service_timeout_seconds
    )
    resolved_safety = safety or SafetyClient(
        settings.safety_service_url, http, settings.service_timeout_seconds
    )
    resolved_policy = policy or PolicyClient(
        settings.policy_engine_url, http, settings.service_timeout_seconds
    )

    redis = InMemoryRedis()
    sessions = SessionStore(
        redis,
        session_ttl_seconds=settings.session_ttl_seconds,
        idempotency_ttl_seconds=settings.idempotency_ttl_seconds,
    )
    pipeline = TurnPipeline(
        settings=settings,
        conversation=ScenarioConversation(context),
        memory=EmptyMemory(),
        policy=resolved_policy,
        safety=resolved_safety,
        model_gateway=resolved_model_gateway,
        sessions=sessions,
        prompts=PromptRegistry.load(settings.prompt_manifest_path),
        templates=TemplateStore.load(settings.template_manifest_path),
        tool_catalog=load_tool_catalog(settings.tool_catalog_path),
        telemetry=Telemetry(),
        agent_sessions=RedisAgentSessionService(
            redis, ttl_seconds=settings.session_ttl_seconds
        ),
    )
    return pipeline, http


def safe_json(model: BaseModel) -> dict[str, object]:
    """Dump a typed result for the harness boundary without losing enums."""
    return model.model_dump(mode="json", exclude_none=True)
