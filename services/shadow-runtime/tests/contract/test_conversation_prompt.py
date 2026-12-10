"""FEAT-004 conversation prompt contract checks.

The conversation prompt is a versioned artifact with two owned paths: the
owner-shadow harness is the active version, and a friend-thread reply keeps the
version its behavior was written for. The manifest names both, so a turn renders
and stamps the version it used.
"""

from __future__ import annotations

from pathlib import Path

from shadow_runtime.config import RuntimeCapability
from shadow_runtime.models.capabilities import RESPONSE_MODELS, ConversationDraft
from shadow_runtime.turns.artifacts import PromptRegistry

SERVICE_ROOT = Path(__file__).resolve().parents[2]
SRC = SERVICE_ROOT / "src" / "shadow_runtime"
PROMPTS = SRC / "prompts"


def registry() -> PromptRegistry:
    return PromptRegistry.load(PROMPTS / "manifest.json")


def prompt_text(variant: str | None = None) -> str:
    """Return the text of the conversation prompt a path renders."""
    loader = registry()
    version = loader.version_for(RuntimeCapability.CONVERSATION, variant)
    return (PROMPTS / "conversation" / f"{version}.md").read_text(encoding="utf-8")


def test_conversation_is_listed_with_its_response_model_and_feature():
    entry = registry().entry(RuntimeCapability.CONVERSATION)

    assert entry.activeVersion == "v7"
    assert entry.file == "conversation/v7.md"
    assert entry.feature == "FEAT-004"
    assert entry.variants == {"shadow_shadow": "v6"}
    assert RESPONSE_MODELS[entry.responseModel] is ConversationDraft


def test_owner_shadow_prompt_states_the_classification_and_the_tool_loop():
    """FEAT-004: one classification, a session-scoped search, no second dispatch."""
    text = prompt_text()

    for word in ("`answer`", "`clarify`", "`memory`", "`dispatch`"):
        assert word in text
    assert "search_session_messages" in text
    assert "read_thread_status" in text
    assert "only the current session" in text
    assert "openThreadId" in text
    assert "pendingProposalId" in text
    assert "propose nothing" in text
    assert "after the owner confirms" in text


def test_owner_shadow_prompt_names_every_declared_harness_tool():
    """The prompt a turn renders names exactly the catalogue it may call."""
    from shadow_runtime.tools import ORCHESTRATION_TOOLS

    text = prompt_text()

    for name in ORCHESTRATION_TOOLS:
        assert f"`{name}`" in text, name

def test_owner_shadow_prompt_keeps_the_owner_decision_and_secrecy_handoffs():
    text = prompt_text()

    assert "approval request" in text
    assert "spend limit" in text
    assert "keep anything secret from the owner" in text
    assert "at most one missing detail" in text
    assert "{{policyContext}}" in text
    assert "{{tone}}" in text
    assert "{{threadKind}}" in text
    assert "{{ownerName}}" in text
    assert "{{shadowName}}" in text


def test_owner_shadow_prompt_declares_the_thread_proposal_output():
    """FEAT-004: an owner intent may propose one listed friend and no send."""
    text = prompt_text()

    assert "threadProposal" in text
    assert "recipientUserId" in text
    assert "draftBody" in text
    assert "friend-candidates data item" in text
    assert "Never name a friend" in text
    assert "never invent an identifier" in text
    assert "Nothing you\nreturn is sent" in text


def test_friend_thread_variant_states_the_owner_decision_and_secrecy_handoffs():
    """The friend-thread reply path keeps the version written for it."""
    text = prompt_text("shadow_shadow")

    assert text.startswith("# conversation@v6")
    assert "already answered the question" in text
    assert "other participant's shadow" in text
    assert "hide a plan from the owner" in text
    assert "keep anything secret from the owner" in text
    assert "threadProposal" in text


def test_conversation_prompts_state_the_disclosure_is_rendered_and_never_repeated():
    """FEAT-009: one identity line, rendered by the gate, body starts with content."""
    for variant in (None, "shadow_shadow"):
        text = prompt_text(variant)
        assert "rendered automatically" in text
        assert "Never greet twice" in text
        assert "introduce yourself" in text
        assert "restate that you are an agent" in text
        assert "starting with content" in text


def test_registry_renders_each_conversation_path_with_turn_context():
    loader = registry()
    values = {
        "policyContext": "decision policy-1",
        "tone": "warm",
        "threadKind": "owner_shadow",
        "ownerName": "Dana Whitfield",
        "shadowName": "Dana's shadow",
    }

    active = loader.render(RuntimeCapability.CONVERSATION, values)
    friend = loader.render(
        RuntimeCapability.CONVERSATION, values, variant="shadow_shadow"
    )

    assert "decision policy-1" in active
    assert "# conversation@v7" in active
    assert "# conversation@v6" in friend
    assert "{{" not in active
    assert "{{" not in friend
