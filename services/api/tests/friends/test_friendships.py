"""Friendship request, decision, consent, and revocation rules (FEAT-003; C-001)."""

from __future__ import annotations

import logging

import httpx
from helpers import (
    create_friendship,
    create_pending_approval,
    create_shadow,
    create_thread,
    create_user,
)

from app.persistence.models.actions import Action, Approval
from app.persistence.models.conversations import Thread
from app.persistence.models.enums import (
    ActionStatus,
    ApprovalStatus,
    FriendshipStatus,
    ShadowConsent,
    ThreadStatus,
    UserStatus,
)
from app.persistence.models.social import Friendship


async def test_request_is_pending_for_both_parties(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")

    created = await client.post(
        "/v1/friendships",
        json={"addresseeId": jonas.id},
        headers=await auth(dana.id),
    )

    assert created.status_code == 201
    body = created.json()
    assert body["requesterId"] == dana.id
    assert body["addresseeId"] == jonas.id
    assert body["status"] == "pending"
    assert body["shadowConsent"] == "none"
    assert "respondedAt" not in body

    for user in (dana, jonas):
        listing = await client.get(
            "/v1/friendships", params={"status": "pending"}, headers=await auth(user.id)
        )
        assert listing.status_code == 200
        items = listing.json()["items"]
        assert len(items) == 1
        counterpart = items[0]["counterpart"]
        assert counterpart["id"] == (jonas.id if user.id == dana.id else dana.id)
        assert "email" not in counterpart


async def test_counterparts_never_expose_a_photo_key(
    database, client: httpx.AsyncClient, auth
) -> None:
    photo_key = "users/jonas/photo/secret.jpg"
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas", photo_url=photo_key)
    created = await client.post(
        "/v1/friendships",
        json={"addresseeId": jonas.id},
        headers=await auth(dana.id),
    )
    assert created.status_code == 201

    listing = await client.get(
        "/v1/friendships", params={"status": "pending"}, headers=await auth(dana.id)
    )

    assert listing.status_code == 200
    counterpart = listing.json()["items"][0]["counterpart"]
    # C-001 revision 2: the owner-scoped photo read never reaches another party.
    assert counterpart == {"id": jonas.id, "displayName": "Jonas"}
    assert photo_key not in listing.text
    assert "/v1/users/me/photo" not in listing.text


async def test_mutual_requests_merge_into_one_pending_friendship(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")

    first = await client.post(
        "/v1/friendships",
        json={"addresseeId": jonas.id},
        headers=await auth(dana.id),
    )
    second = await client.post(
        "/v1/friendships",
        json={"addresseeId": dana.id},
        headers=await auth(jonas.id),
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert second.json()["id"] == first.json()["id"]

    async with database.session() as session:
        rows = (await session.scalars(Friendship.__table__.select())).all()
    assert len(rows) == 1


async def test_accept_with_persistent_consent_is_visible_to_both_and_emits_events(
    database, client: httpx.AsyncClient, auth, caplog
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    created = await client.post(
        "/v1/friendships",
        json={"addresseeId": jonas.id},
        headers=await auth(dana.id),
    )
    friendship_id = created.json()["id"]

    with caplog.at_level(logging.INFO, logger="app.friends.analytics"):
        decided = await client.post(
            f"/v1/friendships/{friendship_id}/decision",
            json={"status": "accepted", "shadowConsent": "persistent"},
            headers=await auth(jonas.id),
        )

    assert decided.status_code == 200
    body = decided.json()
    assert body["status"] == "accepted"
    assert body["shadowConsent"] == "persistent"
    assert body["respondedAt"].endswith("+00:00") or body["respondedAt"].endswith("Z")

    for user, other in ((dana, jonas), (jonas, dana)):
        listing = await client.get("/v1/friendships", headers=await auth(user.id))
        items = listing.json()["items"]
        assert items[0]["friendship"]["shadowConsent"] == "persistent"
        assert items[0]["counterpart"]["id"] == other.id

    events = [getattr(record, "event", None) for record in caplog.records]
    assert "friend_request_accepted" in events
    assert "shadow_consent_granted" in events


async def test_accept_with_one_time_consent(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    created = await client.post(
        "/v1/friendships",
        json={"addresseeId": jonas.id},
        headers=await auth(dana.id),
    )

    decided = await client.post(
        f"/v1/friendships/{created.json()['id']}/decision",
        json={"status": "accepted", "shadowConsent": "one_time"},
        headers=await auth(jonas.id),
    )

    assert decided.status_code == 200
    assert decided.json()["shadowConsent"] == "one_time"


async def test_decline_records_no_reason_and_emits_no_acceptance_event(
    database, client: httpx.AsyncClient, auth, caplog
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    created = await client.post(
        "/v1/friendships",
        json={"addresseeId": jonas.id},
        headers=await auth(dana.id),
    )

    with caplog.at_level(logging.INFO, logger="app.friends.analytics"):
        decided = await client.post(
            f"/v1/friendships/{created.json()['id']}/decision",
            json={"status": "declined"},
            headers=await auth(jonas.id),
        )

    assert decided.status_code == 200
    body = decided.json()
    assert body["status"] == "declined"
    assert body["shadowConsent"] == "none"
    assert "reason" not in body
    assert "friend_request_accepted" not in [
        getattr(record, "event", None) for record in caplog.records
    ]


async def test_reaccepting_a_decided_request_conflicts(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    created = await client.post(
        "/v1/friendships",
        json={"addresseeId": jonas.id},
        headers=await auth(dana.id),
    )
    path = f"/v1/friendships/{created.json()['id']}/decision"
    await client.post(
        path,
        json={"status": "declined"},
        headers=await auth(jonas.id),
    )

    again = await client.post(
        path,
        json={"status": "accepted", "shadowConsent": "persistent"},
        headers=await auth(jonas.id),
    )

    assert again.status_code == 409
    assert again.headers["content-type"] == "application/problem+json"


async def test_only_the_addressee_may_decide(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    created = await client.post(
        "/v1/friendships",
        json={"addresseeId": jonas.id},
        headers=await auth(dana.id),
    )

    response = await client.post(
        f"/v1/friendships/{created.json()['id']}/decision",
        json={"status": "accepted", "shadowConsent": "persistent"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 403


async def test_duplicate_request_in_the_same_direction_conflicts(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    headers = await auth(dana.id)
    await client.post("/v1/friendships", json={"addresseeId": jonas.id}, headers=headers)

    duplicate = await client.post(
        "/v1/friendships", json={"addresseeId": jonas.id}, headers=headers
    )

    assert duplicate.status_code == 409


async def test_either_owner_can_change_and_withdraw_consent(
    database, client: httpx.AsyncClient, auth, caplog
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

    with caplog.at_level(logging.INFO, logger="app.friends.analytics"):
        changed = await client.patch(
            f"/v1/friendships/{friendship.id}",
            json={"shadowConsent": "one_time"},
            headers=await auth(dana.id),
        )
        withdrawn = await client.patch(
            f"/v1/friendships/{friendship.id}",
            json={"shadowConsent": "none"},
            headers=await auth(jonas.id),
        )

    assert changed.status_code == 200
    assert changed.json()["shadowConsent"] == "one_time"
    assert withdrawn.status_code == 200
    assert withdrawn.json()["shadowConsent"] == "none"
    assert "shadow_consent_granted" in [
        getattr(record, "event", None) for record in caplog.records
    ]


async def test_withdrawal_closes_the_thread_and_emits_evt_022(
    database, client: httpx.AsyncClient, auth, caplog
) -> None:
    """FEAT-010: withdrawal closes the open thread and emits consent_withdrawn."""
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    friendship = await create_friendship(
        database,
        requester_id=dana.id,
        addressee_id=jonas.id,
        status=FriendshipStatus.ACCEPTED,
        shadow_consent=ShadowConsent.PERSISTENT,
    )
    thread = await create_thread(database, requester_id=dana.id, addressee_id=jonas.id)

    with caplog.at_level(logging.INFO, logger="app.friends.analytics"):
        withdrawn = await client.patch(
            f"/v1/friendships/{friendship.id}",
            json={"shadowConsent": "none"},
            headers=await auth(jonas.id),
        )

    assert withdrawn.status_code == 200
    assert withdrawn.json()["shadowConsent"] == "none"

    async with database.session() as session:
        stored_friendship = await session.get(Friendship, friendship.id)
        assert stored_friendship.status == FriendshipStatus.ACCEPTED
        assert stored_friendship.shadow_consent == ShadowConsent.NONE
        stored_thread = await session.get(Thread, thread.id)
        assert stored_thread.status == ThreadStatus.CLOSED

    withdrawn_event = next(
        record
        for record in caplog.records
        if getattr(record, "event", None) == "consent_withdrawn"
    )
    assert withdrawn_event.eventId == "EVT-022"
    assert withdrawn_event.shadowConsent == "none"
    assert all(
        getattr(record, "event", None) != "shadow_consent_granted"
        for record in caplog.records
    )


async def test_either_owner_can_revoke_and_a_second_revoke_conflicts(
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

    revoked = await client.delete(
        f"/v1/friendships/{friendship.id}", headers=await auth(jonas.id)
    )
    again = await client.delete(
        f"/v1/friendships/{friendship.id}", headers=await auth(dana.id)
    )

    assert revoked.status_code == 204
    assert again.status_code == 409
    listing = await client.get("/v1/friendships", headers=await auth(dana.id))
    assert listing.json()["items"][0]["friendship"]["status"] == "revoked"


async def test_revoking_a_friendship_closes_threads_lapses_approvals_and_emits_one_event(
    database, client: httpx.AsyncClient, auth, caplog, outbox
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
    thread = await create_thread(
        database, requester_id=dana.id, addressee_id=jonas.id
    )
    shadow = await create_shadow(database, user_id=dana.id)
    action, approval = await create_pending_approval(
        database, thread=thread, owner_id=dana.id, shadow_id=shadow.id
    )
    caplog.set_level(logging.INFO, logger="app.friends.analytics")

    revoked = await client.delete(
        f"/v1/friendships/{friendship.id}", headers=await auth(dana.id)
    )

    assert revoked.status_code == 204
    async with database.session() as session:
        assert (await session.get(Friendship, friendship.id)).status is (
            FriendshipStatus.REVOKED
        )
        assert (await session.get(Thread, thread.id)).status is ThreadStatus.CLOSED
        assert (await session.get(Approval, approval.id)).status is ApprovalStatus.EXPIRED
        # The plan lapses; it is never executed.
        assert (await session.get(Action, action.id)).status is ActionStatus.PROPOSED

    events = [
        record
        for record in caplog.records
        if getattr(record, "event", None) == "friendship_revoked"
    ]
    assert len(events) == 1
    assert events[0].eventId == "EVT-037"
    assert events[0].userId == dana.id
    # The other owner is not notified; the change is read from Friends or the thread.
    assert outbox.messages == []


async def test_a_revoked_friendship_reconnects_and_old_threads_stay_closed(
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
    old_thread = await create_thread(
        database, requester_id=dana.id, addressee_id=jonas.id
    )
    revoked = await client.delete(
        f"/v1/friendships/{friendship.id}", headers=await auth(dana.id)
    )
    assert revoked.status_code == 204

    reconnected = await client.post(
        "/v1/friendships",
        json={"addresseeId": jonas.id},
        headers=await auth(dana.id),
    )

    assert reconnected.status_code == 201
    new_friendship = reconnected.json()
    assert new_friendship["status"] == "pending"
    assert new_friendship["shadowConsent"] == "none"

    accepted = await client.post(
        f"/v1/friendships/{new_friendship['id']}/decision",
        json={"status": "accepted", "shadowConsent": "persistent"},
        headers=await auth(jonas.id),
    )
    assert accepted.status_code == 200
    assert accepted.json()["status"] == "accepted"

    async with database.session() as session:
        # The reconnection creates no write path into the closed thread.
        assert (await session.get(Thread, old_thread.id)).status is ThreadStatus.CLOSED
        assert (await session.get(Friendship, friendship.id)).status is (
            FriendshipStatus.ACCEPTED
        )


async def test_deleted_addressee_is_not_contactable_and_disappears_from_lists(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    await create_friendship(
        database,
        requester_id=dana.id,
        addressee_id=jonas.id,
        status=FriendshipStatus.ACCEPTED,
        shadow_consent=ShadowConsent.PERSISTENT,
    )

    async with database.session() as session:
        stored = await session.get(type(jonas), jonas.id)
        stored.status = UserStatus.DELETED
        await session.commit()

    listing = await client.get("/v1/friendships", headers=await auth(dana.id))
    assert listing.status_code == 200
    assert listing.json()["items"] == []

    request = await client.post(
        "/v1/friendships",
        json={"addresseeId": jonas.id},
        headers=await auth(dana.id),
    )
    assert request.status_code == 404


async def test_request_to_a_deleted_account_is_not_found(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    deleted = await create_user(
        database, display_name="Gone", status=UserStatus.DELETED
    )

    response = await client.post(
        "/v1/friendships",
        json={"addresseeId": deleted.id},
        headers=await auth(dana.id),
    )

    assert response.status_code == 404


async def test_friendships_page_with_a_cursor(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    others = [await create_user(database, display_name=f"Friend {index}") for index in range(3)]
    for other in others:
        await create_friendship(
            database,
            requester_id=dana.id,
            addressee_id=other.id,
            status=FriendshipStatus.ACCEPTED,
        )

    first = await client.get(
        "/v1/friendships", params={"limit": 2}, headers=await auth(dana.id)
    )
    second = await client.get(
        "/v1/friendships",
        params={"limit": 2, "cursor": first.json()["nextCursor"]},
        headers=await auth(dana.id),
    )

    assert len(first.json()["items"]) == 2
    assert first.json()["nextCursor"]
    assert len(second.json()["items"]) == 1
    assert second.json()["nextCursor"] is None


async def test_invalid_cursor_is_a_bad_request(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")

    response = await client.get(
        "/v1/friendships",
        params={"cursor": "not-a-cursor"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 400


async def test_protected_routes_require_a_bearer_session(client: httpx.AsyncClient) -> None:
    response = await client.get("/v1/friendships")

    assert response.status_code == 401
    assert response.headers["content-type"] == "application/problem+json"
