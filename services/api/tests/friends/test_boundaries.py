"""Module-boundary checks for the friend graph (C-001; services/api/AGENTS.md).

The friend graph owns only its own tables. Account and policy reads go through the
identity and policy services, so neither an ORM model nor a repository from those
modules may be imported here.
"""

from __future__ import annotations

import ast
from pathlib import Path

_FRIENDS_ROOT = Path(__file__).resolve().parents[2] / "app" / "friends"
_FORBIDDEN_IMPORTS = {
    "app.identity.models",
    "app.identity.repository",
    "app.persistence.models.identity",
    "app.persistence.models.policy",
    "app.policy.models",
    "app.policy.repository",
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


def test_friends_module_imports_no_cross_module_storage() -> None:
    offenders: list[str] = []
    for path in sorted(_FRIENDS_ROOT.glob("*.py")):
        for module in _imported_modules(path) & _FORBIDDEN_IMPORTS:
            offenders.append(f"{path.name} imports {module}")
    assert offenders == []
