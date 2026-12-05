"""Per-capability response models reject unknown fields and out-of-range values."""

from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from shadow_runtime.models.capabilities import (
    ActionPlanDraft,
    ConversationDraft,
    MemoryExtractionDraft,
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


def test_action_plan_draft_uses_action_entity_enums():
    draft = ActionPlanDraft.model_validate(
        {
            "category": "scheduling",
            "targetService": "calendar",
            "description": "Book Tuesday at 10.",
            "riskLevel": "low",
            "reversible": True,
            "costCents": 0,
            "confidence": 0.91,
        }
    )
    assert draft.targetService == "calendar"

    with pytest.raises(ValidationError):
        ActionPlanDraft.model_validate(
            {
                "category": "scheduling",
                "targetService": "slack",
                "description": "Book Tuesday at 10.",
                "riskLevel": "low",
                "reversible": True,
                "costCents": 0,
                "confidence": 0.91,
            }
        )


def test_tone_draft_has_the_declared_body_limit():
    assert (
        ToneDraft.model_validate({"body": "Sounds good.", "confidence": 0.8}).body == "Sounds good."
    )
    with pytest.raises(ValidationError):
        ToneDraft.model_validate({"body": "x" * 4001, "confidence": 0.8})
