"""The pending-account gate on conversations (FEAT-001; C-001).

A pending account can sign in, edit its profile, and attest its age, but it cannot
open a thread or send a message until it is active.
"""

from __future__ import annotations

import httpx
from conversation_helpers import (
    NOW,
    create_thread,
    create_user,
)

from app.persistence.models.enums import ThreadKind, UserStatus

_PENDING_DETAIL = "Confirm you are 18 or older before using this feature."


async def test_pending_account_cannot_open_a_thread(
    database, client: httpx.AsyncClient, auth
) -> None:
    pending = await create_user(database, status=UserStatus.PENDING)
    headers = await auth(pending.id)

    response = await client.post(
        "/v1/threads", json={"kind": "owner_shadow"}, headers=headers
    )

    assert response.status_code == 403
    assert response.json()["detail"] == _PENDING_DETAIL


async def test_pending_account_cannot_send_a_message(
    database, client: httpx.AsyncClient, auth
) -> None:
    pending = await create_user(database, status=UserStatus.PENDING)
    thread = await create_thread(
        database,
        kind=ThreadKind.OWNER_SHADOW,
        participant_ids=[pending.id],
        last_message_at=NOW,
    )
    headers = await auth(pending.id)

    response = await client.post(
        f"/v1/threads/{thread.id}/messages",
        json={"body": "Are you there?"},
        headers={**headers, "Idempotency-Key": "pending-send"},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == _PENDING_DETAIL


async def test_active_account_can_open_and_send(
    database, client: httpx.AsyncClient, auth
) -> None:
    active = await create_user(database, status=UserStatus.ACTIVE)
    headers = await auth(active.id)

    opened = await client.post(
        "/v1/threads", json={"kind": "owner_shadow"}, headers=headers
    )
    assert opened.status_code == 201
    thread_id = opened.json()["thread"]["id"]

    sent = await client.post(
        f"/v1/threads/{thread_id}/messages",
        json={"body": "Can you help me plan the week?"},
        headers={**headers, "Idempotency-Key": "active-send"},
    )

    assert sent.status_code == 201
