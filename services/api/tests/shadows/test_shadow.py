"""The owner's shadow: read, rename, retune, and tone preview (Screens 5 and 18)."""

from __future__ import annotations

import asyncio

from app.persistence.models.enums import ShadowTone, UserRole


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
