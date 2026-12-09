"""Friend-group CRUD, unique names, and the atomic policy-scope delete (FEAT-005)."""

from __future__ import annotations

import logging
from uuid import uuid4

import httpx
import pytest
from helpers import create_group_rule, create_user
from sqlalchemy import select

from app.errors import ProblemException
from app.friends import repository
from app.persistence.models.enums import PolicyDecision
from app.persistence.models.policy import PolicyRule
from app.persistence.models.social import FriendGroup, FriendGroupMember
from app.policy.resolver import PolicyReason, ResolutionScope
from app.policy.service import PolicyService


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


async def test_duplicate_group_name_is_rejected_on_create(
    database, client: httpx.AsyncClient, auth
) -> None:
    """FEAT-005, Screen 25: a name another group holds is a 409 conflict."""
    dana = await create_user(database, display_name="Dana")
    headers = await auth(dana.id)
    created = await client.post(
        "/v1/friend-groups", json={"name": "Family"}, headers=headers
    )
    assert created.status_code == 201

    for name in ("Family", " family ", "FAMILY"):
        duplicate = await client.post(
            "/v1/friend-groups", json={"name": name}, headers=headers
        )
        assert duplicate.status_code == 409
        assert duplicate.headers["content-type"].startswith("application/problem+json")
        assert duplicate.json()["detail"] == "Another group already uses this name."

    listing = await client.get("/v1/friend-groups", headers=headers)
    assert [item["name"] for item in listing.json()["items"]] == ["Family"]


async def test_duplicate_group_name_is_rejected_on_rename(
    database, client: httpx.AsyncClient, auth
) -> None:
    """FEAT-005, Screen 26: a rename to a sibling's name is a 409 conflict."""
    dana = await create_user(database, display_name="Dana")
    headers = await auth(dana.id)
    family = await client.post(
        "/v1/friend-groups", json={"name": "Family"}, headers=headers
    )
    friends = await client.post(
        "/v1/friend-groups", json={"name": "Friends"}, headers=headers
    )
    friends_id = friends.json()["id"]

    duplicate = await client.patch(
        f"/v1/friend-groups/{friends_id}",
        json={"name": "  FAMILY  "},
        headers=headers,
    )

    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == "Another group already uses this name."
    listing = await client.get("/v1/friend-groups", headers=headers)
    names = {item["id"]: item["name"] for item in listing.json()["items"]}
    assert names[friends_id] == "Friends"

    unchanged = await client.patch(
        f"/v1/friend-groups/{family.json()['id']}",
        json={"name": " Family "},
        headers=headers,
    )
    assert unchanged.status_code == 200
    assert unchanged.json()["name"] == "Family"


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


async def test_group_delete_removes_members_and_rules_and_falls_back(
    database, client: httpx.AsyncClient, auth
) -> None:
    """FEAT-005, Screen 26: one confirmed delete removes memberships and rules."""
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
    rule = await create_group_rule(
        database,
        user_id=dana.id,
        group_id=group_id,
        decision=PolicyDecision.BLOCK,
    )

    async with database.session() as session:
        before = await PolicyService.for_session(session).resolve_for_user(
            dana.id,
            action_category=rule.action_category,
            scope=ResolutionScope(group_ids=frozenset({group_id})),
        )
    assert before.reason is PolicyReason.GROUP_RULE

    deleted = await client.delete(f"/v1/friend-groups/{group_id}", headers=headers)

    assert deleted.status_code == 204
    async with database.session() as session:
        assert await session.get(FriendGroup, group_id) is None
        members = (
            await session.scalars(
                select(FriendGroupMember).where(
                    FriendGroupMember.group_id == group_id
                )
            )
        ).all()
        assert members == []
        assert await session.get(PolicyRule, rule.id) is None
        after = await PolicyService.for_session(session).resolve_for_user(
            dana.id,
            action_category=rule.action_category,
            scope=ResolutionScope(group_ids=frozenset({group_id})),
        )
    assert after.reason is PolicyReason.DEFAULT


async def test_group_delete_failure_rolls_back_rules_and_members(
    database,
    client: httpx.AsyncClient,
    auth,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A failed delete leaves the group, its memberships, and its rules intact."""
    caplog.set_level(logging.INFO, logger="app.telemetry")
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

    async def refuse(*_args: object, **_kwargs: object) -> None:
        raise ProblemException(
            status=503, detail="The data store could not complete the delete."
        )

    monkeypatch.setattr(repository, "delete_group", refuse)

    failed = await client.delete(f"/v1/friend-groups/{group_id}", headers=headers)

    assert failed.status_code == 503
    assert failed.headers["content-type"].startswith("application/problem+json")
    async with database.session() as session:
        assert await session.get(FriendGroup, group_id) is not None
        members = (
            await session.scalars(
                select(FriendGroupMember).where(
                    FriendGroupMember.group_id == group_id
                )
            )
        ).all()
        assert [member.user_id for member in members] == [jonas.id]
        assert await session.get(PolicyRule, rule.id) is not None
    events = [
        record
        for record in caplog.records
        if getattr(record, "event", None) == "policy_rule_changed"
    ]
    assert events == []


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
    async with database.session() as session:
        assert (
            await session.scalars(
                select(PolicyRule).where(PolicyRule.scope_id == scoped_group_id)
            )
        ).all() != []


async def test_group_name_is_bounded(database, client: httpx.AsyncClient, auth) -> None:
    dana = await create_user(database, display_name="Dana")
    headers = await auth(dana.id)

    longest = await client.post(
        "/v1/friend-groups", json={"name": "x" * 60}, headers=headers
    )
    too_long = await client.post(
        "/v1/friend-groups", json={"name": "y" * 61}, headers=headers
    )
    blank = await client.post("/v1/friend-groups", json={"name": "   "}, headers=headers)

    assert longest.status_code == 201
    assert len(longest.json()["name"]) == 60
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
