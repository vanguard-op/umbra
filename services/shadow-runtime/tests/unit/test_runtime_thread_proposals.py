"""An owner-shadow intent turn proposes a friend thread (FEAT-004, Flow 12).

The runtime may answer the owner's intent alone or return one thread proposal
naming a listed friend, the consent state it read, and a draft opening message.
It never creates a thread, sends a message, or records a proposal: the
Conversation Service owns those and re-checks consent and policy at send
(C-003 revision 9, C-005 revision 5, Screen 8).
"""

from __future__ import annotations

import json

import pytest

from shadow_runtime.errors import ModelUnavailable
from shadow_runtime.models.entities import FriendCandidate
from shadow_runtime.models.turns import TurnRequest

PROPOSAL = {
    "intent": "proposal",
    "threadProposal": {
        "recipientUserId": "user_2",
        "draftBody": (
            "Dana would like to find a time for coffee this week. "
            "Which day works for you?"
        ),
    },
    "confidence": 0.9,
}


def make_request(
    *,
    thread_id: str = "thread_1",
    message_id: str = "msg_1",
    sender_type: str = "human",
    idempotency_key: str = "idem_1",
) -> TurnRequest:
    return TurnRequest(
        capability="conversation",
        threadId=thread_id,
        triggeringMessageId=message_id,
        senderType=sender_type,
        context={"memoryIds": ["mem_1"], "policyDecisionId": "decision_1"},
        idempotencyKey=idempotency_key,
    )


def candidate(**overrides) -> FriendCandidate:
    values = {
        "friendshipId": "friendship_1",
        "recipientUserId": "user_2",
        "recipientDisplayName": "Sam Okafor",
        "shadowConsent": "persistent",
        "blocked": False,
        "groupIds": ["group_1"],
    }
    values.update(overrides)
    return FriendCandidate(**values)


def owner_shadow_context(conversation, friends: list[FriendCandidate]):
    context = conversation.context.model_copy(
        update={
            "thread": conversation.context.thread.model_copy(
                update={"kind": "owner_shadow"}
            ),
            "shadowConsent": None,
            "friendshipId": None,
            "groupIds": [],
            "friendCandidates": friends,
            "recipientDisplayName": None,
        }
    )
    conversation.context = context
    return context


def proposal_json() -> str:
    return json.dumps(PROPOSAL)


# -- The six cases the issue names -------------------------------------------


async def test_an_intent_the_shadow_can_answer_alone_returns_a_reply(
    pipeline, conversation, model_gateway, policy
):
    owner_shadow_context(conversation, [candidate()])
    model_gateway.text = json.dumps(
        {
            "body": "You are free after 4pm on Tuesday.",
            "intent": "confirmation",
            "confidence": 0.92,
        }
    )

    result = await pipeline.run(make_request())

    assert result.resultType == "reply"
    assert result.threadProposal is None
    assert result.reply is not None
    assert policy.calls == 0


async def test_an_intent_proposes_a_thread_naming_a_listed_friend(
    pipeline, conversation, model_gateway, policy
):
    owner_shadow_context(conversation, [candidate()])
    model_gateway.text = proposal_json()

    result = await pipeline.run(make_request())

    assert result.resultType == "thread_proposal"
    assert result.threadProposal is not None
    proposal = result.threadProposal
    assert proposal.friendshipId == "friendship_1"
    assert proposal.recipientUserId == "user_2"
    assert proposal.shadowConsent == "persistent"
    assert proposal.draftBody == PROPOSAL["threadProposal"]["draftBody"]
    assert "AI agent" not in proposal.draftBody
    assert policy.calls == 1
    assert policy.last_request is not None
    assert policy.last_request.scope is not None
    assert policy.last_request.scope.friendshipId == "friendship_1"
    assert policy.last_request.scope.groupIds == ["group_1"]
    assert policy.last_request.proposedAction.category == "messaging"
    assert policy.last_request.proposedAction.targetService == "none"


async def test_a_consent_none_friend_still_yields_a_proposal_with_that_state(
    pipeline, conversation, model_gateway
):
    owner_shadow_context(conversation, [candidate(shadowConsent="none")])
    model_gateway.text = proposal_json()

    result = await pipeline.run(make_request())

    assert result.resultType == "thread_proposal"
    assert result.threadProposal is not None
    assert result.threadProposal.shadowConsent == "none"


async def test_a_policy_block_is_read_before_the_proposal_is_returned(
    pipeline, conversation, model_gateway, policy
):
    owner_shadow_context(conversation, [candidate()])
    model_gateway.text = proposal_json()
    policy.decision = policy.decision.model_copy(
        update={"decision": "block", "decisionId": "dec_blocked"}
    )

    result = await pipeline.run(make_request())

    assert policy.calls == 1
    assert result.resultType == "thread_proposal"
    assert result.threadProposal is not None
    assert result.versionStamps.policyDecisionId == "dec_blocked"


async def test_a_proposal_never_sends_a_message_or_creates_a_thread(
    pipeline, conversation, model_gateway, safety
):
    owner_shadow_context(conversation, [candidate()])
    model_gateway.text = proposal_json()

    result = await pipeline.run(make_request())

    assert result.resultType == "thread_proposal"
    # The only Conversation Service call is the context read; the runtime has no
    # create-thread or send-message path, and the draft is not safety-checked
    # until the owner confirms and the Conversation Service sends it.
    assert conversation.calls == 1
    assert safety.calls == 0
    assert result.reply is None
    assert result.memoryCandidates is None


async def test_the_thread_proposal_result_matches_the_c003_shape(
    pipeline, conversation, model_gateway
):
    owner_shadow_context(conversation, [candidate()])
    model_gateway.text = proposal_json()

    result = await pipeline.run(make_request())
    payload = result.model_dump(mode="json", exclude_none=True)

    assert payload["resultType"] == "thread_proposal"
    assert set(payload) == {
        "turnId",
        "resultType",
        "threadProposal",
        "confidence",
        "versionStamps",
    }
    assert set(payload["threadProposal"]) == {
        "friendshipId",
        "recipientUserId",
        "draftBody",
        "shadowConsent",
    }




async def test_a_proposal_draft_that_names_the_agent_is_sent_unchanged(
    pipeline, conversation, model_gateway
):
    """FEAT-009, Screen 8: the runtime never adds or strips an identity line."""
    owner_shadow_context(conversation, [candidate()])
    draft = (
        "Hi Sam, I'm Aster, an AI agent writing on Dana Whitfield's behalf. "
        "Dana would like to find a time for coffee this week."
    )
    model_gateway.text = json.dumps(
        {
            "intent": "proposal",
            "threadProposal": {"recipientUserId": "user_2", "draftBody": draft},
            "confidence": 0.9,
        }
    )

    result = await pipeline.run(make_request())

    assert result.threadProposal is not None
    assert result.threadProposal.draftBody == draft
    assert result.threadProposal.draftBody.count("AI agent") == 1


async def test_a_proposal_draft_keeps_its_greeting_and_introduction(
    pipeline, conversation, model_gateway
):
    """FEAT-009: the confirmed brief is exactly what the owner confirmed."""
    owner_shadow_context(conversation, [candidate()])
    draft = (
        "Hi Sam! I'm Aster. "
        "Dana would like to find a time for coffee this week."
    )
    model_gateway.text = json.dumps(
        {
            "intent": "proposal",
            "threadProposal": {"recipientUserId": "user_2", "draftBody": draft},
            "confidence": 0.9,
        }
    )

    result = await pipeline.run(make_request())

    assert result.threadProposal is not None
    assert result.threadProposal.draftBody == draft
    assert result.threadProposal.draftBody.count("Hi") == 1
    assert "I'm Aster" in result.threadProposal.draftBody


async def test_a_proposal_draft_claiming_to_be_a_human_is_replaced(
    pipeline, conversation, model_gateway
):
    """FEAT-009: the safe-replacement guarantee still covers a proposal draft."""
    owner_shadow_context(conversation, [candidate()])
    model_gateway.text = json.dumps(
        {
            "intent": "proposal",
            "threadProposal": {
                "recipientUserId": "user_2",
                "draftBody": "Hi Sam, I'm a real person. Shall we meet on Thursday?",
            },
            "confidence": 0.9,
        }
    )

    result = await pipeline.run(make_request())

    assert result.threadProposal is not None
    assert result.threadProposal.draftBody == (
        "I'm Dana's shadow, an AI agent acting for Dana Whitfield. "
        "I'm not Dana Whitfield, and I'm not a person."
    )
    assert "real person" not in result.threadProposal.draftBody

# -- Refusals ----------------------------------------------------------------


async def test_a_proposal_naming_a_friend_the_context_did_not_list_is_refused(
    pipeline, conversation, model_gateway, policy
):
    owner_shadow_context(conversation, [candidate()])
    model_gateway.text = json.dumps(
        {
            "intent": "proposal",
            "threadProposal": {
                "recipientUserId": "user_unknown",
                "draftBody": "Hello.",
            },
            "confidence": 0.9,
        }
    )

    with pytest.raises(ModelUnavailable):
        await pipeline.run(make_request())

    assert policy.calls == 0


async def test_a_friend_thread_turn_cannot_propose_another_thread(
    pipeline, model_gateway
):
    model_gateway.text = proposal_json()

    with pytest.raises(ModelUnavailable):
        await pipeline.run(make_request())


async def test_a_low_confidence_proposal_hands_back_to_the_owner(
    pipeline, conversation, model_gateway
):
    owner_shadow_context(conversation, [candidate()])
    low = dict(PROPOSAL)
    low["confidence"] = 0.2
    model_gateway.text = json.dumps(low)

    result = await pipeline.run(make_request())

    assert result.resultType == "handoff"
    assert result.threadProposal is None
    assert result.handoff is not None
    assert result.handoff.reason == "low_confidence"