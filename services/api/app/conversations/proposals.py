"""The write a conversation turn needs in the actions module (C-001, C-003).

A C-003 ``action_proposal`` becomes an Action and, when policy returns ``ask``, an
Approval with the matching window (FEAT-004 AC3, FEAT-007). The actions module
owns those tables and applies policy, so this module never writes them: it asks
the port below. The proposal carries the C-003 turn key, so a replayed turn maps
to the first Action instead of creating a second one.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from app.persistence.models.enums import ActionClass, RiskLevel, TargetService


class ActionProposalWriter(Protocol):
    """The actions module's write for the proposal a turn produced."""

    async def record(
        self,
        *,
        thread_id: str,
        owner_user_id: str,
        actor_shadow_id: str,
        turn_key: str,
        category: ActionClass,
        target_service: TargetService,
        description: str,
        risk_level: RiskLevel,
        reversible: bool,
        cost_cents: int,
        relationship_id: str | None,
        group_ids: Sequence[str],
    ) -> None:
        """Record the Action and, when policy asks, its Approval."""
        ...


__all__ = ["ActionProposalWriter"]
