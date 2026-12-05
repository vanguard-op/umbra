"""Blocks, their effect on consent, and blocked friend requests (FEAT-003, FEAT-010)."""

from __future__ import annotations

import httpx
from helpers import create_friendship, create_user

from app.persistence.models.enums import FriendshipStatus, ShadowConsent
from app.persistence.models.social import Block, Friendship


async def test_block_create_list_and_remove(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    headers = await auth(dana.id)

    created = await client.post(
        "/v1/blocks", json={"blockedUserId": jonas.id}, headers=headers
    )
    assert created.status_code == 201
    block = created.json()
    assert block["userId"] == dana.id
    assert block["blockedUserId"] == jonas.id

    duplicate = await client.post(
        "/v1/blocks", json={"blockedUserId": jonas.id}, headers=headers
    )
    assert duplicate.status_code == 409

    listed = await client.get("/v1/blocks", headers=headers)
    assert [item["id"] for item in listed.json()["items"]] == [block["id"]]

    other_headers = await auth(jonas.id)
    assert (
        await client.delete(f"/v1/blocks/{block['id']}", headers=other_headers)
    ).status_code == 404

    removed = await client.delete(f"/v1/blocks/{block['id']}", headers=headers)
    assert removed.status_code == 204
    assert (await client.get("/v1/blocks", headers=headers)).json()["items"] == []


async def test_block_rejects_self_and_unknown_accounts(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    headers = await auth(dana.id)

    assert (
        await client.post(
            "/v1/blocks", json={"blockedUserId": dana.id}, headers=headers
        )
    ).status_code == 422
    assert (
        await client.post(
            "/v1/blocks", json={"blockedUserId": "missing"}, headers=headers
        )
    ).status_code == 404


async def test_blocked_person_cannot_send_a_request_and_blocker_is_not_notified(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    await client.post(
        "/v1/blocks", json={"blockedUserId": jonas.id}, headers=await auth(dana.id)
    )

    response = await client.post(
        "/v1/friendships",
        json={"addresseeId": dana.id},
        headers=await auth(jonas.id),
    )

    assert response.status_code == 403
    async with database.session() as session:
        assert (await session.scalars(Friendship.__table__.select())).all() == []
    blocker_list = await client.get("/v1/friendships", headers=await auth(dana.id))
    assert blocker_list.json()["items"] == []


async def test_block_clears_consent_and_unblock_leaves_it_none(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    friendship = await create_friendship(
        database,
        requester_id=dana.id,
        addressee_id=jonas.id,
        status=FriendshipStatus.ACCEPTED,
        shadow_consent=ShadowConsent.PERSISTENT,
    )
    headers = await auth(dana.id)

    block = await client.post(
        "/v1/blocks", json={"blockedUserId": jonas.id}, headers=headers
    )
    assert block.status_code == 201

    async with database.session() as session:
        stored = await session.get(Friendship, friendship.id)
        assert stored.shadow_consent == ShadowConsent.NONE
        assert stored.status == FriendshipStatus.ACCEPTED

    await client.delete(f"/v1/blocks/{block.json()['id']}", headers=headers)

    async with database.session() as session:
        stored = await session.get(Friendship, friendship.id)
        assert stored.shadow_consent == ShadowConsent.NONE

    regranted = await client.patch(
        f"/v1/friendships/{friendship.id}",
        json={"shadowConsent": "persistent"},
        headers=await auth(jonas.id),
    )
    assert regranted.status_code == 200
    assert regranted.json()["shadowConsent"] == "persistent"


async def test_block_row_is_scoped_to_its_owner(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    await client.post(
        "/v1/blocks", json={"blockedUserId": jonas.id}, headers=await auth(dana.id)
    )

    async with database.session() as session:
        assert len((await session.scalars(Block.__table__.select())).all()) == 1
    assert (
        await client.get("/v1/blocks", headers=await auth(jonas.id))
    ).json()["items"] == []
