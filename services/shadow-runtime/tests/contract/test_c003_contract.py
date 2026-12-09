"""C-003 contract conformance for the turn request, result, and problem shapes."""

from __future__ import annotations

import typing
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from shadow_runtime.models.entities import (
    ActionVersion,
    PurchaseParameters,
    SchedulingParameters,
)
from shadow_runtime.models.turns import (
    ActionProposal,
    Handoff,
    MemoryCandidate,
    ProblemCode,
    Reply,
    ThreadProposal,
    TurnContext,
    TurnProblem,
    TurnRequest,
    TurnResult,
    VersionStamps,
)


def test_turn_request_mirrors_both_declared_request_shapes():
    """The route model accepts a thread turn and a threadless tone preview.

    C-003 revision 6 has two request shapes: a TurnRequest that names the thread
    references and a TonePreviewRequest that names the voice. The runtime's one
    route model covers both, so its fields are the union and only the capability
    selector is unconditionally required.
    """
    assert set(TurnRequest.model_fields) == {
        "capability",
        "threadId",
        "triggeringMessageId",
        "senderType",
        "context",
        "idempotencyKey",
        "voice",
    }
    assert {name for name, field in TurnRequest.model_fields.items() if field.is_required()} == {
        "capability",
    }
    assert TurnRequest.model_config["extra"] == "forbid"


def test_tone_preview_request_carries_the_four_voice_values():
    request = TurnRequest(
        capability="tone_preview",
        voice={
            "tone": "warm",
            "formality": "casual",
            "replyLength": "brief",
            "emojiUse": "frequent",
        },
    )

    assert request.model_dump(mode="json", exclude_none=True) == {
        "capability": "tone_preview",
        "voice": {
            "tone": "warm",
            "formality": "casual",
            "replyLength": "brief",
            "emojiUse": "frequent",
        },
    }


def test_turn_request_shape_matches_its_capability():
    with pytest.raises(ValidationError):
        TurnRequest(capability="tone_preview")
    with pytest.raises(ValidationError):
        TurnRequest(
            capability="tone_preview",
            voice={
                "tone": "plain",
                "formality": "neutral",
                "replyLength": "balanced",
                "emojiUse": "sparing",
            },
            threadId="thread_1",
        )
    with pytest.raises(ValidationError):
        TurnRequest(
            capability="conversation",
            voice={
                "tone": "plain",
                "formality": "neutral",
                "replyLength": "balanced",
                "emojiUse": "sparing",
            },
        )
    with pytest.raises(ValidationError):
        TurnRequest(capability="conversation", threadId="thread_1")


def test_capability_selector_is_exactly_the_contract_enum():
    assert set(typing.get_args(TurnRequest.model_fields["capability"].annotation)) == {
        "conversation",
        "memory_extraction",
        "action_planning",
        "tone_preview",
    }
    with pytest.raises(ValidationError):
        TurnRequest(
            capability="summarise",
            threadId="thread_1",
            triggeringMessageId="msg_1",
            senderType="human",
            context={"memoryIds": []},
            idempotencyKey="idem",
        )


def test_turn_context_caps_memory_and_connection_references():
    assert set(TurnContext.model_fields) == {"memoryIds", "policyDecisionId", "connectionIds"}
    assert TurnContext.model_fields["memoryIds"].is_required()
    assert not TurnContext.model_fields["policyDecisionId"].is_required()

    with pytest.raises(ValidationError):
        TurnContext(memoryIds=[f"m{index}" for index in range(51)])
    with pytest.raises(ValidationError):
        TurnContext(memoryIds=[], connectionIds=[f"c{index}" for index in range(21)])


def test_turn_result_required_fields_and_discriminator_enums_match_the_contract():
    assert set(TurnResult.model_fields) == {
        "turnId",
        "resultType",
        "reply",
        "memoryCandidates",
        "actionProposal",
        "threadProposal",
        "handoff",
        "confidence",
        "versionStamps",
    }
    assert {name for name, field in TurnResult.model_fields.items() if field.is_required()} == {
        "turnId",
        "resultType",
        "confidence",
        "versionStamps",
    }
    assert set(typing.get_args(TurnResult.model_fields["resultType"].annotation)) == {
        "reply",
        "memory_candidates",
        "action_proposal",
        "thread_proposal",
        "handoff",
    }


def test_version_stamps_policy_decision_is_optional():
    stamps = VersionStamps(
        runtimeVersion="0.0.0",
        adkVersion="2.15.1",
        promptVersion="v1",
        templateVersion="v1",
        toolSchemaVersion="v1",
        modelVersion="gemini-2.5-pro-001",
    )
    assert stamps.policyDecisionId is None


def test_result_requires_the_field_its_type_selects():
    stamps = VersionStamps(
        runtimeVersion="0.0.0",
        adkVersion="2.15.1",
        promptVersion="v1",
        templateVersion="v1",
        toolSchemaVersion="v1",
        modelVersion="gemini-2.5-pro-001",
    )
    with pytest.raises(ValidationError):
        TurnResult(turnId="t1", resultType="reply", confidence=0.9, versionStamps=stamps)


def test_reply_body_and_label_limits_come_from_the_message_entity():
    with pytest.raises(ValidationError):
        Reply(body="x" * 4001, intent="question", disclosureLabel="Agent")
    with pytest.raises(ValidationError):
        Reply(body="ok", intent="question", disclosureLabel="x" * 121)


def test_reply_carries_the_memory_outcome_the_contract_declares():
    # C-003 revision 4: required and nullable, so a reply that ran no extraction
    # reports null and every other reply names exactly one declared state.
    assert "memoryOutcome" in Reply.model_fields
    assert Reply(body="ok", intent="question", disclosureLabel="Agent").memoryOutcome is None
    for outcome in ("proposed", "nothing_extracted", "limited"):
        reply = Reply(
            body="ok", intent="question", disclosureLabel="Agent", memoryOutcome=outcome
        )
        assert reply.memoryOutcome == outcome
    with pytest.raises(ValidationError):
        Reply(
            body="ok", intent="question", disclosureLabel="Agent", memoryOutcome="saved"
        )


def test_a_reply_may_carry_the_candidates_its_own_extraction_proposed():
    stamps = VersionStamps(
        runtimeVersion="0.0.0",
        adkVersion="2.15.1",
        promptVersion="v3",
        templateVersion="v1",
        toolSchemaVersion="v3",
        modelVersion="gemini-2.5-pro-001",
    )
    candidate = MemoryCandidate(
        kind="preference",
        content="Prefers afternoon calls.",
        confidence=0.94,
        sourceThreadId="thread_1",
        sourceMessageId="msg_1",
    )

    result = TurnResult(
        turnId="t1",
        resultType="reply",
        reply=Reply(
            body="Noted.",
            intent="confirmation",
            disclosureLabel="Dana's shadow",
            memoryOutcome="proposed",
        ),
        memoryCandidates=[candidate],
        confidence=0.9,
        versionStamps=stamps,
    )
    assert result.memoryCandidates == [candidate]

    with pytest.raises(ValidationError):
        TurnResult(
            turnId="t1",
            resultType="handoff",
            handoff=Handoff(reason="low_confidence", notifyOwner=True),
            memoryCandidates=[candidate],
            confidence=0.2,
            versionStamps=stamps,
        )


def _version(*, description: str = "Book Tuesday at 10.") -> ActionVersion:
    return ActionVersion(
        versionNumber=1,
        source="proposed",
        description=description,
        parameters=SchedulingParameters(
            title="Coffee",
            startsAt=datetime(2026, 12, 9, 10, 0, tzinfo=UTC),
            endsAt=datetime(2026, 12, 9, 10, 30, tzinfo=UTC),
            participants=["sam@example.com"],
        ),
        costCents=0,
        createdAt=datetime(2026, 12, 5, 9, 0, tzinfo=UTC),
    )


def test_action_proposal_uses_the_action_entity_enums_and_proposed_version():
    proposal = ActionProposal(
        category="scheduling",
        targetService="calendar",
        riskLevel="low",
        reversible=True,
        approvalRequired=False,
        proposedVersion=_version(),
    )
    assert proposal.category == "scheduling"
    with pytest.raises(ValidationError):
        ActionProposal(
            category="travel",
            targetService="calendar",
            riskLevel="low",
            reversible=True,
            approvalRequired=False,
            proposedVersion=_version(),
        )


def test_action_proposal_carries_the_proposed_version_without_top_level_plan_fields():
    proposal = ActionProposal(
        category="scheduling",
        targetService="calendar",
        riskLevel="low",
        reversible=True,
        approvalRequired=False,
        proposedVersion=_version(),
    )

    assert set(ActionProposal.model_fields) == {
        "category",
        "targetService",
        "riskLevel",
        "reversible",
        "approvalRequired",
        "proposedVersion",
    }
    assert proposal.proposedVersion.versionNumber == 1
    assert proposal.proposedVersion.source == "proposed"
    assert proposal.proposedVersion.parameters.title == "Coffee"


def test_a_purchase_proposal_names_stripe_merchant_amount_and_currency():
    proposal = ActionProposal(
        category="purchase",
        targetService="stripe",
        riskLevel="high",
        reversible=True,
        approvalRequired=True,
        proposedVersion=ActionVersion(
            versionNumber=1,
            source="proposed",
            description="Buy two concert tickets.",
            parameters=PurchaseParameters(
                merchant="Ticketmaster", amountCents=6500, currency="USD"
            ),
            costCents=6500,
            createdAt=datetime(2026, 12, 5, 9, 0, tzinfo=UTC),
        ),
    )

    assert proposal.targetService == "stripe"
    assert proposal.proposedVersion.parameters.merchant == "Ticketmaster"
    assert proposal.proposedVersion.parameters.amountCents == 6500
    assert proposal.proposedVersion.parameters.currency == "USD"


def test_thread_proposal_carries_the_friend_the_consent_and_the_draft():
    """C-003 revision 9: the runtime proposes only among listed candidates."""
    stamps = VersionStamps(
        runtimeVersion="0.0.0",
        adkVersion="2.15.1",
        promptVersion="v4",
        templateVersion="v1",
        toolSchemaVersion="v3",
        modelVersion="gemini-2.5-pro-001",
    )
    proposal = ThreadProposal(
        friendshipId="friendship_1",
        recipientUserId="user_2",
        draftBody="Dana would like to find a time for coffee this week.",
        shadowConsent="none",
    )
    result = TurnResult(
        turnId="t1",
        resultType="thread_proposal",
        threadProposal=proposal,
        confidence=0.9,
        versionStamps=stamps,
    )

    assert set(ThreadProposal.model_fields) == {
        "friendshipId",
        "recipientUserId",
        "draftBody",
        "shadowConsent",
    }
    assert result.threadProposal == proposal
    with pytest.raises(ValidationError):
        ThreadProposal(
            friendshipId="friendship_1",
            recipientUserId="user_2",
            draftBody="x" * 4001,
            shadowConsent="persistent",
        )
    with pytest.raises(ValidationError):
        TurnResult(
            turnId="t1",
            resultType="thread_proposal",
            threadProposal=proposal,
            reply=Reply(body="No.", intent="question", disclosureLabel="Agent"),
            confidence=0.9,
            versionStamps=stamps,
        )


def test_memory_candidate_and_handoff_shapes():
    candidate = MemoryCandidate(
        kind="preference",
        content="Prefers morning meetings.",
        confidence=0.9,
        sourceThreadId="thread_1",
        sourceMessageId="msg_1",
    )
    assert candidate.kind == "preference"

    with pytest.raises(ValidationError):
        Handoff(reason="because", notifyOwner=True)


def test_problem_code_enum_is_exactly_the_contract_set():
    assert set(typing.get_args(ProblemCode)) == {
        "malformed_request",
        "model_unavailable",
        "safety_hold",
        "consent_withdrawn",
        "configuration_error",
        "inactive_thread",
        "dependency_unavailable",
        "rate_limited",
    }
    with pytest.raises(ValidationError):
        TurnProblem(
            type="https://umbra.app/problems/forbidden",
            title="Forbidden",
            status=403,
            detail="No.",
            correlationId="corr",
            code="thread_inactive",
        )


def test_turn_request_round_trips_a_contract_payload():
    payload = {
        "capability": "conversation",
        "threadId": "thread_1",
        "triggeringMessageId": "msg_1",
        "senderType": "shadow",
        "context": {"memoryIds": ["mem_1"], "connectionIds": ["conn_1"]},
        "idempotencyKey": "thread_1:msg_1",
    }
    request = TurnRequest.model_validate(payload)
    assert request.model_dump(mode="json", exclude_none=True) == {
        "capability": "conversation",
        "threadId": "thread_1",
        "triggeringMessageId": "msg_1",
        "senderType": "shadow",
        "context": {"memoryIds": ["mem_1"], "connectionIds": ["conn_1"]},
        "idempotencyKey": "thread_1:msg_1",
    }
