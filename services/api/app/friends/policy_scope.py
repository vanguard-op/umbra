"""Policy-scope guard for friend-group deletion (C-001; FEAT-005).

A friend group is a policy scope, so the friend graph asks the policy service
whether any rule still uses it before deleting. The guard reads through the policy
service and never touches the policy table.
"""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.persistence.models.enums import PolicyScopeType
from app.policy.service import PolicyService

# The policy service pages its reads; a group is in use as soon as one page names
# it, and the loop walks every page until the answer is settled.
_PAGE_SIZE = 100


async def group_has_rule(
    session: AsyncSession, *, owner_id: str, group_id: str
) -> bool:
    """Return whether an owner policy rule is scoped to the friend group."""
    service = PolicyService.for_session(session)
    cursor: str | None = None
    while True:
        page = await service.list_rules(
            owner_id,
            scope_type=PolicyScopeType.GROUP,
            cursor=cursor,
            limit=_PAGE_SIZE,
        )
        if any(rule.scope_id == group_id for rule in page.items):
            return True
        cursor = page.next_cursor
        if cursor is None:
            return False
