"""Versioned prompt and template registries.

The artifacts are data files; no instruction text or disclosure copy lives in
Python. A manifest change is an artifact change: the previous version file stays
on disk and a new version is added and repointed (``services/shadow-runtime/AGENTS.md``).
The tool catalog lives with the tool capability in ``shadow_runtime.tools``.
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
_PROMPT_VERSION = re.compile(r"^v\d+$")
_PROMPT_VARIANT = re.compile(r"^[a-z][a-z0-9_]*$")
_SLOT = re.compile(r"\{\{([a-zA-Z0-9_]+)\}\}")


class PromptEntry(BaseModel):
    """One capability's active prompt version and its response shape.

    ``variants`` names the versions that serve one declared path instead of the
    active version. The owner-shadow harness is the active conversation prompt;
    a friend-thread reply keeps the version its behavior was written for, so a
    turn stamps the prompt version it actually rendered (FEAT-004).
    """

    model_config = ConfigDict(extra="forbid")

    activeVersion: str = Field(min_length=1)
    file: str = Field(min_length=1)
    responseModel: str = Field(min_length=1)
    feature: str = Field(min_length=1)
    variants: dict[str, str] = Field(default_factory=dict)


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

        for capability, entry in manifest.capabilities.items():
            if not _PROMPT_VERSION.match(entry.activeVersion):
                raise ConfigurationError(f"{capability.value} has a malformed active version.")
            if not _FEATURE_ANCHOR.match(entry.feature):
                raise ConfigurationError(f"{capability.value} has no owning FEAT anchor.")
            if entry.responseModel not in RESPONSE_MODELS:
                raise ConfigurationError(f"{capability.value} names an unknown response model.")
            path = _safe_child(root, entry.file)
            if not path.is_file() or path.suffix != ".md":
                raise ConfigurationError(f"{capability.value} prompt file is missing.")
            expected = (root / capability.value / f"{entry.activeVersion}.md").resolve()
            if path != expected:
                raise ConfigurationError(
                    f"{capability.value} prompt file is not its active version."
                )
            for variant, version in entry.variants.items():
                if not _PROMPT_VARIANT.match(variant) or not _PROMPT_VERSION.match(version):
                    raise ConfigurationError(f"{capability.value} has a malformed variant.")
                if version == entry.activeVersion:
                    raise ConfigurationError(
                        f"{capability.value} names its active version as a variant."
                    )
                variant_path = (root / capability.value / f"{version}.md").resolve()
                if not variant_path.is_file():
                    raise ConfigurationError(
                        f"{capability.value} variant {variant} file is missing."
                    )

        # A shipped prompt version stays on disk when the manifest repoints, so the
        # directory accepts older ``<capability>/v<N>.md`` files and the versions a
        # variant names. Anything outside a capability directory, malformed, or
        # newer than the active version without a variant is unlisted.
        capability_dirs = {capability.value for capability in RuntimeCapability}
        for path in root.rglob("*.md"):
            if path.parent.name not in capability_dirs or not _PROMPT_VERSION.match(path.stem):
                raise ConfigurationError("The prompt directory has an unlisted version file.")
            entry = manifest.capabilities[RuntimeCapability(path.parent.name)]
            listed = {entry.activeVersion, *entry.variants.values()}
            if path.stem not in listed and int(path.stem[1:]) >= int(entry.activeVersion[1:]):
                raise ConfigurationError("The prompt directory has an unlisted version file.")
        return cls(root, manifest)

    def entry(self, capability: RuntimeCapability) -> PromptEntry:
        """Return the active prompt entry for ``capability``."""
        return self.manifest.capabilities[capability]

    def version_for(self, capability: RuntimeCapability, variant: str | None) -> str:
        """Return the version that serves ``variant``, or the active version.

        A variant the manifest does not declare is a configuration error, so a
        turn never renders a prompt the manifest does not name.
        """
        entry = self.entry(capability)
        if variant is None:
            return entry.activeVersion
        try:
            return entry.variants[variant]
        except KeyError as exc:
            raise ConfigurationError(
                f"{capability.value} declares no prompt for {variant}."
            ) from exc

    def render(
        self,
        capability: RuntimeCapability,
        values: dict[str, str],
        *,
        variant: str | None = None,
    ) -> str:
        """Fill every named slot in the selected prompt; a missing slot fails the turn."""
        version = self.version_for(capability, variant)
        try:
            path = _safe_child(self.root, f"{capability.value}/{version}.md")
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


def _safe_child(root: Path, relative: str) -> Path:
    """Resolve a manifest path and refuse traversal outside the artifact root."""
    candidate = (root / relative).resolve()
    if root.resolve() not in candidate.parents:
        raise ConfigurationError("An artifact path escapes its directory.")
    return candidate
