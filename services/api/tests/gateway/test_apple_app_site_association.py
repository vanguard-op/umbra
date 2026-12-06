"""Apple App Site Association route for native passkeys (FEAT-001, NFR-013)."""

from __future__ import annotations

from fastapi.testclient import TestClient

_ASSOCIATION_PATH = "/.well-known/apple-app-site-association"


def test_association_is_not_found_without_ios_configuration(client: TestClient) -> None:
    response = client.get(_ASSOCIATION_PATH)

    assert response.status_code == 404


def test_association_serves_the_configured_app_identifier(client: TestClient) -> None:
    settings = client.app.state.settings
    object.__setattr__(settings, "apple_team_id", "A1B2C3D4E5")

    response = client.get(_ASSOCIATION_PATH)

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.json() == {
        "webcredentials": {"apps": ["A1B2C3D4E5.app.umbra.umbra"]}
    }


def test_association_document_carries_no_secret(client: TestClient) -> None:
    settings = client.app.state.settings
    object.__setattr__(settings, "apple_team_id", "A1B2C3D4E5")

    response = client.get(_ASSOCIATION_PATH)

    for secret in (settings.database_url, settings.redis_url):
        assert secret.get_secret_value() not in response.text
    assert set(response.json()) == {"webcredentials"}
