"""Invitation creation, resolution, expiry, and consent resume (FEAT-003; Flow 2)."""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
from helpers import create_friendship, create_invite, create_user

from app.persistence.models.enums import FriendshipStatus, InviteStatus, ShadowConsent
from app.persistence.models.social import Friendship, Invite


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _parse(value: str) -> datetime:
    return datetime.fromisoformat(value)


async def test_create_invite_issues_one_link_and_lists_it_pending(
    database, client: httpx.AsyncClient, auth, caplog
) -> None:
    dana = await create_user(database, display_name="Dana")

    with caplog.at_level(logging.INFO, logger="app.friends.analytics"):
        created = await client.post(
            "/v1/invites",
            json={"invitedEmail": "jonas@example.test"},
            headers=await auth(dana.id),
        )

    assert created.status_code == 201
    body = created.json()
    assert body["invite"]["status"] == "pending"
    assert body["invite"]["invitedEmail"] == "jonas@example.test"
    assert body["token"]
    assert "tokenHash" not in created.text
    lifetime = _parse(body["invite"]["expiresAt"]) - _parse(body["invite"]["createdAt"])
    assert lifetime == timedelta(days=7)
    assert "invite_sent" in [getattr(record, "event", None) for record in caplog.records]

    listing = await client.get("/v1/invites", headers=await auth(dana.id))
    assert listing.status_code == 200
    items = listing.json()["items"]
    assert len(items) == 1
    assert items[0]["status"] == "pending"
    assert "tokenHash" not in listing.text
    assert "token" not in items[0]


async def test_create_invite_enqueues_the_single_use_link_job(
    database, client: httpx.AsyncClient, auth, outbox, fake_redis
) -> None:
    dana = await create_user(database, display_name="Dana")

    created = await client.post(
        "/v1/invites",
        json={"invitedEmail": "jonas@example.test"},
        headers=await auth(dana.id),
    )

    assert created.status_code == 201
    token = created.json()["token"]
    # The API hands the invite to the notification worker, not the direct transport.
    assert outbox.messages == []
    queued = fake_redis.sorted["worker:queue:notifications.deliver"]
    assert len(queued) == 1
    envelope = json.loads(next(iter(queued)))
    assert envelope["topic"] == "notifications.deliver"
    assert envelope["attempt"] == 1
    assert envelope["job_id"] == envelope["payload"]["notificationId"]
    assert envelope["job_id"].startswith("invite:")
    payload = envelope["payload"]
    assert payload["kind"] == "invite"
    assert payload["userId"] == dana.id
    assert payload["emailTo"] == "jonas@example.test"
    assert payload["variables"]["inviter"] == "Dana"
    assert token in payload["variables"]["link"]
    assert "seven days" not in json.dumps(payload)


async def test_invite_survives_a_queue_and_provider_failure_and_records_it(
    database, client: httpx.AsyncClient, auth, outbox, fake_redis, caplog
) -> None:
    dana = await create_user(database, display_name="Dana")
    # The queue is down and the direct fallback transport refuses the message.
    fake_redis.fail_zadd = True
    outbox.error = RuntimeError("smtp refused")

    with caplog.at_level(logging.WARNING):
        created = await client.post(
            "/v1/invites",
            json={"invitedEmail": "jonas@example.test"},
            headers=await auth(dana.id),
        )

    assert created.status_code == 201
    token = created.json()["token"]
    assert outbox.messages == []

    listing = await client.get("/v1/invites", headers=await auth(dana.id))
    assert listing.status_code == 200
    assert [item["status"] for item in listing.json()["items"]] == ["pending"]

    context = await client.get(f"/v1/invites/{token}")
    assert context.status_code == 200

    failures = [
        record
        for record in caplog.records
        if getattr(record, "reason", None) == "delivery_failed"
    ]
    assert len(failures) == 1
    assert failures[0].deliveryStatus == "failed"
    assert "jonas@example.test" not in failures[0].getMessage()


async def test_public_invite_context_resumes_a_signed_out_recipient(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    created = await client.post("/v1/invites", headers=await auth(dana.id))
    token = created.json()["token"]

    context = await client.get(f"/v1/invites/{token}")

    assert context.status_code == 200
    body = context.json()
    assert body["inviter"]["id"] == dana.id
    assert body["inviter"]["displayName"] == "Dana"
    assert body["invite"]["status"] == "pending"
    assert "invitedEmail" not in body["invite"]
    assert "tokenHash" not in context.text

    unknown = await client.get(f"/v1/invites/{'x' * 40}")
    assert unknown.status_code == 404


async def test_invite_context_never_exposes_a_photo_key(
    database, client: httpx.AsyncClient, auth
) -> None:
    photo_key = "users/dana/photo/secret.jpg"
    dana = await create_user(database, display_name="Dana", photo_url=photo_key)
    created = await client.post("/v1/invites", headers=await auth(dana.id))
    token = created.json()["token"]

    context = await client.get(f"/v1/invites/{token}")

    assert context.status_code == 200
    # C-001 revision 2: the inviter projection carries no owner photo reference.
    assert context.json()["inviter"] == {"id": dana.id, "displayName": "Dana"}
    assert photo_key not in context.text
    assert "/v1/users/me/photo" not in context.text


async def test_resolve_invite_creates_a_pending_friendship_and_is_single_use(
    database, client: httpx.AsyncClient, auth, caplog
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    created = await client.post("/v1/invites", headers=await auth(dana.id))
    token = created.json()["token"]
    key = str(uuid4())

    with caplog.at_level(logging.INFO, logger="app.friends.analytics"):
        resolved = await client.post(
            f"/v1/invites/{token}/resolution",
            json={"shadowConsent": "one_time"},
            headers={**(await auth(jonas.id)), "Idempotency-Key": key},
        )

        replay = await client.post(
            f"/v1/invites/{token}/resolution",
            json={"shadowConsent": "one_time"},
            headers={**(await auth(jonas.id)), "Idempotency-Key": key},
        )

    assert resolved.status_code == 200
    body = resolved.json()
    assert body["status"] == "pending"
    assert body["shadowConsent"] == "one_time"
    assert body["requesterId"] == dana.id
    assert body["addresseeId"] == jonas.id
    assert replay.status_code == 200
    assert replay.json() == body

    listing = await client.get("/v1/invites", headers=await auth(dana.id))
    invite = listing.json()["items"][0]
    assert invite["status"] == "resolved"
    assert invite["friendshipId"] == body["id"]

    second_key = str(uuid4())
    reused = await client.post(
        f"/v1/invites/{token}/resolution",
        json={"shadowConsent": "persistent"},
        headers={**(await auth(jonas.id)), "Idempotency-Key": second_key},
    )
    assert reused.status_code == 409

    async with database.session() as session:
        rows = (await session.scalars(Friendship.__table__.select())).all()
    assert len(rows) == 1

    events = [getattr(record, "event", None) for record in caplog.records]
    assert events.count("friend_request_received") == 1
    assert events.count("shadow_consent_granted") == 1


async def test_invite_resolution_requires_an_idempotency_key(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    token = (await client.post("/v1/invites", headers=await auth(dana.id))).json()["token"]

    response = await client.post(
        f"/v1/invites/{token}/resolution",
        json={"shadowConsent": "persistent"},
        headers=await auth(jonas.id),
    )

    assert response.status_code == 422


async def test_an_invite_after_revocation_reconnects_with_fresh_consent(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    revoked = await create_friendship(
        database,
        requester_id=dana.id,
        addressee_id=jonas.id,
        status=FriendshipStatus.REVOKED,
        shadow_consent=ShadowConsent.NONE,
    )
    created = await client.post("/v1/invites", headers=await auth(dana.id))
    token = created.json()["token"]

    resolved = await client.post(
        f"/v1/invites/{token}/resolution",
        json={"shadowConsent": "persistent"},
        headers={**(await auth(jonas.id)), "Idempotency-Key": str(uuid4())},
    )

    assert resolved.status_code == 200
    body = resolved.json()
    assert body["status"] == "pending"
    assert body["shadowConsent"] == "persistent"
    assert body["requesterId"] == dana.id

    # The pair holds one friendship row per direction, so the fresh connection
    # reactivates it; the earlier threads are closed by the revocation itself.
    async with database.session() as session:
        assert (await session.get(Friendship, revoked.id)).status is (
            FriendshipStatus.PENDING
        )


async def test_owner_cannot_resolve_their_own_invite(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    token = (await client.post("/v1/invites", headers=await auth(dana.id))).json()["token"]

    response = await client.post(
        f"/v1/invites/{token}/resolution",
        json={"shadowConsent": "persistent"},
        headers={**(await auth(dana.id)), "Idempotency-Key": str(uuid4())},
    )

    assert response.status_code == 403


async def test_expired_invite_is_rejected_without_a_friendship(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    token = "expired-token-value"
    invite = await create_invite(
        database,
        owner_id=dana.id,
        token_hash=_hash(token),
        expires_at=datetime.now(UTC) - timedelta(hours=1),
    )

    context = await client.get(f"/v1/invites/{token}")
    assert context.status_code == 404

    async with database.session() as session:
        stored = await session.get(Invite, invite.id)
        assert stored.status == InviteStatus.EXPIRED

    resolved = await client.post(
        f"/v1/invites/{token}/resolution",
        json={"shadowConsent": "persistent"},
        headers={**(await auth(jonas.id)), "Idempotency-Key": str(uuid4())},
    )
    assert resolved.status_code == 409

    async with database.session() as session:
        assert (await session.scalars(Friendship.__table__.select())).all() == []


async def test_revoked_invite_cannot_resolve(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    token = "revoked-token-value"
    await create_invite(
        database,
        owner_id=dana.id,
        token_hash=_hash(token),
        status=InviteStatus.REVOKED,
    )

    response = await client.post(
        f"/v1/invites/{token}/resolution",
        json={"shadowConsent": "persistent"},
        headers={**(await auth(jonas.id)), "Idempotency-Key": str(uuid4())},
    )

    assert response.status_code == 409


async def test_resolution_resumes_an_existing_pending_friendship(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    existing = await create_friendship(
        database,
        requester_id=dana.id,
        addressee_id=jonas.id,
        status=FriendshipStatus.PENDING,
    )
    token = (await client.post("/v1/invites", headers=await auth(dana.id))).json()["token"]

    resolved = await client.post(
        f"/v1/invites/{token}/resolution",
        json={"shadowConsent": "persistent"},
        headers={**(await auth(jonas.id)), "Idempotency-Key": str(uuid4())},
    )

    assert resolved.status_code == 200
    assert resolved.json()["id"] == existing.id
    assert resolved.json()["shadowConsent"] == ShadowConsent.PERSISTENT.value

    async with database.session() as session:
        assert len((await session.scalars(Friendship.__table__.select())).all()) == 1


async def test_invite_email_must_be_an_address(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")

    response = await client.post(
        "/v1/invites",
        json={"invitedEmail": "not-an-address"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 422


async def test_decline_consumes_the_invite_and_closes_the_friendship_atomically(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    token = (await client.post("/v1/invites", headers=await auth(dana.id))).json()["token"]
    key = str(uuid4())

    dropped = await client.post(
        f"/v1/invites/{token}/decline",
        headers={**(await auth(jonas.id)), "Idempotency-Key": key},
    )

    assert dropped.status_code == 200
    body = dropped.json()
    assert body["invite"]["status"] == "resolved"
    assert body["friendship"]["status"] == "declined"
    assert body["friendship"]["shadowConsent"] == "none"
    assert body["friendship"]["requesterId"] == dana.id
    assert body["friendship"]["addresseeId"] == jonas.id
    assert body["friendship"]["respondedAt"]
    assert "reason" not in dropped.text

    listing = await client.get("/v1/invites", headers=await auth(dana.id))
    invite = listing.json()["items"][0]
    assert invite["status"] == "resolved"
    assert invite["friendshipId"] == body["friendship"]["id"]

    async with database.session() as session:
        rows = (await session.scalars(Friendship.__table__.select())).all()
        stored_invite = await session.get(Invite, body["invite"]["id"])
        stored_friendship = await session.get(Friendship, body["friendship"]["id"])
    assert len(rows) == 1
    assert stored_friendship.status == FriendshipStatus.DECLINED
    assert stored_invite.status == InviteStatus.RESOLVED


async def test_decline_replays_with_the_same_key_and_rejects_a_second_decline(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    token = (await client.post("/v1/invites", headers=await auth(dana.id))).json()["token"]
    key = str(uuid4())

    first = await client.post(
        f"/v1/invites/{token}/decline",
        headers={**(await auth(jonas.id)), "Idempotency-Key": key},
    )
    replay = await client.post(
        f"/v1/invites/{token}/decline",
        headers={**(await auth(jonas.id)), "Idempotency-Key": key},
    )
    second = await client.post(
        f"/v1/invites/{token}/decline",
        headers={**(await auth(jonas.id)), "Idempotency-Key": str(uuid4())},
    )

    assert first.status_code == 200
    assert replay.status_code == 200
    assert replay.json() == first.json()
    assert second.status_code == 409

    async with database.session() as session:
        assert len((await session.scalars(Friendship.__table__.select())).all()) == 1


async def test_decline_requires_an_idempotency_key(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    token = (await client.post("/v1/invites", headers=await auth(dana.id))).json()["token"]

    response = await client.post(
        f"/v1/invites/{token}/decline",
        headers=await auth(jonas.id),
    )

    assert response.status_code == 422


async def test_owner_cannot_decline_their_own_invite(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    token = (await client.post("/v1/invites", headers=await auth(dana.id))).json()["token"]

    response = await client.post(
        f"/v1/invites/{token}/decline",
        headers={**(await auth(dana.id)), "Idempotency-Key": str(uuid4())},
    )

    assert response.status_code == 403


async def test_expired_invite_cannot_be_declined(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    token = "expired-decline-token"
    invite = await create_invite(
        database,
        owner_id=dana.id,
        token_hash=_hash(token),
        expires_at=datetime.now(UTC) - timedelta(hours=1),
    )

    response = await client.post(
        f"/v1/invites/{token}/decline",
        headers={**(await auth(jonas.id)), "Idempotency-Key": str(uuid4())},
    )

    assert response.status_code == 409

    async with database.session() as session:
        stored = await session.get(Invite, invite.id)
        assert stored.status == InviteStatus.EXPIRED
        assert (await session.scalars(Friendship.__table__.select())).all() == []


async def test_decline_closes_an_existing_pending_friendship_without_duplicating_it(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    existing = await create_friendship(
        database,
        requester_id=dana.id,
        addressee_id=jonas.id,
        status=FriendshipStatus.PENDING,
        shadow_consent=ShadowConsent.ONE_TIME,
    )
    token = (await client.post("/v1/invites", headers=await auth(dana.id))).json()["token"]

    dropped = await client.post(
        f"/v1/invites/{token}/decline",
        headers={**(await auth(jonas.id)), "Idempotency-Key": str(uuid4())},
    )

    assert dropped.status_code == 200
    assert dropped.json()["friendship"]["id"] == existing.id
    assert dropped.json()["friendship"]["status"] == "declined"
    assert dropped.json()["friendship"]["shadowConsent"] == "none"

    async with database.session() as session:
        rows = (await session.scalars(Friendship.__table__.select())).all()
        stored = await session.get(Friendship, existing.id)
        assert len(rows) == 1
        assert stored.status == FriendshipStatus.DECLINED
