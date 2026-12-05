"""Every mounted C-001 and C-002 route carries the contract's operation id.

The clients generate their request bindings from ``operationId``; a FastAPI
default derived from the handler name silently renames an operation and breaks
that binding. This suite compares the generated OpenAPI document against the
operation lists in the frozen owner/recipient and admin contracts.
"""

from __future__ import annotations

import re
from pathlib import Path

from app.main import create_app
from app.settings import Settings

_REPO_ROOT = Path(__file__).resolve().parents[3]
_CONTRACTS = _REPO_ROOT / ".contracts" / "api"

_HTTP_METHODS = frozenset({"GET", "POST", "PUT", "PATCH", "DELETE"})
_DECLARED = re.compile(
    r"\{method: (GET|POST|PUT|PATCH|DELETE), path: '([^']+)'"
    r"(?:, operationId: ([A-Za-z0-9_]+))?\}"
)


def _declared_operation_ids() -> dict[tuple[str, str], str]:
    """Return ``(METHOD, path) -> operationId`` for C-001 and C-002."""
    declared: dict[tuple[str, str], str] = {}
    for name in ("C-001-owner-recipient-api.yaml", "C-002-admin-api.yaml"):
        text = (_CONTRACTS / name).read_text()
        for method, path, operation_id in _DECLARED.findall(text):
            if operation_id:
                declared[(method, path)] = operation_id
    return declared


def _mounted_operation_ids(settings: Settings) -> dict[tuple[str, str], str]:
    """Return the generated ``(METHOD, path) -> operationId`` for public routes."""
    schema = create_app(settings).openapi()
    mounted: dict[tuple[str, str], str] = {}
    for path, operations in schema["paths"].items():
        if path.startswith("/internal/") or path == "/health":
            continue
        for method, operation in operations.items():
            if method.upper() in _HTTP_METHODS:
                mounted[(method.upper(), path)] = operation["operationId"]
    return mounted


def test_mounted_operation_ids_match_the_contracts(settings: Settings) -> None:
    """Each mounted C-001/C-002 operation uses the frozen contract's id."""
    declared = _declared_operation_ids()
    mounted = _mounted_operation_ids(settings)

    mismatched = {
        operation: (mounted[operation], declared[operation])
        for operation in mounted
        if operation in declared and mounted[operation] != declared[operation]
    }

    assert not mismatched, f"operation id drift (actual, declared): {mismatched}"


def test_every_c001_and_c002_operation_is_named(settings: Settings) -> None:
    """No public route falls back to a handler-derived operation id."""
    declared = _declared_operation_ids()
    mounted = _mounted_operation_ids(settings)

    unnamed = sorted(operation for operation in mounted if operation not in declared)

    assert not unnamed, f"mounted without a declared operation id: {unnamed}"
