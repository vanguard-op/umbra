"""The Phase 1 domain routers are mounted on their frozen surfaces (C-001, C-002, C-005).

Every module binds the routes in its ``router.py`` to its contract; this suite
proves the gateway mounts each one at its declared path and that no mounted
operation escapes the frozen contracts. The private C-005 routers stay at the
application root and never appear beneath the owner or admin parents.
"""

from __future__ import annotations

import re
from pathlib import Path

from fastapi import APIRouter

from app.actions.router import router as actions_router
from app.admin.router import router as admin_router
from app.conversations.router import internal_router as conversations_internal_router
from app.conversations.router import router as conversations_router
from app.friends.router import router as friends_router
from app.identity.router import router as identity_router
from app.main import create_app
from app.memory.router import internal_router as memory_internal_router
from app.memory.router import router as memory_router
from app.notifications.router import router as notifications_router
from app.policy.router import internal_router as policy_internal_router
from app.policy.router import router as policy_router
from app.safety.router import internal_router as safety_internal_router
from app.safety.router import router as safety_router
from app.settings import Settings
from app.shadows.router import router as shadows_router

_REPO_ROOT = Path(__file__).resolve().parents[3]
_CONTRACTS = _REPO_ROOT / ".contracts" / "api"

_HTTP_METHODS = frozenset({"GET", "POST", "PUT", "PATCH", "DELETE"})
_OPERATION = re.compile(r"\{method: (GET|POST|PUT|PATCH|DELETE), path: '([^']+)'")
_INTERNAL_PATH = re.compile(r"^  (/internal/v1/[\w{}/-]+):\s*$")
_INTERNAL_METHOD = re.compile(r"^    (get|post|put|patch|delete):\s*$")

# Each module router and the parent the gateway mounts it on.
_PHASE_ONE_ROUTERS: tuple[tuple[APIRouter, str], ...] = (
    (identity_router, "/v1"),
    (shadows_router, "/v1"),
    (memory_router, "/v1"),
    (friends_router, "/v1"),
    (policy_router, "/v1"),
    (conversations_router, "/v1"),
    (actions_router, "/v1"),
    (safety_router, "/v1"),
    (notifications_router, "/v1"),
    (admin_router, "/v1/admin"),
    (conversations_internal_router, ""),
    (memory_internal_router, ""),
    (policy_internal_router, ""),
    (safety_internal_router, ""),
)


def _mounted_operations(settings: Settings) -> set[tuple[str, str]]:
    """Return every ``(METHOD, path)`` in the mounted application."""
    schema = create_app(settings).openapi()
    return {
        (method.upper(), path)
        for path, operations in schema["paths"].items()
        for method in operations
        if method.upper() in _HTTP_METHODS
    }


def _declared_operations() -> set[tuple[str, str]]:
    """Return every operation C-001, C-002, and C-005 declare."""
    declared: set[tuple[str, str]] = set()
    for name in ("C-001-owner-recipient-api.yaml", "C-002-admin-api.yaml"):
        text = (_CONTRACTS / name).read_text()
        declared.update(_OPERATION.findall(text))
    declared.update(_declared_internal_operations())
    return declared


def _declared_internal_operations() -> set[tuple[str, str]]:
    """Read the C-005 path map, whose paths are inlined rather than split out."""
    declared: set[tuple[str, str]] = set()
    current: str | None = None
    for line in (
        _CONTRACTS / "C-005-shadow-runtime-domain-context.yaml"
    ).read_text().splitlines():
        path_match = _INTERNAL_PATH.match(line)
        if path_match is not None:
            current = path_match.group(1)
            continue
        if line and not line.startswith(" "):
            current = None
            continue
        method_match = _INTERNAL_METHOD.match(line)
        if method_match is not None and current is not None:
            declared.add((method_match.group(1).upper(), current))
    return declared


def test_every_mounted_operation_is_declared(settings: Settings) -> None:
    """No module may expose a route its contract does not declare."""
    mounted = _mounted_operations(settings)
    # /health is the gateway probe from architecture, not a domain contract route.
    mounted.discard(("GET", "/health"))

    undeclared = sorted(mounted - _declared_operations())

    assert not undeclared, f"mounted but not declared by C-001/C-002/C-005: {undeclared}"


def test_every_phase_one_module_router_is_mounted(settings: Settings) -> None:
    """Every route a Phase 1 module defines is reachable at its declared path."""
    mounted = _mounted_operations(settings)
    missing: list[tuple[str, str]] = []

    for router, prefix in _PHASE_ONE_ROUTERS:
        for route in router.routes:
            for method in route.methods:
                operation = (method.upper(), f"{prefix}{route.path}")
                if operation not in mounted:
                    missing.append(operation)

    assert not missing, f"module routes missing from the app: {sorted(missing)}"


def test_internal_domain_context_routes_are_private(settings: Settings) -> None:
    """C-005 mounts at the root and never leaks through the public parents."""
    mounted = _mounted_operations(settings)
    internal = {operation for operation in mounted if operation[1].startswith("/internal/")}
    declared_internal = {
        operation
        for operation in _declared_operations()
        if operation[1].startswith("/internal/")
    }

    assert internal == declared_internal

    public_leaks = sorted(
        operation
        for operation in mounted
        if operation[1].startswith(("/v1/internal", "/v1/admin/internal"))
    )
    assert not public_leaks, f"internal routes exposed to a public surface: {public_leaks}"
