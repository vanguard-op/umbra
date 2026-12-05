"""Versioned prompt, template, and tool-catalog registries.

The artifacts are data files; no instruction text or disclosure copy lives in
Python. A manifest change is an artifact change: the previous version file stays
on disk and a new version is added and repointed (``services/shadow-runtime/AGENTS.md``).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from shadow_runtime.config import RuntimeCapability
from shadow_runtime.errors import ConfigurationError
from shadow_runtime.models.capabilities import RESPONSE_MODELS

_FEATURE_ANCHOR = re.compile(r"^FEAT-\d{3}$")
_SLOT = re.compile(r"\{\{([a-zA-Z0-9_]+)\}\}")


class PromptEntry(BaseModel):
    """One capability's active prompt version and its response shape."""

    model_config = ConfigDict(extra="forbid")

    activeVersion: str = Field(min_length=1)
    file: str = Field(min_length=1)
    responseModel: str = Field(min_length=1)
    feature: str = Field(min_length=1)


class PromptManifest(BaseModel):
    """The prompt manifest maps every capability to one active version."""

    model_config = ConfigDict(extra="forbid")

    schemaVersion: int = Field(ge=1)
    capabilities: dict[RuntimeCapability, PromptEntry]


class PromptRegistry:
    """Loaded prompt manifest with validated on-disk artifacts."""

    def __init__(self, root: Path, manifest: PromptManifest) -> None:
        self.root = root
        self.manifest = manifest

    @classmethod
    def load(cls, manifest_path: Path) -> PromptRegistry:
        """Read and validate the manifest and every file it lists."""
        root = manifest_path.parent
        try:
            raw = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest = PromptManifest.model_validate(raw)
        except (OSError, ValueError, ValidationError) as exc:
            raise ConfigurationError("The prompt manifest is missing or malformed.") from exc

        missing = set(RuntimeCapability) - set(manifest.capabilities)
        extra = set(manifest.capabilities) - set(RuntimeCapability)
        if missing or extra:
            raise ConfigurationError("The prompt manifest does not cover every capability.")

        listed: set[Path] = set()
        for capability, entry in manifest.capabilities.items():
            if not _FEATURE_ANCHOR.match(entry.feature):
                raise ConfigurationError(f"{capability.value} has no owning FEAT anchor.")
            if entry.responseModel not in RESPONSE_MODELS:
                raise ConfigurationError(f"{capability.value} names an unknown response model.")
            path = _safe_child(root, entry.file)
            if not path.is_file() or path.suffix != ".md":
                raise ConfigurationError(f"{capability.value} prompt file is missing.")
            listed.add(path.resolve())

        on_disk = {path.resolve() for path in root.rglob("*.md")}
        if on_disk != listed:
            raise ConfigurationError("The prompt directory has an unlisted version file.")
        return cls(root, manifest)

    def entry(self, capability: RuntimeCapability) -> PromptEntry:
        """Return the active prompt entry for ``capability``."""
        return self.manifest.capabilities[capability]

    def render(self, capability: RuntimeCapability, values: dict[str, str]) -> str:
        """Fill every named slot in the active prompt; a missing slot is a configuration error."""
        entry = self.entry(capability)
        try:
            path = _safe_child(self.root, entry.file)
            template = path.read_text(encoding="utf-8")
        except OSError as exc:
            raise ConfigurationError(f"{capability.value} prompt file is missing.") from exc

        slots = set(_SLOT.findall(template))
        missing = slots - set(values)
        if missing:
            raise ConfigurationError(f"{capability.value} prompt is missing context for a slot.")
        rendered = _SLOT.sub(lambda match: values[match.group(1)], template).strip()
        if not rendered:
            raise ConfigurationError(f"{capability.value} prompt rendered empty.")
        return rendered


class TemplateEntry(BaseModel):
    """One active disclosure or safe-replacement template version."""

    model_config = ConfigDict(extra="forbid")

    activeVersion: str = Field(min_length=1)
    file: str = Field(min_length=1)


class TemplateManifest(BaseModel):
    """The template manifest lists every versioned copy artifact."""

    model_config = ConfigDict(extra="forbid")

    schemaVersion: int = Field(ge=1)
    templates: dict[str, TemplateEntry]


class TemplateStore:
    """Read disclosure templates and fill their named slots from typed context."""

    def __init__(self, root: Path, manifest: TemplateManifest) -> None:
        self.root = root
        self.manifest = manifest

    @classmethod
    def load(cls, manifest_path: Path) -> TemplateStore:
        """Read and validate the template manifest and every listed file."""
        root = manifest_path.parent
        try:
            raw = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest = TemplateManifest.model_validate(raw)
        except (OSError, ValueError, ValidationError) as exc:
            raise ConfigurationError("The template manifest is missing or malformed.") from exc

        if not manifest.templates:
            raise ConfigurationError("The template manifest is empty.")

        listed: set[Path] = set()
        for name, entry in manifest.templates.items():
            path = _safe_child(root, entry.file)
            if not path.is_file() or path.suffix != ".md":
                raise ConfigurationError(f"Template {name} is missing.")
            listed.add(path.resolve())
        on_disk = {path.resolve() for path in root.rglob("*.md")}
        if on_disk != listed:
            raise ConfigurationError("The template directory has an unlisted version file.")
        return cls(root, manifest)

    def active_version(self, name: str) -> str:
        """Return the active version of ``name`` or fail the turn."""
        try:
            return self.manifest.templates[name].activeVersion
        except KeyError as exc:
            raise ConfigurationError(f"Template {name} is not declared.") from exc

    def render(self, name: str, values: dict[str, str]) -> str:
        """Fill every named slot in ``name``; a missing slot is a configuration error."""
        try:
            entry = self.manifest.templates[name]
            path = _safe_child(self.root, entry.file)
            template = path.read_text(encoding="utf-8")
        except (KeyError, OSError) as exc:
            raise ConfigurationError(f"Template {name} is missing.") from exc

        slots = set(_SLOT.findall(template))
        missing = slots - set(values)
        if missing:
            raise ConfigurationError(f"Template {name} is missing context for a slot.")
        rendered = _SLOT.sub(lambda match: values[match.group(1)], template).strip()
        if not rendered:
            raise ConfigurationError(f"Template {name} rendered empty.")
        return rendered


class ToolEntry(BaseModel):
    """One admitted tool in the catalog."""

    model_config = ConfigDict(extra="forbid")

    name: str
    schemaVersion: str
    policyCategory: str
    connectorService: str
    handler: str


class ToolCatalog(BaseModel):
    """The admitted tool catalog with a schema version for the turn stamps."""

    model_config = ConfigDict(extra="forbid")

    schemaVersion: str = Field(min_length=1)
    tools: list[ToolEntry]

    def entry(self, name: str) -> ToolEntry:
        """Return one admitted tool; an unknown name is rejected."""
        for entry in self.tools:
            if entry.name == name:
                return entry
        raise ConfigurationError(f"Tool {name} is not in the catalog.")


def load_tool_catalog(path: Path) -> ToolCatalog:
    """Read the tool catalog and reject an undeclared shape."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return ToolCatalog.model_validate(raw)
    except (OSError, ValueError, ValidationError) as exc:
        raise ConfigurationError("The tool catalog is missing or malformed.") from exc


def _safe_child(root: Path, relative: str) -> Path:
    """Resolve a manifest path and refuse traversal outside the artifact root."""
    candidate = (root / relative).resolve()
    if root.resolve() not in candidate.parents:
        raise ConfigurationError("An artifact path escapes its directory.")
    return candidate
