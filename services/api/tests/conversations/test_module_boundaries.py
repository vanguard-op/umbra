"""Module-boundary checks for conversations (C-001, C-005; services/api/AGENTS.md).

Conversations own only thread, participant, and message tables. Account, shadow,
friendship, group, and block projections come through the identity, shadows, and
friends services, so no other module's ORM model or repository may be imported
here.
"""

from __future__ import annotations

import ast
from pathlib import Path

_CONVERSATIONS_ROOT = Path(__file__).resolve().parents[2] / "app" / "conversations"
_ALLOWED_PERSISTENCE_MODELS = {"", "conversations", "enums"}
_FORBIDDEN_IMPORTS = {
    "app.identity.models",
    "app.identity.repository",
    "app.friends.models",
    "app.friends.repository",
    "app.shadows.models",
    "app.shadows.repository",
    "app.persistence.models.identity",
    "app.persistence.models.social",
}


def _imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            modules.add(node.module)
            modules.update(f"{node.module}.{alias.name}" for alias in node.names)
    return modules


def test_conversations_import_no_cross_module_storage() -> None:
    offenders: list[str] = []
    for path in sorted(_CONVERSATIONS_ROOT.glob("*.py")):
        for module in _imported_modules(path):
            if module in _FORBIDDEN_IMPORTS:
                offenders.append(f"{path.name} imports {module}")
            prefix = "app.persistence.models."
            if module.startswith(prefix):
                entity = module[len(prefix) :].split(".", 1)[0]
                if entity not in _ALLOWED_PERSISTENCE_MODELS:
                    offenders.append(f"{path.name} imports {module}")
    assert offenders == []
