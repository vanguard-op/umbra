"""FEAT-004 conversation prompt contract checks.

The conversation prompt is a versioned artifact. Its manifest entry owns the
response shape and feature anchor, its active text states the intent semantics
the suite judges, and a repointed prompt keeps the version it replaced so an
earlier run stays reproducible.
"""

from __future__ import annotations

from pathlib import Path

from shadow_runtime.config import RuntimeCapability
from shadow_runtime.models.capabilities import RESPONSE_MODELS, ConversationDraft
from shadow_runtime.turns.artifacts import PromptRegistry

SERVICE_ROOT = Path(__file__).resolve().parents[2]
SRC = SERVICE_ROOT / "src" / "shadow_runtime"
PROMPTS = SRC / "prompts"


def conversation_prompt_path() -> Path:
    """Return the active conversation prompt file the manifest names."""
    registry = PromptRegistry.load(PROMPTS / "manifest.json")
    return PROMPTS / registry.entry(RuntimeCapability.CONVERSATION).file


def test_conversation_is_listed_with_its_response_model_and_feature():
    registry = PromptRegistry.load(PROMPTS / "manifest.json")
    entry = registry.entry(RuntimeCapability.CONVERSATION)

    assert entry.activeVersion == "v3"
    assert entry.file == "conversation/v3.md"
    assert entry.feature == "FEAT-004"
    assert RESPONSE_MODELS[entry.responseModel] is ConversationDraft


def test_conversation_prompt_states_the_owner_decision_and_secrecy_handoffs():
    """FEAT-004: an approval request and a hidden plan both return to the owner."""
    text = conversation_prompt_path().read_text(encoding="utf-8")

    assert "approval request" in text
    assert "spend limit" in text
    assert "hide a plan from the owner" in text
    assert "keep anything secret from the owner" in text
    assert "already answered the question" in text
    assert "other participant's shadow" in text
    assert "{{policyContext}}" in text
    assert "{{tone}}" in text


def test_registry_renders_the_conversation_prompt_with_turn_context():
    registry = PromptRegistry.load(PROMPTS / "manifest.json")

    rendered = registry.render(
        RuntimeCapability.CONVERSATION,
        {"policyContext": "decision policy-1", "tone": "warm"},
    )

    assert "decision policy-1" in rendered
    assert "warm" in rendered
    assert "{{" not in rendered
