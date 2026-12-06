"""Minimum-scope computation for a consent request (C-006, FEAT-006).

The consent asks for exactly the union of the scopes the adapter's declared
capabilities need. Granted scopes are compared as exact tokens; a prefix never
satisfies a scope (services/connectors/AGENTS.md).
"""

from __future__ import annotations

from collections.abc import Iterable

from app.providers.base import ProviderAdapter


def scopes_for_capabilities(
    adapter: ProviderAdapter, categories: Iterable[str]
) -> tuple[str, ...]:
    """Return the exact union of scopes the requested categories need."""
    ordered: list[str] = []
    for category in categories:
        capability = adapter.capabilities.get(category)
        if capability is None:
            continue
        for scope in capability.scopes:
            if scope not in ordered:
                ordered.append(scope)
    return tuple(ordered)


def required_scopes(adapter: ProviderAdapter) -> tuple[str, ...]:
    """Return the union across every capability the adapter declares."""
    return scopes_for_capabilities(adapter, adapter.capabilities.keys())


def granted_scopes(value: str) -> frozenset[str]:
    """Split a stored scope string into exact tokens."""
    return frozenset(token for token in value.replace(",", " ").split() if token)


def has_scope(granted: str, required: str) -> bool:
    """Return whether the granted string carries the exact required token."""
    return required in granted_scopes(granted)


def missing_scopes(granted: str, required: Iterable[str]) -> tuple[str, ...]:
    """Return the required tokens the grant does not carry, in declared order."""
    available = granted_scopes(granted)
    return tuple(scope for scope in required if scope not in available)


__all__ = [
    "granted_scopes",
    "has_scope",
    "missing_scopes",
    "required_scopes",
    "scopes_for_capabilities",
]
