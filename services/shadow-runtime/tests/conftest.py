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
from shadow_runtime.clients.conversation import (  # noqa: E402
    SessionMessageSearchResponse,
)
from shadow_runtime.config import Settings  # noqa: E402
from shadow_runtime.models.capabilities import (  # noqa: E402
    CapabilityRequest,
    CapabilityResponse,
    Cost,
    GenerationOutput,
    Usage,
)
from shadow_runtime.models.domain import (  # noqa: E402
    MemoryRetrievalResponse,
    PolicyDecisionResponse,
    RetrievedMemory,
    SafetyCheckResponse,
    ThreadContextRequest,
    ThreadContextResponse,
)
from shadow_runtime.models.entities import (  # noqa: E402
    FriendCandidate,
    Message,
    ShadowMemory,
    Thread,
    ThreadParticipant,
)
from shadow_runtime.sessions.store import SessionStore  # noqa: E402
from shadow_runtime.telemetry.events import Telemetry  # noqa: E402
from shadow_runtime.tools import load_tool_catalog  # noqa: E402
from shadow_runtime.turns.artifacts import (  # noqa: E402
    PromptRegistry,
    TemplateStore,
)
from shadow_runtime.turns.pipeline import TurnPipeline  # noqa: E402

CREATED_AT = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)
OWNER_NAME = "Dana Whitfield"
RECIPIENT_NAME = "Sam Okafor"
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
    """Returns one C-005 thread context and session search without a socket."""

    def __init__(self) -> None:
        self.context = make_thread_context()
        self.calls = 0
        self.last_request: ThreadContextRequest | None = None
        self.search_results: list[Message] = []
        self.search_calls = 0
        self.search_requests: list = []
        self.search_fail = False

    async def fetch_thread_context(
        self, request: ThreadContextRequest
    ) -> ThreadContextResponse:
        self.calls += 1
        self.last_request = request
        return self.context

    async def search_session_messages(self, request):
        self.search_calls += 1
        self.search_requests.append(request)
        if self.search_fail:
            raise ServiceUnavailable()
        return SessionMessageSearchResponse(messages=list(self.search_results))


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
        self.calls = 0
        self.last_request = None

    async def retrieve(self, request) -> MemoryRetrievalResponse:
        self.calls += 1
        self.last_request = request
        if self.fail:
            raise ServiceUnavailable()
        return MemoryRetrievalResponse(
            memories=[RetrievedMemory(memory=memory, relevance=0.9) for memory in self.memories]
        )


class FakePolicyClient:
    """Returns one C-005 policy decision or raises an unavailable error."""

    def __init__(self) -> None:
        self.decision = PolicyDecisionResponse(
            decisionId="decision_1",
            decision="allow",
            reason="default allow",
            evaluatedAt=CREATED_AT,
            approvalWindowMinutes=1440,
        )
        self.fail = False
        self.calls = 0
        self.last_request = None

    async def request_decision(self, request) -> PolicyDecisionResponse:
        self.calls += 1
        self.last_request = request
        if self.fail:
            raise ServiceUnavailable()
        return self.decision


class FakeSafetyClient:
    """Returns a C-005 classification without sending text anywhere."""

    def __init__(self) -> None:
        self.decision = "allow"
        self.severity = 0.05
        self.fail = False
        self.calls = 0
        self.last_text = ""

    async def check(self, request) -> SafetyCheckResponse:
        self.calls += 1
        self.last_text = request.body
        if self.fail:
            raise ServiceUnavailable()
        return SafetyCheckResponse(
            decision=self.decision,
            riskCategory="none",
            severity=self.severity,
            rationale="",
            checkedAt=CREATED_AT,
        )


class FakeModelGateway:
    """Returns one C-004 response or a typed failure, counting invocations.

    A turn can call more than one capability (an owner statement also runs
    memory extraction), so output and failures may be set per runtime
    capability; the plain attributes stay the default. The harness runs several
    conversation steps in one turn, so a capability may carry a sequence of
    outputs consumed in call order.
    """

    def __init__(self) -> None:
        self.text = json.dumps(
            {
                "body": "Tuesday at 10 works for both of us.",
                "intent": "confirmation",
                "confidence": 0.93,
            }
        )
        self.texts: dict[str, str] = {}
        self.sequences: dict[str, list[str]] = {}
        self.finish_reason = "stop"
        self.finish_reasons: dict[str, str] = {}
        self.fail = False
        self.error: Exception | None = None
        self.errors: dict[str, Exception] = {}
        self.calls = 0
        self.capabilities: list[str] = []
        self.requests: list[CapabilityRequest] = []
        self.last_request: CapabilityRequest | None = None

    async def invoke(self, request: CapabilityRequest) -> CapabilityResponse:
        self.calls += 1
        self.last_request = request
        self.requests.append(request)
        capability = _capability_of(request)
        self.capabilities.append(capability)
        error = self.errors.get(capability, self.error)
        if error is not None:
            raise error
        if self.fail:
            raise ServiceUnavailable()
        return CapabilityResponse(
            capability="generation",
            modelVersion="gemini-2.5-pro-001",
            output=GenerationOutput(
                kind="generation",
                text=self._text_for(capability),
                finishReason=self.finish_reasons.get(capability, self.finish_reason),
            ),
            usage=Usage(inputTokens=120, outputTokens=30, totalTokens=150),
            cost=Cost(currency="USD", amountMicros=420),
            latencyMs=880,
        )

    def _text_for(self, capability: str) -> str:
        """Return the step output for ``capability``, consuming a sequence first."""
        sequence = self.sequences.get(capability)
        if sequence:
            return sequence.pop(0) if len(sequence) > 1 else sequence[0]
        return self.texts.get(capability, self.text)


def _capability_of(request: CapabilityRequest) -> str:
    """Read the runtime capability from the rendered prompt header."""
    system = next((item.text for item in request.input if item.role == "system"), "")
    for name in ("conversation", "memory_extraction", "action_planning", "tone"):
        if f"{name}@" in system:
            return name
    return "conversation"


def make_thread_context(
    *,
    kind: str = "shadow_shadow",
    status: str = "active",
    consent: str | None = "persistent",
    first_shadow_message: bool = True,
    friendship_id: str | None = "friendship_1",
    group_ids: list[str] | None = None,
    friend_candidates: list[FriendCandidate] | None = None,
) -> ThreadContextResponse:
    """Build one C-005 revision 5 thread context with its disclosure and scope fields."""
    return ThreadContextResponse(
        thread=Thread(
            id="thread_1",
            kind=kind,
            status=status,
            disclosureState="labeled",
            createdAt=CREATED_AT,
            lastMessageAt=CREATED_AT,
        ),
        participants=[
            ThreadParticipant(
                id="participant_1",
                threadId="thread_1",
                userId="user_1",
                role="owner",
                joinedAt=CREATED_AT,
            ),
            ThreadParticipant(
                id="participant_2",
                threadId="thread_1",
                userId="user_2",
                role="recipient",
                joinedAt=CREATED_AT,
            ),
        ],
        messages=[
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
        ],
        ownerDisplayName=OWNER_NAME,
        recipientDisplayName=RECIPIENT_NAME,
        shadowConsent=consent,
        friendshipId=friendship_id,
        groupIds=["group_1"] if group_ids is None else group_ids,
        friendCandidates=list(friend_candidates or []),
        shadowId="shadow_1",
        shadowName=SHADOW_NAME,
        shadowTone="plain",
        firstShadowMessage=first_shadow_message,
        generatedAt=CREATED_AT,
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
