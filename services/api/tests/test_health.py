"""Health endpoint behavior: service state, database reachability, build version."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_reports_ok_when_database_answers(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "database": "reachable",
        "version": "test-build",
    }
    assert response.headers["x-request-id"]
    assert response.headers["x-correlation-id"]


def test_health_reports_degraded_when_database_is_unreachable(
    degraded_client: TestClient,
) -> None:
    response = degraded_client.get("/health")

    assert response.status_code == 503
    assert response.json() == {
        "status": "degraded",
        "database": "unreachable",
        "version": "test-build",
    }


def test_assetlinks_is_not_found_without_android_configuration(client: TestClient) -> None:
    response = client.get("/.well-known/assetlinks.json")

    assert response.status_code == 404


def test_assetlinks_serves_the_configured_app_association(client: TestClient) -> None:
    settings = client.app.state.settings
    object.__setattr__(settings, "android_assetlink_package", "app.umbra.umbra")
    object.__setattr__(
        settings,
        "android_assetlink_sha256",
        "51:60:03:F2:CC:9B:70:47:52:A5:EE:4E:DF:A7:0C:5E:29:F9:77:04:41:CE:5F:B9:6A:23:8B:1D:35:12:5E:99",
    )

    response = client.get("/.well-known/assetlinks.json")

    assert response.status_code == 200
    assert response.json() == [
        {
            "relation": [
                "delegate_permission/common.handle_all_urls",
                "delegate_permission/common.get_login_creds",
            ],
            "target": {
                "namespace": "android_app",
                "package_name": "app.umbra.umbra",
                "sha256_cert_fingerprints": [
                    "51:60:03:F2:CC:9B:70:47:52:A5:EE:4E:DF:A7:0C:5E:29:F9:77:04:41:CE:5F:B9:6A:23:8B:1D:35:12:5E:99"
                ],
            },
        }
    ]


def test_safe_request_identifiers_are_propagated(client: TestClient) -> None:
    response = client.get(
        "/health",
        headers={"X-Request-ID": "request-1", "X-Correlation-ID": "correlation-1"},
    )

    assert response.headers["x-request-id"] == "request-1"
    assert response.headers["x-correlation-id"] == "correlation-1"


def test_unsafe_identifiers_are_replaced(client: TestClient) -> None:
    response = client.get(
        "/health",
        headers={"X-Request-ID": "safe-request", "X-Correlation-ID": "bad value"},
    )

    assert response.headers["x-request-id"] == "safe-request"
    assert response.headers["x-correlation-id"] != "bad value"
    assert response.headers["x-correlation-id"] == response.headers["x-request-id"]
