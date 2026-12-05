"""FEAT-002 prompt and provider-boundary contract checks.

The extraction prompt is a versioned artifact: its manifest entry owns the
response shape and the feature anchor, its text carries the named source slot,
and the capability module reaches no provider directly.
"""

from __future__ import annotations

from pathlib import Path

from shadow_runtime.config import RuntimeCapability
from shadow_runtime.models.capabilities import RESPONSE_MODELS, MemoryExtractionDraft
from shadow_runtime.turns.artifacts import PromptRegistry

SERVICE_ROOT = Path(__file__).resolve().parents[2]
SRC = SERVICE_ROOT / "src" / "shadow_runtime"
PROMPTS = SRC / "prompts"


def memory_prompt_path() -> Path:
    """Return the active extraction prompt file the manifest names."""
    registry = PromptRegistry.load(PROMPTS / "manifest.json")
    return PROMPTS / registry.entry(RuntimeCapability.MEMORY_EXTRACTION).file


def test_memory_extraction_is_listed_with_its_response_model_and_feature():
    registry = PromptRegistry.load(PROMPTS / "manifest.json")
    entry = registry.entry(RuntimeCapability.MEMORY_EXTRACTION)

    assert entry.file == f"memory_extraction/{entry.activeVersion}.md"
    assert entry.feature == "FEAT-002"
    assert RESPONSE_MODELS[entry.responseModel] is MemoryExtractionDraft


def test_memory_prompt_names_the_source_slot_and_output_fields():
    text = memory_prompt_path().read_text(encoding="utf-8")

    assert "{{sourceMessageId}}" in text
    for field in ("kind", "content", "confidence", "sourceMessageId"):
        assert field in text
    assert "data" in text


def test_registry_renders_the_memory_prompt_with_the_turn_source():
    registry = PromptRegistry.load(PROMPTS / "manifest.json")

    rendered = registry.render(
        RuntimeCapability.MEMORY_EXTRACTION, {"sourceMessageId": "msg_9"}
    )

    assert "msg_9" in rendered
    assert "{{" not in rendered


def test_memory_module_reaches_no_provider_or_http_boundary_directly():
    """C-004: every model call belongs to ``clients/``; this module computes only."""
    for path in (SRC / "memory").rglob("*.py"):
        text = path.read_text(encoding="utf-8")
        for banned in ("google.adk", "google.genai", "openai", "anthropic", "httpx"):
            assert banned not in text, path
