"""Shared fixtures for the Shadow Runtime foundation.

No test opens a socket or reaches a live service. Settings are constructed
directly, clients are fakes, and Redis is an in-memory double that keeps the same
key/value shape the real store uses.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

_PACKAGE_ROOT = Path(__file__).resolve().parents[1]
_SRC = _PACKAGE_ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

_PINS = {
    capability: {
        "provider": "google",
        "model_version": "gemini-2.5-pro",
        "temperature": 0.4,
        "top_p": 0.95,
        "seed": 7,
    }
    for capability in ("conversation", "memory_extraction", "action_planning", "tone")
}
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("MODEL_GATEWAY_URL", "http://model-gateway.test")
os.environ.setdefault("MEMORY_SERVICE_URL", "http://memory.test")
os.environ.setdefault("POLICY_ENGINE_URL", "http://policy.test")
os.environ.setdefault("CONVERSATION_SERVICE_URL", "http://conversation.test")
os.environ.setdefault("SAFETY_SERVICE_URL", "http://safety.test")
os.environ.setdefault("CAPABILITY_PINS", json.dumps(_PINS))

import pytest  # noqa: E402

from shadow_runtime.bootstrap import RuntimeServices  # noqa: E402
from shadow_runtime.clients import ServiceUnavailable  # noqa: E402
from shadow_runtime.config import Settings  # noqa: E402
from shadow_runtime.models.capabilities import (  # noqa: E402
    CapabilityRequest,
    CapabilityResponse,
    Cost,
    GenerationOutput,
    Usage,
)
from shadow_runtime.models.entities import (  # noqa: E402
    Message,
    PolicyDecisionView,
    SafetyClassification,
    ShadowMemory,
    Thread,
    ThreadView,
)
from shadow_runtime.sessions.store import SessionStore  # noqa: E402
from shadow_runtime.telemetry.events import Telemetry  # noqa: E402
from shadow_runtime.turns.artifacts import (  # noqa: E402
    PromptRegistry,
    TemplateStore,
    load_tool_catalog,
)
from shadow_runtime.turns.pipeline import TurnPipeline  # noqa: E402

CREATED_AT = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)
OWNER_NAME = "Dana Whitfield"
SHADOW_NAME = "Dana's shadow"


class FakeRedis:
    """In-memory stand-in for the session and idempotency keys."""

    def __init__(self) -> None:
        self.values: dict[str, str] = {}
        self.ttls: dict[str, int | None] = {}
        self.reachable = True

    async def get(self, key: str) -> str | None:
        return self.values.get(key)

    async def set(self, key: str, value: str, *, ex: int | None = None) -> object:
        self.values[key] = value
        self.ttls[key] = ex
        return True

    async def delete(self, key: str) -> object:
        self.values.pop(key, None)
        return 1

    async def ping(self) -> bool:
        return self.reachable

    async def aclose(self) -> None:
        return None


class FakeConversationClient:
    """Returns one thread view and message history without a socket."""

    def __init__(self) -> None:
        self.thread = make_thread_view()
        self.messages = [
            Message(
                id="msg_1",
                threadId="thread_1",
                senderType="human",
                senderUserId="user_1",
                body="Can we do Tuesday at 10?",
                disclosureLabel="human",
                status="sent",
                createdAt=CREATED_AT,
            )
        ]
        self.calls = 0

    async def load_thread(self, thread_id: str) -> ThreadView:
        self.calls += 1
        return self.thread

    async def load_messages(self, thread_id: str) -> list[Message]:
        return self.messages


class FakeMemoryClient:
    """Returns configured memories or raises an unavailable error."""

    def __init__(self) -> None:
        self.memories = [
            ShadowMemory(
                id="mem_1",
                shadowId="shadow_1",
                kind="preference",
                content="Prefers morning meetings.",
                sourceThreadId="thread_1",
                confidence=0.95,
                status="active",
                createdAt=CREATED_AT,
                updatedAt=CREATED_AT,
            )
        ]
        self.fail = False

    async def resolve(self, ids: list[str]) -> list[ShadowMemory]:
        if self.fail:
            raise ServiceUnavailable()
        return self.memories


class FakePolicyClient:
    """Returns one decision or raises an unavailable error."""

    def __init__(self) -> None:
        self.decision = PolicyDecisionView(
            id="decision_1",
            decision="allow",
            actionCategory="scheduling",
            reason="default allow",
        )
        self.fail = False

    async def get_decision(self, decision_id: str) -> PolicyDecisionView:
        if self.fail:
            raise ServiceUnavailable()
        return self.decision


class FakeSafetyClient:
    """Returns a classification without sending text anywhere."""

    def __init__(self) -> None:
        self.classification = SafetyClassification(severity=0.05)
        self.fail = False
        self.calls = 0
        self.last_text = ""

    async def classify(self, request) -> SafetyClassification:
        self.calls += 1
        self.last_text = request.text
        if self.fail:
            raise ServiceUnavailable()
        return self.classification


class FakeModelGateway:
    """Returns one C-004 response or a typed failure, counting invocations."""

    def __init__(self) -> None:
        self.text = json.dumps(
            {
                "body": "Tuesday at 10 works for both of us.",
                "intent": "confirmation",
                "confidence": 0.93,
            }
        )
        self.finish_reason = "stop"
        self.fail = False
        self.calls = 0
        self.last_request: CapabilityRequest | None = None

    async def invoke(self, request: CapabilityRequest) -> CapabilityResponse:
        self.calls += 1
        self.last_request = request
        if self.fail:
            raise ServiceUnavailable()
        return CapabilityResponse(
            capability="generation",
            modelVersion="gemini-2.5-pro-001",
            output=GenerationOutput(
                kind="generation", text=self.text, finishReason=self.finish_reason
            ),
            usage=Usage(inputTokens=120, outputTokens=30, totalTokens=150),
            cost=Cost(currency="USD", amountMicros=420),
            latencyMs=880,
        )


def make_thread_view(
    *,
    kind: str = "shadow_shadow",
    status: str = "active",
    consent: str | None = "persistent",
    first_shadow_message: bool = False,
) -> ThreadView:
    """Build one thread view with the entity fields the contract declares."""
    return ThreadView(
        thread=Thread(
            id="thread_1",
            kind=kind,
            status=status,
            disclosureState="labeled",
            createdAt=CREATED_AT,
            lastMessageAt=CREATED_AT,
        ),
        shadowConsent=consent,
        ownerDisplayName=OWNER_NAME,
        shadowName=SHADOW_NAME,
        firstShadowMessage=first_shadow_message,
    )


def make_settings(**overrides) -> Settings:
    """Build settings with complete pins and non-secret test endpoints."""
    values = {
        "redis_url": "redis://localhost:6379/0",
        "model_gateway_url": "http://model-gateway.test",
        "memory_service_url": "http://memory.test",
        "policy_engine_url": "http://policy.test",
        "conversation_service_url": "http://conversation.test",
        "safety_service_url": "http://safety.test",
        "capability_pins": _PINS,
        "environment": "test",
        "build_version": "test-build",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


@pytest.fixture
def settings() -> Settings:
    return make_settings()


@pytest.fixture
def fake_redis() -> FakeRedis:
    return FakeRedis()


@pytest.fixture
def conversation() -> FakeConversationClient:
    return FakeConversationClient()


@pytest.fixture
def memory() -> FakeMemoryClient:
    return FakeMemoryClient()


@pytest.fixture
def policy() -> FakePolicyClient:
    return FakePolicyClient()


@pytest.fixture
def safety() -> FakeSafetyClient:
    return FakeSafetyClient()


@pytest.fixture
def model_gateway() -> FakeModelGateway:
    return FakeModelGateway()


@pytest.fixture
def prompts() -> PromptRegistry:
    return PromptRegistry.load(
        _PACKAGE_ROOT / "src" / "shadow_runtime" / "prompts" / "manifest.json"
    )


@pytest.fixture
def templates() -> TemplateStore:
    return TemplateStore.load(
        _PACKAGE_ROOT / "src" / "shadow_runtime" / "templates" / "manifest.json"
    )


@pytest.fixture
def tool_catalog():
    return load_tool_catalog(_PACKAGE_ROOT / "src" / "shadow_runtime" / "tools" / "catalog.json")


@pytest.fixture
def pipeline(
    settings,
    fake_redis,
    conversation,
    memory,
    policy,
    safety,
    model_gateway,
    prompts,
    templates,
    tool_catalog,
) -> TurnPipeline:
    return TurnPipeline(
        settings=settings,
        conversation=conversation,
        memory=memory,
        policy=policy,
        safety=safety,
        model_gateway=model_gateway,
        sessions=SessionStore(
            fake_redis,
            session_ttl_seconds=settings.session_ttl_seconds,
            idempotency_ttl_seconds=settings.idempotency_ttl_seconds,
        ),
        prompts=prompts,
        templates=templates,
        tool_catalog=tool_catalog,
        telemetry=Telemetry(),
    )


@pytest.fixture
def services(pipeline, fake_redis) -> RuntimeServices:
    return RuntimeServices(pipeline=pipeline, redis=fake_redis)
