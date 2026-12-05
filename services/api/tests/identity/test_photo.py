"""NFR-038 profile photo upload, replace, removal, and the authenticated read (Screen 4)."""

from __future__ import annotations

import asyncio

PNG = b"\x89PNG\r\n\x1a\n" + b"pixels"
JPEG = b"\xff\xd8\xff" + b"pixels"
WEBP = b"RIFF" + (4).to_bytes(4, "little") + b"WEBP" + b"pixels"

PHOTO_READ_PATH = "/v1/users/me/photo"


def _auth(harness, user) -> dict[str, str]:
    return asyncio.run(harness.headers_for(user))


def _upload(client, headers, data=PNG, name="me.png", content_type="image/png"):
    return client.post(
        "/v1/users/me/photo",
        headers=headers,
        files={"photo": (name, data, content_type)},
    )


def _stored_key(harness, user) -> str:
    return harness.users.rows[user.id].photo_url


def test_upload_stores_under_a_per_owner_key(client, harness):
    user = harness.add_user()

    response = _upload(client, _auth(harness, user))

    assert response.status_code == 201
    assert response.json()["photoUrl"] == PHOTO_READ_PATH
    key = _stored_key(harness, user)
    assert key.startswith(f"users/{user.id}/photo/")
    assert key.endswith(".png")
    assert harness.photos.objects[key] == (PNG, "image/png")


def test_jpeg_and_webp_are_accepted(client, harness):
    user = harness.add_user()
    headers = _auth(harness, user)

    first = _upload(client, headers, data=JPEG, name="me.jpg", content_type="image/jpeg")
    assert first.status_code == 201
    assert _stored_key(harness, user).endswith(".jpg")

    replaced = client.put(
        "/v1/users/me/photo",
        headers=headers,
        files={"photo": ("me.webp", WEBP, "image/webp")},
    )
    assert replaced.status_code == 200
    assert _stored_key(harness, user).endswith(".webp")


def test_unsupported_image_keeps_the_entered_profile(client, harness, problem):
    user = harness.add_user()
    headers = _auth(harness, user)
    client.patch(
        "/v1/users/me", headers=headers, json={"displayName": "Dana W.", "locale": "en-GB"}
    )

    response = _upload(client, headers, data=b"GIF89a", name="me.gif", content_type="image/gif")

    problem(response, 422, contains="JPEG")
    me = client.get("/v1/users/me", headers=headers).json()
    assert me["displayName"] == "Dana W."
    assert me["locale"] == "en-GB"
    assert "photoUrl" not in me


def test_a_file_over_five_megabytes_is_rejected(client, harness, problem):
    user = harness.add_user()

    response = _upload(
        client,
        _auth(harness, user),
        data=b"\x89PNG\r\n\x1a\n" + b"x" * (5 * 1024 * 1024),
    )

    problem(response, 422, contains="5 MB")


def test_a_second_upload_requires_replace(client, harness, problem):
    user = harness.add_user()
    headers = _auth(harness, user)
    _upload(client, headers)

    problem(_upload(client, headers), 409)


def test_replace_without_a_photo_is_not_found(client, harness, problem):
    user = harness.add_user()

    response = client.put(
        "/v1/users/me/photo",
        headers=_auth(harness, user),
        files={"photo": ("me.png", PNG, "image/png")},
    )

    problem(response, 404)


def test_replace_removes_the_previous_object(client, harness):
    user = harness.add_user()
    headers = _auth(harness, user)
    _upload(client, headers)
    first = _stored_key(harness, user)

    client.put(
        "/v1/users/me/photo",
        headers=headers,
        files={"photo": ("me.png", PNG, "image/png")},
    )
    replaced = _stored_key(harness, user)

    assert first != replaced
    assert first in harness.photos.deleted
    assert replaced in harness.photos.objects


def test_removal_clears_the_reference_and_is_idempotent(client, harness):
    user = harness.add_user()
    headers = _auth(harness, user)
    _upload(client, headers)
    key = _stored_key(harness, user)

    removed = client.delete("/v1/users/me/photo", headers=headers)
    again = client.delete("/v1/users/me/photo", headers=headers)

    assert removed.status_code == 204
    assert again.status_code == 204
    assert key in harness.photos.deleted
    assert harness.users.rows[user.id].photo_url is None
    assert "photoUrl" not in client.get("/v1/users/me", headers=headers).json()


def test_store_failure_keeps_the_account_unchanged(client, harness, problem):
    user = harness.add_user()
    headers = _auth(harness, user)
    harness.photos.fail = True

    response = _upload(client, headers)

    problem(response, 500)
    assert harness.users.rows[user.id].photo_url is None


# -- Authenticated read (C-001 revision 2) ---------------------------------


def test_owner_reads_the_stored_bytes_with_the_image_content_type(client, harness):
    user = harness.add_user()
    headers = _auth(harness, user)
    _upload(client, headers)

    response = client.get(PHOTO_READ_PATH, headers=headers)

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.content == PNG


def test_contract_projection_exposes_the_read_path_not_the_object_key(client, harness):
    user = harness.add_user()
    headers = _auth(harness, user)
    _upload(client, headers)

    me = client.get("/v1/users/me", headers=headers)

    assert me.status_code == 200
    assert me.json()["photoUrl"] == PHOTO_READ_PATH
    assert _stored_key(harness, user) not in me.text


def test_read_requires_a_session(client, problem):
    problem(client.get(PHOTO_READ_PATH), 401)


def test_read_without_a_photo_is_not_found(client, harness, problem):
    user = harness.add_user()

    problem(client.get(PHOTO_READ_PATH, headers=_auth(harness, user)), 404)


def test_read_reports_the_stored_type_for_jpeg_and_webp(client, harness):
    user = harness.add_user()
    headers = _auth(harness, user)

    _upload(client, headers, data=JPEG, name="me.jpg", content_type="image/jpeg")
    jpeg = client.get(PHOTO_READ_PATH, headers=headers)
    assert jpeg.status_code == 200
    assert jpeg.headers["content-type"] == "image/jpeg"
    assert jpeg.content == JPEG

    client.put(
        "/v1/users/me/photo",
        headers=headers,
        files={"photo": ("me.webp", WEBP, "image/webp")},
    )
    webp = client.get(PHOTO_READ_PATH, headers=headers)
    assert webp.status_code == 200
    assert webp.headers["content-type"] == "image/webp"
    assert webp.content == WEBP


def test_read_is_scoped_to_the_owner(client, harness):
    first = harness.add_user(email="dana@example.com")
    second = harness.add_user(email="alex@example.com")
    _upload(client, _auth(harness, first), data=PNG + b"-dana", name="dana.png")
    _upload(client, _auth(harness, second), data=PNG + b"-alex", name="alex.png")

    read = client.get(PHOTO_READ_PATH, headers=_auth(harness, first))

    assert read.status_code == 200
    assert read.content == PNG + b"-dana"


def test_a_store_failure_on_read_is_reported(client, harness, problem):
    user = harness.add_user()
    headers = _auth(harness, user)
    _upload(client, headers)
    harness.photos.fail = True

    problem(client.get(PHOTO_READ_PATH, headers=headers), 500)
