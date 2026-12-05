"""The pending-account gate on the friend graph (FEAT-001; C-001).

A pending account may sign in and edit its profile, but it cannot send or accept a
friend request or invite, or grant shadow consent until it attests its age.
"""

from __future__ import annotations

import hashlib
from uuid import uuid4

import httpx
from helpers import create_friendship, create_invite, create_user

from app.persistence.models.enums import UserStatus

_PENDING_DETAIL = "Confirm you are 18 or older before using this feature."


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


async def test_pending_account_cannot_send_a_friend_request(
    database, client: httpx.AsyncClient, auth
) -> None:
    pending = await create_user(database, display_name="Pending", status=UserStatus.PENDING)
    addressee = await create_user(database, display_name="Dana")

    response = await client.post(
        "/v1/friendships",
        json={"addresseeId": addressee.id},
        headers=await auth(pending.id),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == _PENDING_DETAIL


async def test_pending_account_cannot_decide_a_friend_request(
    database, client: httpx.AsyncClient, auth
) -> None:
    requester = await create_user(database, display_name="Dana")
    pending = await create_user(database, display_name="Pending", status=UserStatus.PENDING)
    friendship = await create_friendship(
        database, requester_id=requester.id, addressee_id=pending.id
    )

    response = await client.post(
        f"/v1/friendships/{friendship.id}/decision",
        json={"status": "accepted", "shadowConsent": "persistent"},
        headers=await auth(pending.id),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == _PENDING_DETAIL


async def test_pending_account_cannot_grant_shadow_consent(
    database, client: httpx.AsyncClient, auth
) -> None:
    pending = await create_user(database, display_name="Pending", status=UserStatus.PENDING)
    friend = await create_user(database, display_name="Dana")
    friendship = await create_friendship(
        database, requester_id=pending.id, addressee_id=friend.id
    )

    response = await client.patch(
        f"/v1/friendships/{friendship.id}",
        json={"shadowConsent": "persistent"},
        headers=await auth(pending.id),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == _PENDING_DETAIL


async def test_pending_account_cannot_create_an_invite(
    database, client: httpx.AsyncClient, auth
) -> None:
    pending = await create_user(database, display_name="Pending", status=UserStatus.PENDING)

    response = await client.post(
        "/v1/invites",
        json={"invitedEmail": "jonas@example.test"},
        headers=await auth(pending.id),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == _PENDING_DETAIL


async def test_pending_account_cannot_resolve_an_invite(
    database, client: httpx.AsyncClient, auth
) -> None:
    owner = await create_user(database, display_name="Dana")
    pending = await create_user(database, display_name="Pending", status=UserStatus.PENDING)
    token = f"{uuid4()}"
    await create_invite(database, owner_id=owner.id, token_hash=_hash(token))

    response = await client.post(
        f"/v1/invites/{token}/resolution",
        json={"shadowConsent": "persistent"},
        headers=await auth(pending.id),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == _PENDING_DETAIL


async def test_pending_account_cannot_decline_an_invite(
    database, client: httpx.AsyncClient, auth
) -> None:
    owner = await create_user(database, display_name="Dana")
    pending = await create_user(database, display_name="Pending", status=UserStatus.PENDING)
    token = f"{uuid4()}"
    await create_invite(database, owner_id=owner.id, token_hash=_hash(token))

    response = await client.post(
        f"/v1/invites/{token}/decline",
        headers={**(await auth(pending.id)), "Idempotency-Key": "pending-decline"},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == _PENDING_DETAIL


async def test_active_account_can_still_send_a_friend_request(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana", status=UserStatus.ACTIVE)
    jonas = await create_user(database, display_name="Jonas")

    response = await client.post(
        "/v1/friendships",
        json={"addresseeId": jonas.id},
        headers=await auth(dana.id),
    )

    assert response.status_code == 201
    assert response.json()["status"] == "pending"
