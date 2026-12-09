"""The contact rule a thread proposal is checked against (FEAT-004, FEAT-005).

A proposal may open a friend thread only when the owner's messaging policy does
not block contact with that friend. The policy module owns the rules; this module
asks the port for one answer and never reads a policy row. The default port
allows contact, so a conversation service built for a test without policy still
follows the declared path.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from app.persistence.database import Database
from app.persistence.models.enums import ActionCategory, PolicyDecision
from app.policy.resolver import PolicyReason, ResolutionScope
from app.policy.service import PolicyService


@dataclass(frozen=True)
class ContactDecision:
    """Whether a policy rule blocks contact, with the reason the card shows."""

    blocked: bool
    reason: str | None = None


class ContactPolicy(Protocol):
    """The policy question a proposal send asks before it opens a thread."""

    async def evaluate(
        self,
        *,
        owner_user_id: str,
        friendship_id: str,
        group_ids: Sequence[str] = (),
    ) -> ContactDecision: ...


class AllowContactPolicy:
    """The default port: no rule is consulted and contact is allowed."""

    async def evaluate(
        self,
        *,
        owner_user_id: str,
        friendship_id: str,
        group_ids: Sequence[str] = (),
    ) -> ContactDecision:
        return ContactDecision(blocked=False)


class DatabaseContactPolicy:
    """Resolve the owner's messaging policy inside the friendship scope."""

    def __init__(self, database: Database) -> None:
        self._database = database

    async def evaluate(
        self,
        *,
        owner_user_id: str,
        friendship_id: str,
        group_ids: Sequence[str] = (),
    ) -> ContactDecision:
        async with self._database.unit_of_work() as uow:
            service = PolicyService.for_session(uow.session)
            resolution = await service.resolve_for_user(
                owner_user_id,
                action_category=ActionCategory.MESSAGING,
                scope=ResolutionScope(
                    relationship_id=friendship_id,
                    group_ids=frozenset(group_ids),
                ),
            )
        if resolution.decision is not PolicyDecision.BLOCK:
            return ContactDecision(blocked=False)
        return ContactDecision(blocked=True, reason=_reason_text(resolution.reason))


def _reason_text(reason: PolicyReason) -> str:
    """Name the rule class that blocked contact without exposing rule text."""
    if reason is PolicyReason.RELATIONSHIP_RULE:
        return "A policy rule for this friend blocks contact."
    if reason is PolicyReason.GROUP_RULE:
        return "A policy rule for a friend group blocks contact."
    return "A policy rule blocks contact with this friend."


__all__ = [
    "AllowContactPolicy",
    "ContactDecision",
    "ContactPolicy",
    "DatabaseContactPolicy",
]
