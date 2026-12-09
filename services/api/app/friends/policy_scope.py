"""Policy-scope guard for friend-group deletion (C-001; FEAT-005).

A friend group is a policy scope, so deleting one also removes every rule the
owner scoped to it. The friend graph reaches those rules through the policy
service and never touches the policy table; the deletion runs inside the friend
graph's unit of work so the group, its memberships, and its rules commit together.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.policy.schemas import PolicyRuleRead
from app.policy.service import PolicyService


async def remove_group_rules(
    session: AsyncSession, *, owner_id: str, group_id: str
) -> list[PolicyRuleRead]:
    """Delete the owner's group-scoped rules and return them for EVT-027.

    The caller owns the transaction and emits the event after it commits, so a
    rolled-back group deletion reports no rule change.
    """
    service = PolicyService.for_session(session)
    return await service.delete_group_rules(owner_id, group_id)
