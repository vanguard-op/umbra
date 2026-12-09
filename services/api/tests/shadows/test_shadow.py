"""The owner's shadow: read, rename, retune, and tone preview (Screens 5 and 18)."""

from __future__ import annotations

import asyncio
import logging

from app.persistence.models.enums import (
    EmojiUse,
    ReplyLength,
    ShadowFormality,
    ShadowTone,
    UserRole,
)
from app.shadows.preview import GeneratedPreview


def _auth(harness, user) -> dict[str, str]:
    return asyncio.run(harness.headers_for(user))


def test_get_returns_the_owners_shadow(client, harness):
    user = harness.add_owner(name="Echo", tone=ShadowTone.WARM)

    response = client.get("/v1/shadows/me", headers=_auth(harness, user))

    assert response.status_code == 200
    assert response.json() == {
        "id": harness.shadows.rows[user.id].id,
        "userId": user.id,
        "name": "Echo",
        "tone": "warm",
        "formality": "neutral",
        "replyLength": "balanced",
        "emojiUse": "sparing",
        "status": "active",
        "modelVersion": "test-model",
        "createdAt": response.json()["createdAt"],
    }


def test_missing_shadow_is_not_found(client, harness, problem):
    user = harness.add_owner(with_shadow=False)

    problem(client.get("/v1/shadows/me", headers=_auth(harness, user)), 404)


def test_update_sets_name_and_tone(client, harness):
    user = harness.add_owner()

    response = client.patch(
        "/v1/shadows/me",
        headers=_auth(harness, user),
        json={"name": "Quiet Echo", "tone": "formal"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["name"] == "Quiet Echo"
    assert payload["tone"] == "formal"
    assert harness.shadows.rows[user.id].tone is ShadowTone.FORMAL
    assert harness.transaction.commits == 1


def test_creation_sets_the_specified_voice_defaults(harness):
    user = harness.add_owner(with_shadow=False)

    shadow = asyncio.run(harness.service.create_default(user.id))

    assert shadow.formality is ShadowFormality.NEUTRAL
    assert shadow.reply_length is ReplyLength.BALANCED
    assert shadow.emoji_use is EmojiUse.SPARING


def test_update_sets_every_voice_field(client, harness):
    user = harness.add_owner()

    response = client.patch(
        "/v1/shadows/me",
        headers=_auth(harness, user),
        json={
            "tone": "warm",
            "formality": "casual",
            "replyLength": "brief",
            "emojiUse": "frequent",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["tone"] == "warm"
    assert payload["formality"] == "casual"
    assert payload["replyLength"] == "brief"
    assert payload["emojiUse"] == "frequent"
    stored = harness.shadows.rows[user.id]
    assert stored.formality is ShadowFormality.CASUAL
    assert stored.reply_length is ReplyLength.BRIEF
    assert stored.emoji_use is EmojiUse.FREQUENT
    assert harness.transaction.commits == 1


def test_a_saved_voice_change_emits_evt_038(client, harness, caplog):
    user = harness.add_owner()

    with caplog.at_level(logging.INFO, logger="app.shadows.analytics"):
        response = client.patch(
            "/v1/shadows/me",
            headers=_auth(harness, user),
            json={"formality": "formal"},
        )

    assert response.status_code == 200
    record = next(
        record for record in caplog.records if getattr(record, "event", None) == "voice_updated"
    )
    assert record.eventId == "EVT-038"
    assert record.scope == "shadow"
    assert record.tone == "plain"
    assert record.userId == user.id


def test_a_name_change_emits_no_voice_event(client, harness, caplog):
    user = harness.add_owner()

    with caplog.at_level(logging.INFO, logger="app.shadows.analytics"):
        response = client.patch(
            "/v1/shadows/me", headers=_auth(harness, user), json={"name": "Echo"}
        )

    assert response.status_code == 200
    assert not [
        record for record in caplog.records if getattr(record, "event", None) == "voice_updated"
    ]


def test_update_accepts_one_field(client, harness):
    user = harness.add_owner()

    response = client.patch(
        "/v1/shadows/me", headers=_auth(harness, user), json={"tone": "warm"}
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Your shadow"
    assert response.json()["tone"] == "warm"


def test_empty_update_is_rejected(client, harness, problem):
    user = harness.add_owner()

    problem(
        client.patch("/v1/shadows/me", headers=_auth(harness, user), json={}), 422
    )


def test_shadow_name_is_limited_to_forty_characters(client, harness, problem):
    user = harness.add_owner()

    response = client.patch(
        "/v1/shadows/me", headers=_auth(harness, user), json={"name": "x" * 41}
    )

    problem(response, 422)


def test_unknown_voice_value_is_rejected(client, harness, problem):
    user = harness.add_owner()

    response = client.patch(
        "/v1/shadows/me",
        headers=_auth(harness, user),
        json={"replyLength": "forever"},
    )

    problem(response, 422)


def test_unknown_tone_is_rejected(client, harness, problem):
    user = harness.add_owner()

    response = client.patch(
        "/v1/shadows/me", headers=_auth(harness, user), json={"tone": "shouty"}
    )

    problem(response, 422)


def test_preview_returns_a_static_example_per_tone(client, harness):
    user = harness.add_owner()
    headers = _auth(harness, user)

    seen = set()
    for tone in ("plain", "warm", "formal"):
        response = client.post(
            "/v1/shadows/me/preview", headers=headers, json={"tone": tone}
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["generated"] is False
        assert "modelVersion" not in payload
        assert payload["text"] not in seen
        seen.add(payload["text"])


def test_generated_preview_returns_the_text_and_tone_model_version(client, harness):
    user = harness.add_owner()
    harness.previews.generated = GeneratedPreview(
        text="Lovely — I'd be glad to help.", model_version="tone-model-9"
    )

    response = client.post(
        "/v1/shadows/me/preview",
        headers=_auth(harness, user),
        json={"tone": "warm"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "text": "Lovely — I'd be glad to help.",
        "generated": True,
        "modelVersion": "tone-model-9",
    }


def test_preview_follows_each_adjustment_and_falls_back_to_the_saved_voice(
    client, harness
):
    user = harness.add_owner(
        tone=ShadowTone.PLAIN,
        formality=ShadowFormality.NEUTRAL,
        reply_length=ReplyLength.BALANCED,
        emoji_use=EmojiUse.SPARING,
    )
    headers = _auth(harness, user)
    cases = [
        ({"tone": "warm"}, ("warm", "neutral", "balanced", "sparing")),
        ({"tone": "warm", "formality": "formal"}, ("warm", "formal", "balanced", "sparing")),
        ({"tone": "warm", "replyLength": "detailed"}, ("warm", "neutral", "detailed", "sparing")),
        ({"tone": "warm", "emojiUse": "frequent"}, ("warm", "neutral", "balanced", "frequent")),
    ]

    for payload, _ in cases:
        assert (
            client.post("/v1/shadows/me/preview", headers=headers, json=payload).status_code
            == 200
        )

    seen = [
        (
            voice.tone.value,
            voice.formality.value,
            voice.reply_length.value,
            voice.emoji_use.value,
        )
        for voice in harness.previews.voices
    ]
    assert seen == [expected for _, expected in cases]


def test_preview_model_failure_returns_the_static_sample(client, harness):
    user = harness.add_owner(tone=ShadowTone.FORMAL)

    response = client.post(
        "/v1/shadows/me/preview",
        headers=_auth(harness, user),
        json={"tone": "formal", "formality": "formal"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["generated"] is False
    assert payload["text"]
    assert "modelVersion" not in payload


def test_preview_rejects_an_unknown_adjustment(client, harness, problem):
    user = harness.add_owner()

    response = client.post(
        "/v1/shadows/me/preview",
        headers=_auth(harness, user),
        json={"tone": "plain", "replyLength": "forever"},
    )

    problem(response, 422)


def test_preview_rejects_an_unknown_tone(client, harness, problem):
    user = harness.add_owner()

    response = client.post(
        "/v1/shadows/me/preview", headers=_auth(harness, user), json={"tone": "loud"}
    )

    problem(response, 422)


def test_staff_role_uses_the_admin_surface(client, harness, problem):
    user = harness.add_owner(role=UserRole.SUPPORT)

    problem(client.get("/v1/shadows/me", headers=_auth(harness, user)), 403)


def test_shadow_requires_a_session(client, problem):
    problem(client.get("/v1/shadows/me"), 401)


def test_each_owner_reads_only_their_shadow(client, harness):
    dana = harness.add_owner(name="Echo")
    sam = harness.add_owner(name="Shade")

    dana_payload = client.get("/v1/shadows/me", headers=_auth(harness, dana)).json()
    sam_payload = client.get("/v1/shadows/me", headers=_auth(harness, sam)).json()

    assert dana_payload["id"] != sam_payload["id"]
    assert dana_payload["userId"] == dana.id
    assert sam_payload["userId"] == sam.id
