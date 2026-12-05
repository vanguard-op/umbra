"""Friend-group CRUD, memberships, and the policy-scope delete guard (FEAT-005)."""

from __future__ import annotations

from uuid import uuid4

import httpx
from helpers import create_group_rule, create_user

from app.persistence.models.policy import PolicyRule
from app.persistence.models.social import FriendGroupMember


async def test_group_crud_and_rename(database, client: httpx.AsyncClient, auth) -> None:
    dana = await create_user(database, display_name="Dana")
    headers = await auth(dana.id)

    created = await client.post(
        "/v1/friend-groups", json={"name": "  Inner circle  "}, headers=headers
    )
    assert created.status_code == 201
    group = created.json()
    assert group["name"] == "Inner circle"
    assert group["ownerId"] == dana.id

    listing = await client.get("/v1/friend-groups", headers=headers)
    assert [item["id"] for item in listing.json()["items"]] == [group["id"]]

    renamed = await client.patch(
        f"/v1/friend-groups/{group['id']}",
        json={"name": "Family"},
        headers=headers,
    )
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "Family"

    deleted = await client.delete(f"/v1/friend-groups/{group['id']}", headers=headers)
    assert deleted.status_code == 204
    assert (await client.get("/v1/friend-groups", headers=headers)).json()["items"] == []


async def test_group_members_add_list_and_remove(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    headers = await auth(dana.id)
    group_id = (
        await client.post("/v1/friend-groups", json={"name": "Friends"}, headers=headers)
    ).json()["id"]

    added = await client.post(
        f"/v1/friend-groups/{group_id}/members",
        json={"userId": jonas.id},
        headers=headers,
    )
    assert added.status_code == 201
    member = added.json()
    assert member["groupId"] == group_id
    assert member["userId"] == jonas.id

    duplicate = await client.post(
        f"/v1/friend-groups/{group_id}/members",
        json={"userId": jonas.id},
        headers=headers,
    )
    assert duplicate.status_code == 409

    listed = await client.get(f"/v1/friend-groups/{group_id}/members", headers=headers)
    assert [item["userId"] for item in listed.json()["items"]] == [jonas.id]

    removed = await client.delete(
        f"/v1/friend-groups/{group_id}/members/{jonas.id}", headers=headers
    )
    assert removed.status_code == 204
    assert (
        await client.get(f"/v1/friend-groups/{group_id}/members", headers=headers)
    ).json()["items"] == []


async def test_group_membership_rejects_unknown_owner_and_self(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    headers = await auth(dana.id)
    group_id = (
        await client.post("/v1/friend-groups", json={"name": "Friends"}, headers=headers)
    ).json()["id"]

    self_add = await client.post(
        f"/v1/friend-groups/{group_id}/members",
        json={"userId": dana.id},
        headers=headers,
    )
    assert self_add.status_code == 422

    other = await auth(jonas.id)
    assert (await client.get("/v1/friend-groups", headers=other)).json()["items"] == []
    assert (
        await client.post(
            f"/v1/friend-groups/{group_id}/members",
            json={"userId": dana.id},
            headers=other,
        )
    ).status_code == 404
    assert (
        await client.patch(
            f"/v1/friend-groups/{group_id}", json={"name": "Mine"}, headers=other
        )
    ).status_code == 404


async def test_group_delete_is_blocked_while_a_policy_rule_scopes_to_it(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    headers = await auth(dana.id)
    group_id = (
        await client.post("/v1/friend-groups", json={"name": "Friends"}, headers=headers)
    ).json()["id"]
    await client.post(
        f"/v1/friend-groups/{group_id}/members",
        json={"userId": jonas.id},
        headers=headers,
    )
    rule = await create_group_rule(database, user_id=dana.id, group_id=group_id)

    blocked = await client.delete(f"/v1/friend-groups/{group_id}", headers=headers)
    assert blocked.status_code == 409

    async with database.session() as session:
        stored = await session.get(PolicyRule, rule.id)
        await session.delete(stored)
        await session.commit()

    deleted = await client.delete(f"/v1/friend-groups/{group_id}", headers=headers)
    assert deleted.status_code == 204
    async with database.session() as session:
        assert (await session.scalars(FriendGroupMember.__table__.select())).all() == []


async def test_group_delete_is_not_blocked_by_a_rule_for_another_group(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    headers = await auth(dana.id)
    scoped_group_id = (
        await client.post("/v1/friend-groups", json={"name": "Scoped"}, headers=headers)
    ).json()["id"]
    other_group_id = (
        await client.post("/v1/friend-groups", json={"name": "Other"}, headers=headers)
    ).json()["id"]
    await create_group_rule(database, user_id=dana.id, group_id=scoped_group_id)

    deleted = await client.delete(f"/v1/friend-groups/{other_group_id}", headers=headers)

    assert deleted.status_code == 204
    remaining = (await client.get("/v1/friend-groups", headers=headers)).json()["items"]
    assert [group["id"] for group in remaining] == [scoped_group_id]


async def test_group_name_is_bounded(database, client: httpx.AsyncClient, auth) -> None:
    dana = await create_user(database, display_name="Dana")
    headers = await auth(dana.id)

    too_long = await client.post(
        "/v1/friend-groups", json={"name": "x" * 61}, headers=headers
    )
    blank = await client.post("/v1/friend-groups", json={"name": "   "}, headers=headers)

    assert too_long.status_code == 422
    assert blank.status_code == 422


async def test_unknown_group_is_not_found(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")

    response = await client.get(
        f"/v1/friend-groups/{uuid4()}/members", headers=await auth(dana.id)
    )

    assert response.status_code == 404
