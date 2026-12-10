"""Typed client behavior against recorded responses (C-004, C-005)."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

from shadow_runtime.clients import MalformedUpstream, ServiceUnavailable, UpstreamRejected
from shadow_runtime.clients.conversation import (
    ConversationClient,
    SessionMessageSearchRequest,
)
from shadow_runtime.clients.memory import MemoryClient
from shadow_runtime.clients.model_gateway import ModelGatewayClient
from shadow_runtime.clients.policy import PolicyClient
from shadow_runtime.clients.safety import SafetyClient
from shadow_runtime.models.capabilities import (
    CapabilityRequest,
    ContentItem,
    GenerationParameters,
)
from shadow_runtime.models.domain import (
    MemoryRetrievalRequest,
    PolicyDecisionRequest,
    PolicyDecisionScope,
    ProposedAction,
    SafetyCheckRequest,
    ThreadContextRequest,
)

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "conversation"
NOW = datetime(2026, 12, 5, 9, 0, tzinfo=UTC)


def request() -> CapabilityRequest:
    return CapabilityRequest(
        capability="generation",
        modelVersion="gemini-2.5-pro",
        input=[ContentItem(role="system", kind="text", text="conversation@v1")],
        parameters=GenerationParameters(temperature=0.4, topP=0.95, seed=7, maxOutputTokens=256),
    )


def client_for(handler) -> ModelGatewayClient:
    http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return ModelGatewayClient("https://model-gateway.internal", http, 2.0)


async def test_invoke_posts_to_the_c004_path_and_parses_the_response():
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json=json.loads((FIXTURES / "success.json").read_text()))

    response = await client_for(handler).invoke(request())

    assert seen["path"] == "/internal/v1/capabilities"
    assert seen["body"]["input"][0]["role"] == "system"
    assert seen["body"]["input"][0]["kind"] == "text"
    assert "inputReferences" not in seen["body"]
    assert response.modelVersion == "gemini-2.5-pro-001"
    assert response.output.kind == "generation"


async def test_refusal_maps_to_a_typed_upstream_rejection():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(422, json=json.loads((FIXTURES / "refusal.json").read_text()))

    with pytest.raises(UpstreamRejected) as failure:
        await client_for(handler).invoke(request())

    assert failure.value.code == "refusal"


async def test_server_error_maps_to_service_unavailable():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"code": "model_unavailable"})

    with pytest.raises(ServiceUnavailable):
        await client_for(handler).invoke(request())


async def test_rate_limit_carries_retry_after():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            429,
            headers={"Retry-After": "12"},
            json={"code": "rate_limited"},
        )

    with pytest.raises(UpstreamRejected) as failure:
        await client_for(handler).invoke(request())

    assert failure.value.status == 429
    assert failure.value.retry_after == 12


async def test_malformed_body_maps_to_malformed_upstream():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"capability": "generation"})

    with pytest.raises(MalformedUpstream):
        await client_for(handler).invoke(request())


# --- C-005 domain-context boundary -------------------------------------------


def _http(handler) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


async def test_thread_context_posts_the_c005_request_and_parses_the_response():
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "thread": {
                    "id": "thread_1",
                    "kind": "owner_shadow",
                    "status": "active",
                    "disclosureState": "labeled",
                    "createdAt": NOW.isoformat(),
                    "lastMessageAt": NOW.isoformat(),
                },
                "participants": [],
                "messages": [],
                "ownerDisplayName": "Dana Whitfield",
                "recipientDisplayName": None,
                "shadowConsent": None,
                "friendshipId": None,
                "groupIds": [],
                "shadowId": "shadow_1",
                "shadowName": "Dana's shadow",
                "shadowTone": "plain",
                "firstShadowMessage": True,
                "generatedAt": NOW.isoformat(),
            },
        )

    response = await ConversationClient(
        "https://domain.internal", _http(handler), 2.0
    ).fetch_thread_context(ThreadContextRequest(threadId="thread_1", messageLimit=20))

    assert seen["path"] == "/internal/v1/thread-context"
    assert seen["body"] == {"threadId": "thread_1", "messageLimit": 20}
    assert response.thread.id == "thread_1"
    assert response.ownerDisplayName == "Dana Whitfield"
    assert response.shadowName == "Dana's shadow"
    assert response.shadowTone == "plain"
    assert response.firstShadowMessage is True
    assert response.friendshipId is None
    assert response.groupIds == []


async def test_thread_context_missing_a_disclosure_field_is_malformed():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "thread": {
                    "id": "thread_1",
                    "kind": "owner_shadow",
                    "status": "active",
                    "disclosureState": "labeled",
                    "createdAt": NOW.isoformat(),
                    "lastMessageAt": NOW.isoformat(),
                },
                "participants": [],
                "messages": [],
                "recipientDisplayName": None,
                "shadowConsent": None,
                "friendshipId": None,
                "groupIds": [],
                "shadowId": "shadow_1",
                "shadowName": "Dana's shadow",
                "shadowTone": "plain",
                "firstShadowMessage": True,
                "generatedAt": NOW.isoformat(),
            },
        )

    with pytest.raises(MalformedUpstream):
        await ConversationClient(
            "https://domain.internal", _http(handler), 2.0
        ).fetch_thread_context(ThreadContextRequest(threadId="thread_1", messageLimit=20))



async def test_session_search_posts_the_c005_request_and_reads_the_messages():
    """C-005 revision 6: a search names one session and parses its messages."""
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "messages": [
                    {
                        "id": "msg_1",
                        "threadId": "thread_1",
                        "senderType": "human",
                        "senderUserId": "user_1",
                        "body": "The anniversary dinner is on the 14th.",
                        "disclosureLabel": "human",
                        "status": "sent",
                        "createdAt": NOW.isoformat(),
                    }
                ]
            },
        )

    response = await ConversationClient(
        "https://domain.internal", _http(handler), 2.0
    ).search_session_messages(
        SessionMessageSearchRequest(threadId="thread_1", query="anniversary", limit=5)
    )

    assert seen["path"] == "/internal/v1/session-messages/search"
    assert seen["body"] == {"threadId": "thread_1", "query": "anniversary", "limit": 5}
    assert [message.id for message in response.messages] == ["msg_1"]


async def test_session_search_response_outside_the_shape_is_malformed():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"messages": [{"id": "msg_1"}]})

    with pytest.raises(MalformedUpstream):
        await ConversationClient(
            "https://domain.internal", _http(handler), 2.0
        ).search_session_messages(
            SessionMessageSearchRequest(threadId="thread_1", query="coffee", limit=5)
        )

async def test_memory_retrieval_posts_the_c005_request():
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"memories": []})

    response = await MemoryClient("https://domain.internal", _http(handler), 2.0).retrieve(
        MemoryRetrievalRequest(
            shadowId="shadow_1", threadId="thread_1", query="Tuesday at 10", limit=5
        )
    )

    assert seen["path"] == "/internal/v1/memories/retrieve"
    assert seen["body"]["shadowId"] == "shadow_1"
    assert seen["body"]["limit"] == 5
    assert response.memories == []


async def test_policy_decision_posts_the_c005_request():
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "decisionId": "decision_1",
                "decision": "ask",
                "reason": "spend above limit",
                "evaluatedAt": NOW.isoformat(),
            },
        )

    response = await PolicyClient("https://domain.internal", _http(handler), 2.0).request_decision(
        PolicyDecisionRequest(
            ownerUserId="user_1",
            actorShadowId="shadow_1",
            threadId="thread_1",
            scope=PolicyDecisionScope(friendshipId="friendship_1", groupIds=["group_1"]),
            proposedAction=ProposedAction(
                category="scheduling",
                targetService="calendar",
                description="Book Tuesday at 10.",
                riskLevel="low",
                costCents=0,
            ),
        )
    )

    assert seen["path"] == "/internal/v1/policy-decisions"
    assert seen["body"]["scope"] == {"friendshipId": "friendship_1", "groupIds": ["group_1"]}
    assert seen["body"]["proposedAction"]["category"] == "scheduling"
    assert response.decision == "ask"


async def test_safety_check_posts_the_c005_request():
    seen: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "decision": "allow",
                "riskCategory": "none",
                "severity": 0.01,
                "rationale": "",
                "checkedAt": NOW.isoformat(),
            },
        )

    response = await SafetyClient("https://domain.internal", _http(handler), 2.0).check(
        SafetyCheckRequest(
            threadId="thread_1",
            senderType="shadow",
            direction="outgoing",
            body="Tuesday at 10 works.",
            participantAgeStatus="unknown",
        )
    )

    assert seen["path"] == "/internal/v1/safety-checks"
    assert seen["body"]["direction"] == "outgoing"
    assert response.decision == "allow"
