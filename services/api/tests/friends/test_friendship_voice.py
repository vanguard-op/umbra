"""The voice one owner gives one friend (FEAT-013; C-001 revision 16, Screen 9)."""

from __future__ import annotations

import logging
from uuid import uuid4

import httpx
import pytest
from helpers import create_friendship, create_user
from sqlalchemy import UniqueConstraint
from sqlalchemy.exc import IntegrityError

from app.persistence.models.enums import (
    EmojiUse,
    FriendshipStatus,
    ReplyLength,
    ShadowConsent,
    ShadowFormality,
    ShadowTone,
)
from app.persistence.models.social import FriendshipVoice

_VOICE = {
    "tone": "warm",
    "formality": "casual",
    "replyLength": "brief",
    "emojiUse": "frequent",
}


async def _accepted_friendship(database):
    dana = await create_user(database, display_name="Dana")
    jonas = await create_user(database, display_name="Jonas")
    friendship = await create_friendship(
        database,
        requester_id=dana.id,
        addressee_id=jonas.id,
        status=FriendshipStatus.ACCEPTED,
        shadow_consent=ShadowConsent.PERSISTENT,
    )
    return dana, jonas, friendship


async def test_put_creates_and_get_round_trips_the_override(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _, friendship = await _accepted_friendship(database)

    saved = await client.put(
        f"/v1/friendships/{friendship.id}/voice",
        json=_VOICE,
        headers=await auth(dana.id),
    )

    assert saved.status_code == 200, saved.text
    body = saved.json()
    assert body["userId"] == dana.id
    assert body["friendshipId"] == friendship.id
    assert body["tone"] == "warm"
    assert body["formality"] == "casual"
    assert body["replyLength"] == "brief"
    assert body["emojiUse"] == "frequent"
    assert body["createdAt"] == body["updatedAt"]

    read = await client.get(
        f"/v1/friendships/{friendship.id}/voice", headers=await auth(dana.id)
    )
    assert read.status_code == 200
    assert read.json() == body


async def test_put_replaces_the_existing_override(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _, friendship = await _accepted_friendship(database)
    first = await client.put(
        f"/v1/friendships/{friendship.id}/voice",
        json=_VOICE,
        headers=await auth(dana.id),
    )

    second = await client.put(
        f"/v1/friendships/{friendship.id}/voice",
        json={
            "tone": "formal",
            "formality": "formal",
            "replyLength": "detailed",
            "emojiUse": "never",
        },
        headers=await auth(dana.id),
    )

    assert second.status_code == 200
    assert second.json()["id"] == first.json()["id"]
    assert second.json()["tone"] == "formal"
    assert second.json()["formality"] == "formal"
    assert second.json()["replyLength"] == "detailed"
    assert second.json()["emojiUse"] == "never"


async def test_get_returns_404_when_no_override_is_set(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _, friendship = await _accepted_friendship(database)

    response = await client.get(
        f"/v1/friendships/{friendship.id}/voice", headers=await auth(dana.id)
    )

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")


async def test_delete_removes_the_override_and_is_idempotent(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _, friendship = await _accepted_friendship(database)
    await client.put(
        f"/v1/friendships/{friendship.id}/voice",
        json=_VOICE,
        headers=await auth(dana.id),
    )

    removed = await client.delete(
        f"/v1/friendships/{friendship.id}/voice", headers=await auth(dana.id)
    )
    again = await client.delete(
        f"/v1/friendships/{friendship.id}/voice", headers=await auth(dana.id)
    )
    read = await client.get(
        f"/v1/friendships/{friendship.id}/voice", headers=await auth(dana.id)
    )

    assert removed.status_code == 204
    assert again.status_code == 204
    assert read.status_code == 404


async def test_an_override_is_visible_only_to_its_owner(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, jonas, friendship = await _accepted_friendship(database)
    await client.put(
        f"/v1/friendships/{friendship.id}/voice",
        json=_VOICE,
        headers=await auth(dana.id),
    )

    other_read = await client.get(
        f"/v1/friendships/{friendship.id}/voice", headers=await auth(jonas.id)
    )
    assert other_read.status_code == 404

    jonas_voice = {
        "tone": "plain",
        "formality": "neutral",
        "replyLength": "balanced",
        "emojiUse": "sparing",
    }
    saved = await client.put(
        f"/v1/friendships/{friendship.id}/voice",
        json=jonas_voice,
        headers=await auth(jonas.id),
    )
    assert saved.status_code == 200
    assert saved.json()["userId"] == jonas.id

    dana_read = await client.get(
        f"/v1/friendships/{friendship.id}/voice", headers=await auth(dana.id)
    )
    assert dana_read.status_code == 200
    assert dana_read.json()["userId"] == dana.id
    assert dana_read.json()["tone"] == "warm"


async def test_a_non_participant_is_forbidden(
    database, client: httpx.AsyncClient, auth
) -> None:
    _, _, friendship = await _accepted_friendship(database)
    stranger = await create_user(database, display_name="Sam")

    read = await client.get(
        f"/v1/friendships/{friendship.id}/voice", headers=await auth(stranger.id)
    )
    write = await client.put(
        f"/v1/friendships/{friendship.id}/voice",
        json=_VOICE,
        headers=await auth(stranger.id),
    )
    removed = await client.delete(
        f"/v1/friendships/{friendship.id}/voice", headers=await auth(stranger.id)
    )

    assert read.status_code == 403
    assert write.status_code == 403
    assert removed.status_code == 403


@pytest.mark.parametrize("status", [FriendshipStatus.BLOCKED, FriendshipStatus.REVOKED])
async def test_a_blocked_or_revoked_friendship_is_a_conflict(
    database, client: httpx.AsyncClient, auth, status: FriendshipStatus
) -> None:
    dana, _, friendship = await _accepted_friendship(database)
    async with database.session() as session:
        row = await session.get(type(friendship), friendship.id)
        row.status = status
        await session.commit()

    response = await client.put(
        f"/v1/friendships/{friendship.id}/voice",
        json=_VOICE,
        headers=await auth(dana.id),
    )

    assert response.status_code == 409


async def test_unknown_friendship_is_not_found(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana = await create_user(database, display_name="Dana")

    response = await client.get(
        f"/v1/friendships/{uuid4()}/voice", headers=await auth(dana.id)
    )

    assert response.status_code == 404


async def test_put_requires_all_four_fields(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _, friendship = await _accepted_friendship(database)

    response = await client.put(
        f"/v1/friendships/{friendship.id}/voice",
        json={"tone": "warm"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 422


async def test_put_rejects_an_unknown_voice_value(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _, friendship = await _accepted_friendship(database)

    response = await client.put(
        f"/v1/friendships/{friendship.id}/voice",
        json={**_VOICE, "emojiUse": "always"},
        headers=await auth(dana.id),
    )

    assert response.status_code == 422


async def test_a_saved_friendship_voice_emits_evt_038(
    database, client: httpx.AsyncClient, auth, caplog
) -> None:
    dana, _, friendship = await _accepted_friendship(database)

    with caplog.at_level(logging.INFO, logger="app.friends.analytics"):
        response = await client.put(
            f"/v1/friendships/{friendship.id}/voice",
            json=_VOICE,
            headers=await auth(dana.id),
        )

    assert response.status_code == 200
    record = next(
        record for record in caplog.records if getattr(record, "event", None) == "voice_updated"
    )
    assert record.eventId == "EVT-038"
    assert record.scope == "friendship"
    assert record.tone == "warm"
    assert record.userId == dana.id


async def test_one_override_per_owner_and_friendship(
    database, client: httpx.AsyncClient, auth
) -> None:
    dana, _, friendship = await _accepted_friendship(database)
    await client.put(
        f"/v1/friendships/{friendship.id}/voice",
        json=_VOICE,
        headers=await auth(dana.id),
    )

    unique_sets = {
        tuple(sorted(constraint.columns.keys()))
        for constraint in FriendshipVoice.__table__.constraints
        if isinstance(constraint, UniqueConstraint)
    }
    assert ("friendship_id", "user_id") in unique_sets

    async with database.session() as session:
        session.add(
            FriendshipVoice(
                id=str(uuid4()),
                user_id=dana.id,
                friendship_id=friendship.id,
                tone=ShadowTone.PLAIN,
                formality=ShadowFormality.NEUTRAL,
                reply_length=ReplyLength.BALANCED,
                emoji_use=EmojiUse.SPARING,
                created_at=friendship.created_at,
                updated_at=friendship.created_at,
            )
        )
        with pytest.raises(IntegrityError):
            await session.commit()
