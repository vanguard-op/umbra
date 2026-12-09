"""C-004 revision 1 and C-005 revision 2 conformance for the runtime's typed boundaries."""

from __future__ import annotations

import typing

import pytest
from pydantic import ValidationError

from shadow_runtime.models.capabilities import (
    CapabilityRequest,
    ContentItem,
    GenerationParameters,
    ModelProblem,
)
from shadow_runtime.models.domain import (
    DomainProblem,
    MemoryRetrievalRequest,
    PolicyDecisionRequest,
    PolicyDecisionScope,
    SafetyCheckRequest,
    ThreadContextRequest,
    ThreadContextResponse,
)


def test_capability_request_carries_composed_input_not_references():
    assert set(CapabilityRequest.model_fields) == {
        "capability",
        "modelVersion",
        "input",
        "parameters",
    }
    assert CapabilityRequest.model_fields["input"].is_required()

    request = CapabilityRequest(
        capability="generation",
        modelVersion="gemini-2.5-pro",
        input=[ContentItem(role="system", kind="text", text="Instructions.")],
        parameters=GenerationParameters(temperature=0.4, topP=0.9, seed=1, maxOutputTokens=64),
    )
    assert request.input[0].kind == "text"
    assert request.input[0].role == "system"


def test_content_item_roles_and_text_limit_match_the_contract():
    with pytest.raises(ValidationError):
        ContentItem(role="tool", kind="text", text="x")
    with pytest.raises(ValidationError):
        ContentItem(role="user", kind="image", text="x")
    with pytest.raises(ValidationError):
        ContentItem(role="user", kind="text", text="x" * 32001)


def test_capability_request_requires_at_least_one_input_item():
    with pytest.raises(ValidationError):
        CapabilityRequest(capability="generation", modelVersion="m", input=[])


def test_model_problem_code_includes_malformed_request():
    code = typing.get_args(
        ModelProblem.model_fields["code"].annotation
    )
    assert "malformed_request" in code


def test_domain_problem_code_is_exactly_the_c005_set():
    assert set(typing.get_args(DomainProblem.model_fields["code"].annotation)) == {
        "malformed_request",
        "not_found",
        "dependency_unavailable",
        "rate_limited",
    }


def test_c005_request_shapes_match_the_contract():
    assert set(ThreadContextRequest.model_fields) == {
        "threadId",
        "messageLimit",
        "beforeMessageId",
    }
    assert set(ThreadContextResponse.model_fields) == {
        "thread",
        "participants",
        "messages",
        "ownerDisplayName",
        "recipientDisplayName",
        "shadowConsent",
        "friendshipId",
        "groupIds",
        "friendCandidates",
        "shadowId",
        "shadowName",
        "shadowTone",
        "firstShadowMessage",
        "generatedAt",
    }
    assert set(MemoryRetrievalRequest.model_fields) == {
        "shadowId",
        "threadId",
        "query",
        "limit",
        "kinds",
    }
    assert set(PolicyDecisionRequest.model_fields) == {
        "ownerUserId",
        "actorShadowId",
        "threadId",
        "scope",
        "proposedAction",
    }
    assert set(PolicyDecisionScope.model_fields) == {
        "friendshipId",
        "groupIds",
    }
    assert set(SafetyCheckRequest.model_fields) == {
        "threadId",
        "senderType",
        "direction",
        "body",
        "participantAgeStatus",
    }


def test_thread_context_response_requires_every_c005_revision_2_disclosure_and_scope_field():
    required = {
        name
        for name, field in ThreadContextResponse.model_fields.items()
        if field.is_required()
    }
    assert required == {
        "thread",
        "participants",
        "messages",
        "ownerDisplayName",
        "recipientDisplayName",
        "shadowConsent",
        "friendshipId",
        "groupIds",
        "shadowId",
        "shadowName",
        "shadowTone",
        "firstShadowMessage",
        "generatedAt",
    }


def test_policy_decision_scope_is_optional_and_rejects_unknown_fields():
    assert not PolicyDecisionRequest.model_fields["scope"].is_required()
    with pytest.raises(ValidationError):
        PolicyDecisionScope(friendshipId="friendship_1", extraScope="group_1")


def test_safety_direction_and_age_status_use_the_contract_enums():
    with pytest.raises(ValidationError):
        SafetyCheckRequest(
            threadId="thread_1",
            senderType="shadow",
            direction="sideways",
            body="hi",
            participantAgeStatus="unknown",
        )
    with pytest.raises(ValidationError):
        SafetyCheckRequest(
            threadId="thread_1",
            senderType="shadow",
            direction="outgoing",
            body="hi",
            participantAgeStatus="child",
        )
