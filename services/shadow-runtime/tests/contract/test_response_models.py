"""Per-capability response models reject unknown fields and out-of-range values."""

from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from shadow_runtime.models.capabilities import (
    ActionPlanDraft,
    ConversationDraft,
    MemoryExtractionDraft,
    ThreadProposalDraft,
    ToneDraft,
)


def test_conversation_draft_parses_the_declared_json_shape():
    draft = ConversationDraft.model_validate_json(
        json.dumps({"body": "Tuesday at 10 works.", "intent": "confirmation", "confidence": 0.9})
    )
    assert draft.intent == "confirmation"
    assert draft.confidence == 0.9


@pytest.mark.parametrize("intent", ["question", "proposal", "confirmation", "handoff"])
def test_conversation_draft_accepts_every_declared_intent(intent):
    draft = ConversationDraft.model_validate(
        {"body": "Tuesday at 10 works.", "intent": intent, "confidence": 0.9}
    )

    assert draft.intent == intent


def test_conversation_draft_forbids_extra_fields_and_bad_intent():
    with pytest.raises(ValidationError):
        ConversationDraft.model_validate(
            {"body": "Ok", "intent": "question", "confidence": 0.9, "tool": "calendar.create"}
        )
    with pytest.raises(ValidationError):
        ConversationDraft.model_validate({"body": "Ok", "intent": "decide", "confidence": 0.9})
    with pytest.raises(ValidationError):
        ConversationDraft.model_validate({"body": "Ok", "intent": "question", "confidence": 1.1})


def test_conversation_draft_carries_a_thread_proposal_instead_of_a_body():
    draft = ConversationDraft.model_validate(
        {
            "intent": "proposal",
            "threadProposal": {
                "recipientUserId": "user_2",
                "draftBody": "Dana would like to find a time for coffee this week.",
            },
            "confidence": 0.9,
        }
    )

    assert draft.body is None
    assert draft.threadProposal is not None
    assert draft.threadProposal == ThreadProposalDraft(
        recipientUserId="user_2",
        draftBody="Dana would like to find a time for coffee this week.",
    )


@pytest.mark.parametrize(
    "payload",
    [
        {
            "body": "Hello.",
            "intent": "proposal",
            "threadProposal": {"recipientUserId": "user_2", "draftBody": "Hello."},
            "confidence": 0.9,
        },
        {
            "intent": "question",
            "threadProposal": {"recipientUserId": "user_2", "draftBody": "Hello."},
            "confidence": 0.9,
        },
        {"intent": "proposal", "confidence": 0.9},
        {
            "intent": "proposal",
            "threadProposal": {"recipientUserId": "user_2", "draftBody": "x" * 4001},
            "confidence": 0.9,
        },
    ],
)
def test_conversation_draft_requires_exactly_one_result_shape(payload):
    with pytest.raises(ValidationError):
        ConversationDraft.model_validate(payload)


def test_memory_extraction_draft_allows_an_empty_result():
    draft = MemoryExtractionDraft.model_validate({"memories": []})
    assert draft.memories == []

    draft = MemoryExtractionDraft.model_validate(
        {
            "memories": [
                {
                    "kind": "boundary",
                    "content": "Do not book before 9.",
                    "confidence": 0.88,
                    "sourceMessageId": "msg_1",
                }
            ]
        }
    )
    assert draft.memories[0].kind == "boundary"


def test_memory_extraction_draft_rejects_more_than_twenty_candidates():
    with pytest.raises(ValidationError):
        MemoryExtractionDraft.model_validate(
            {
                "memories": [
                    {
                        "kind": "fact",
                        "content": "A fact.",
                        "confidence": 0.5,
                        "sourceMessageId": f"msg_{index}",
                    }
                    for index in range(21)
                ]
            }
        )


def _plan(**overrides):
    values = {
        "category": "scheduling",
        "targetService": "calendar",
        "description": "Book Tuesday at 10.",
        "parameters": {
            "title": "Coffee",
            "startsAt": "2026-12-09T10:00:00Z",
            "endsAt": "2026-12-09T10:30:00Z",
            "participants": ["sam@example.com"],
        },
        "riskLevel": "low",
        "reversible": True,
        "costCents": 0,
        "confidence": 0.91,
    }
    values.update(overrides)
    return values


def test_action_plan_draft_uses_action_entity_enums():
    draft = ActionPlanDraft.model_validate(_plan())
    assert draft.targetService == "calendar"

    with pytest.raises(ValidationError):
        ActionPlanDraft.model_validate(_plan(targetService="slack"))


def test_a_purchase_plan_requires_stripe_merchant_amount_and_currency():
    purchase = _plan(
        category="purchase",
        targetService="stripe",
        description="Buy two concert tickets.",
        parameters={"merchant": "Ticketmaster", "amountCents": 6500, "currency": "USD"},
        riskLevel="high",
        reversible=False,
        costCents=6500,
    )
    draft = ActionPlanDraft.model_validate(purchase)

    assert draft.parameters.merchant == "Ticketmaster"
    assert draft.parameters.amountCents == 6500
    assert draft.parameters.currency == "USD"


@pytest.mark.parametrize(
    "overrides",
    [
        {"parameters": {"amountCents": 6500, "currency": "USD"}},
        {"parameters": {"merchant": "Ticketmaster", "currency": "USD"}},
        {"parameters": {"merchant": "Ticketmaster", "amountCents": -1, "currency": "USD"}},
        {"targetService": "none"},
        {"parameters": {"merchant": "Ticketmaster", "amountCents": 6500, "currency": "usd"}},
        {
            "parameters": {
                "merchant": "Ticketmaster",
                "amountCents": 6500,
                "currency": "USD",
                "installments": 2,
            }
        },
        {"costCents": 6400},
    ],
)
def test_a_purchase_plan_outside_its_declared_shape_is_refused(overrides):
    purchase = _plan(
        category="purchase",
        targetService="stripe",
        description="Buy two concert tickets.",
        parameters={"merchant": "Ticketmaster", "amountCents": 6500, "currency": "USD"},
        riskLevel="high",
        reversible=False,
        costCents=6500,
    )
    purchase.update(overrides)

    with pytest.raises(ValidationError):
        ActionPlanDraft.model_validate(purchase)


def test_a_split_purchase_batch_is_refused():
    purchase = _plan(
        category="purchase",
        targetService="stripe",
        description="Buy two concert tickets.",
        parameters={"merchant": "Ticketmaster", "amountCents": 6500, "currency": "USD"},
        riskLevel="high",
        reversible=False,
        costCents=6500,
    )

    with pytest.raises(ValidationError):
        ActionPlanDraft.model_validate([purchase, purchase])


def test_tone_draft_has_the_declared_body_limit():
    assert (
        ToneDraft.model_validate({"body": "Sounds good.", "confidence": 0.8}).body == "Sounds good."
    )
    with pytest.raises(ValidationError):
        ToneDraft.model_validate({"body": "x" * 4001, "confidence": 0.8})
