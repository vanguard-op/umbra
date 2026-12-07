"""Prompt, template, tool-catalog, and generation-pin contract checks."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

import pytest

from shadow_runtime import ADK_VERSION_PIN
from shadow_runtime.config import RuntimeCapability
from shadow_runtime.errors import ConfigurationError
from shadow_runtime.models.capabilities import RESPONSE_MODELS
from shadow_runtime.tools import (
    ToolCall,
    ToolCallRejected,
    ToolDispatcher,
    ToolRejection,
    load_tool_catalog,
)
from shadow_runtime.turns.artifacts import PromptRegistry, TemplateStore

SERVICE_ROOT = Path(__file__).resolve().parents[2]
SRC = SERVICE_ROOT / "src" / "shadow_runtime"


def test_manifest_covers_every_capability_exactly_once():
    manifest = json.loads((SRC / "prompts" / "manifest.json").read_text(encoding="utf-8"))
    assert set(manifest["capabilities"]) == {capability.value for capability in RuntimeCapability}


def test_every_prompt_version_file_is_listed_and_present():
    registry = PromptRegistry.load(SRC / "prompts" / "manifest.json")
    for entry in registry.manifest.capabilities.values():
        assert (SRC / "prompts" / entry.file).is_file(), entry.file


def test_prompt_directory_holds_only_declared_capability_versions():
    capability_dirs = {capability.value for capability in RuntimeCapability}
    for path in (SRC / "prompts").rglob("*.md"):
        assert path.parent.name in capability_dirs, path
        assert re.fullmatch(r"v\d+", path.stem), path


def test_a_repointed_prompt_keeps_the_version_it_replaced():
    manifest = json.loads((SRC / "prompts" / "manifest.json").read_text(encoding="utf-8"))
    for capability, entry in manifest["capabilities"].items():
        number = int(entry["activeVersion"].removeprefix("v"))
        if number > 1:
            assert (SRC / "prompts" / capability / f"v{number - 1}.md").is_file(), capability


def test_prompt_registry_rejects_an_unlisted_version_file(tmp_path):
    source = SRC / "prompts"
    target = tmp_path / "prompts"
    for path in source.rglob("*.md"):
        destination = target / path.relative_to(source)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    (target / "manifest.json").write_text(
        (source / "manifest.json").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (target / "conversation" / "notes.md").write_text("# not a version\n", encoding="utf-8")

    with pytest.raises(ConfigurationError):
        PromptRegistry.load(target / "manifest.json")

    (target / "conversation" / "notes.md").unlink()
    (target / "conversation" / "v99.md").write_text("# future version\n", encoding="utf-8")

    with pytest.raises(ConfigurationError):
        PromptRegistry.load(target / "manifest.json")


def test_every_prompt_names_a_known_response_model_and_feature_anchor():
    manifest = json.loads((SRC / "prompts" / "manifest.json").read_text(encoding="utf-8"))
    for capability, entry in manifest["capabilities"].items():
        assert entry["responseModel"] in RESPONSE_MODELS, capability
        assert entry["feature"].startswith("FEAT-"), capability
        assert entry["file"] == f"{capability}/{entry['activeVersion']}.md", capability


def test_prompt_files_are_markdown_with_named_slots():
    for path in (SRC / "prompts").rglob("*.md"):
        text = path.read_text(encoding="utf-8")
        assert text.startswith("#"), path
        assert "{{" in text, path


def test_template_manifest_lists_every_template_file():
    store = TemplateStore.load(SRC / "templates" / "manifest.json")
    listed = {
        (SRC / "templates" / entry.file).resolve() for entry in store.manifest.templates.values()
    }
    on_disk = {path.resolve() for path in (SRC / "templates").rglob("*.md")}
    assert on_disk == listed
    assert store.active_version("message_label") == "v1"
    assert "{{ownerName}}" in (SRC / "templates" / "message_label" / "v1.md").read_text(
        encoding="utf-8"
    )


def test_tool_catalog_declares_a_schema_version_and_admits_no_unknown_tool():
    catalog = load_tool_catalog(SRC / "tools" / "catalog.json")
    dispatcher = ToolDispatcher(catalog)
    assert catalog.schemaVersion == "v3"
    assert {entry.name for entry in catalog.tools} == {
        "calendar.book_event",
        "email.send_message",
        "purchase.charge",
        "data.share",
    }
    with pytest.raises(ToolCallRejected) as failure:
        dispatcher.admit(
            ToolCall(tool="calendar.delete_event", schemaVersion="v3", arguments={})
        )
    assert failure.value.reason == ToolRejection.UNKNOWN_TOOL


def test_adk_package_pin_matches_pyproject():
    with (SERVICE_ROOT / "pyproject.toml").open("rb") as handle:
        pyproject = tomllib.load(handle)
    dependencies = pyproject["project"]["dependencies"]
    adk = next(item for item in dependencies if item.startswith("google-adk=="))
    assert adk == f"google-adk=={ADK_VERSION_PIN}"
