"""Deterministic delegation policy for owner rules (FEAT-005, C-001, C-005).

The package exposes the owner rule-CRUD router, the private decision router the
Shadow Runtime calls, a side-effect-free resolver that maps a rule set and an
action to allow, ask, or block, and the first-run defaults the identity module
seeds on account creation.

Import direction follows ``services/api/AGENTS.md``: ``router`` -> ``service`` ->
``repository`` -> the shared ``PolicyRule`` ORM mapping. Other domain modules call
``service`` or the pure ``resolver``; they never read the policy table directly.
"""

from __future__ import annotations

from app.policy.defaults import (
    DEFAULT_APPROVAL_WINDOW_MINUTES,
    DEFAULT_DECISIONS,
    build_default_rules,
)
from app.policy.resolver import (
    PolicyReason,
    PolicyResolution,
    ResolutionScope,
    resolve_policy,
)
from app.policy.router import internal_router, router
from app.policy.service import PolicyService

__all__ = [
    "DEFAULT_APPROVAL_WINDOW_MINUTES",
    "DEFAULT_DECISIONS",
    "PolicyReason",
    "PolicyResolution",
    "PolicyService",
    "ResolutionScope",
    "build_default_rules",
    "internal_router",
    "resolve_policy",
    "router",
]
