"""Process services: clients, session store, artifacts, and the turn pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field

import httpx
import redis.asyncio as redis

from shadow_runtime.agents import RedisAgentSessionService
from shadow_runtime.clients import (
    ConversationClient,
    MemoryClient,
    ModelGatewayClient,
    PolicyClient,
    SafetyClient,
)
from shadow_runtime.config import Settings, verify_adk_pin
from shadow_runtime.sessions.store import RedisProtocol, SessionStore
from shadow_runtime.telemetry.events import Telemetry
from shadow_runtime.tools import load_tool_catalog
from shadow_runtime.turns.artifacts import PromptRegistry, TemplateStore
from shadow_runtime.turns.pipeline import TurnPipeline


@dataclass
class RuntimeServices:
    """The process-wide dependencies one application instance owns."""

    pipeline: TurnPipeline
    redis: RedisProtocol
    http: httpx.AsyncClient | None = field(default=None)

    async def health(self) -> bool:
        """Report whether the session cache answers."""
        try:
            return bool(await self.redis.ping())
        except Exception:
            return False

    async def aclose(self) -> None:
        """Release the HTTP and Redis handles."""
        if self.http is not None:
            await self.http.aclose()
        close = getattr(self.redis, "aclose", None)
        if close is not None:
            await close()


async def build_services(settings: Settings) -> RuntimeServices:
    """Build the process services from validated settings.

    Startup fails when the ADK minor differs from the pin or when an artifact
    manifest is missing or incomplete (``services/shadow-runtime/AGENTS.md``).
    """
    verify_adk_pin()

    prompts = PromptRegistry.load(settings.prompt_manifest_path)
    templates = TemplateStore.load(settings.template_manifest_path)
    tool_catalog = load_tool_catalog(settings.tool_catalog_path)

    http = httpx.AsyncClient(
        limits=httpx.Limits(
            max_connections=settings.service_max_connections,
            max_keepalive_connections=settings.service_max_keepalive_connections,
        )
    )
    redis_client = redis.from_url(
        settings.redis_url.get_secret_value(),
        decode_responses=True,
        max_connections=settings.redis_max_connections,
    )

    conversation = ConversationClient(
        settings.conversation_service_url, http, settings.service_timeout_seconds
    )
    memory = MemoryClient(settings.memory_service_url, http, settings.service_timeout_seconds)
    policy = PolicyClient(settings.policy_engine_url, http, settings.service_timeout_seconds)
    safety = SafetyClient(settings.safety_service_url, http, settings.service_timeout_seconds)
    model_gateway = ModelGatewayClient(
        settings.model_gateway_url, http, settings.service_timeout_seconds
    )

    sessions = SessionStore(
        redis_client,
        session_ttl_seconds=settings.session_ttl_seconds,
        idempotency_ttl_seconds=settings.idempotency_ttl_seconds,
    )
    agent_sessions = RedisAgentSessionService(
        redis_client, ttl_seconds=settings.session_ttl_seconds
    )
    pipeline = TurnPipeline(
        settings=settings,
        conversation=conversation,
        memory=memory,
        policy=policy,
        safety=safety,
        model_gateway=model_gateway,
        sessions=sessions,
        prompts=prompts,
        templates=templates,
        tool_catalog=tool_catalog,
        telemetry=Telemetry(),
        agent_sessions=agent_sessions,
    )
    return RuntimeServices(pipeline=pipeline, redis=redis_client, http=http)
