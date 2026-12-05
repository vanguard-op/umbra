"""Module-boundary checks for actions (C-001; services/api/AGENTS.md).

Actions own the action and approval tables. A decision resolves the proposal's
friendship and group scope through the conversation and friend-graph services,
so no action module may import another module's ORM mapping or repository. This
guard keeps the re-evaluation free of cross-module SQL.
"""

from __future__ import annotations

import ast
from pathlib import Path

_ACTIONS_ROOT = Path(__file__).resolve().parents[2] / "app" / "actions"
_ALLOWED_PERSISTENCE_MODELS = {"", "_common", "actions", "enums"}
_FORBIDDEN_IMPORTS = {
    "app.conversations.repository",
    "app.conversations.models",
    "app.friends.repository",
    "app.friends.models",
    "app.identity.models",
    "app.identity.repository",
    "app.policy.repository",
    "app.persistence.models.conversations",
    "app.persistence.models.social",
    "app.persistence.models.identity",
    "app.persistence.models.policy",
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


def test_actions_import_no_cross_module_storage() -> None:
    offenders: list[str] = []
    for path in sorted(_ACTIONS_ROOT.glob("*.py")):
        for module in _imported_modules(path):
            if module in _FORBIDDEN_IMPORTS:
                offenders.append(f"{path.name} imports {module}")
            prefix = "app.persistence.models."
            if module.startswith(prefix):
                entity = module[len(prefix) :].split(".", 1)[0]
                if entity not in _ALLOWED_PERSISTENCE_MODELS:
                    offenders.append(f"{path.name} imports {module}")
    assert offenders == []
