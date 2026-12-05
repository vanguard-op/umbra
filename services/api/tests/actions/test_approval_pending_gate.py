"""The pending-account gate on approvals (FEAT-001; FEAT-007; C-001).

A pending account may read its surfaces, but it cannot decide a delegated action
until it attests its age.
"""

from __future__ import annotations

import httpx
from action_helpers import create_thread, create_user, propose, set_rule

from app.persistence.models.enums import (
    ActionCategory,
    ActionClass,
    PolicyDecision,
    UserStatus,
)

_PENDING_DETAIL = "Confirm you are 18 or older before using this feature."


async def _pending_approval(database, service, *, status: UserStatus = UserStatus.ACTIVE):
    owner = await create_user(database, status=status)
    thread = await create_thread(database, owner_id=owner.id)
    await set_rule(
        database,
        owner_id=owner.id,
        action_category=ActionCategory.PURCHASES,
        decision=PolicyDecision.ASK,
        approval_window_minutes=120,
    )
    result = await propose(
        service,
        database,
        owner=owner,
        thread=thread,
        category=ActionClass.PURCHASE,
        cost_cents=2500,
    )
    assert result.approval is not None
    return owner, result


async def test_pending_account_cannot_decide_an_approval(
    database, service, client: httpx.AsyncClient, auth
) -> None:
    pending, result = await _pending_approval(database, service, status=UserStatus.PENDING)

    response = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={"status": "approved", "note": "Go ahead."},
        headers={**(await auth(pending.id)), "Idempotency-Key": "pending-approve"},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == _PENDING_DETAIL


async def test_active_account_can_still_decide_an_approval(
    database, service, client: httpx.AsyncClient, auth
) -> None:
    active, result = await _pending_approval(database, service)

    response = await client.post(
        f"/v1/approvals/{result.approval.id}/decision",
        json={"status": "approved", "note": "Go ahead."},
        headers={**(await auth(active.id)), "Idempotency-Key": "active-approve"},
    )

    assert response.status_code == 200
    assert response.json()["approval"]["status"] == "approved"
