"""Structured logs carry request identifiers and never carry secrets or content."""

from __future__ import annotations

import io
import json
import logging
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.friends.router import router as friends_router
from app.gateway.principal import SessionStore
from app.main import create_app
from app.settings import Settings
from app.telemetry.logging import (
    REDACTED,
    JsonFormatter,
    current_correlation_id,
    current_request_id,
    reset_request_context,
    set_request_context,
)

_SECRETS = (
    "owner@example.com",
    "Ada Lovelace",
    "message body that must not leak",
    "access-token-value",
    "refresh-token-value",
    "vault-reference-value",
    "hunter2",
    "482913",
)


def _log_with_extras(extras: dict[str, object]) -> tuple[dict[str, object], str]:
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    logger = logging.getLogger("tests.redaction")
    logger.handlers = [handler]
    logger.propagate = False
    logger.setLevel(logging.INFO)

    logger.info("shadow reply generated", extra=extras)

    raw = stream.getvalue()
    return json.loads(raw), raw


@pytest.fixture
def request_context() -> Iterator[None]:
    tokens = set_request_context("request-1", "correlation-1")
    try:
        yield
    finally:
        reset_request_context(tokens)


def test_formatter_carries_request_and_correlation_ids(request_context: None) -> None:
    payload, _ = _log_with_extras({})

    assert payload["requestId"] == "request-1"
    assert payload["correlationId"] == "correlation-1"
    assert current_request_id() == "request-1"
    assert current_correlation_id() == "correlation-1"


def test_formatter_redacts_sensitive_extras() -> None:
    payload, raw = _log_with_extras(
        {
            "body": _SECRETS[2],
            "authorization": "Bearer access-token-value",
            "accessToken": _SECRETS[3],
            "refresh_token": _SECRETS[4],
            "tokenRef": _SECRETS[5],
            "email": _SECRETS[0],
            "displayName": _SECRETS[1],
            "password": _SECRETS[6],
            "pin": _SECRETS[7],
            "context": {"content": _SECRETS[2]},
        }
    )

    assert payload["body"] == REDACTED
    assert payload["authorization"] == REDACTED
    assert payload["accessToken"] == REDACTED
    assert payload["refresh_token"] == REDACTED
    assert payload["tokenRef"] == REDACTED
    assert payload["email"] == REDACTED
    assert payload["displayName"] == REDACTED
    assert payload["password"] == REDACTED
    assert payload["pin"] == REDACTED
    assert payload["context"] == {"content": REDACTED}
    for secret in _SECRETS:
        assert secret not in raw


def test_access_log_excludes_query_string_and_credentials(
    client: TestClient,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, logger="app.request")

    client.get(
        "/v1/unknown?email=owner@example.com&token=access-token-value",
        headers={"Authorization": "Bearer access-token-value"},
    )

    record = next(item for item in caplog.records if item.name == "app.request")
    assert record.method == "GET"
    assert record.path == "/v1/unknown"
    assert record.status == 404
    serialized = repr(record.__dict__)
    for secret in ("owner@example.com", "access-token-value"):
        assert secret not in serialized


def _invite_client(settings: Settings, fake_redis) -> TestClient:
    """Build the gateway with the invite routes mounted, as a deployed app does."""
    app = create_app(settings)
    app.state.redis = fake_redis
    app.state.sessions = SessionStore(fake_redis, settings.access_token_ttl_seconds)
    app.include_router(friends_router, prefix="/v1")
    return TestClient(app)


def test_access_log_records_route_template_not_invite_token(
    settings: Settings,
    fake_redis,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The invite token travels in the path and never reaches the access record (C-001)."""
    caplog.set_level(logging.INFO, logger="app.request")
    token = "single-use-invite-token-value"

    with _invite_client(settings, fake_redis) as client:
        client.post(
            f"/v1/invites/{token}/resolution",
            json={"shadowConsent": "one_time"},
        )

    record = next(item for item in caplog.records if item.name == "app.request")
    assert record.path == "/v1/invites/{inviteToken}/resolution"
    assert token not in repr(record.__dict__)


def test_access_log_redacts_invite_token_when_no_route_matched(
    settings: Settings,
    fake_redis,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """An unmatched invite path has no template, so its token segment is redacted."""
    caplog.set_level(logging.INFO, logger="app.request")
    token = "single-use-invite-token-value"

    with _invite_client(settings, fake_redis) as client:
        response = client.get(f"/v1/invites/{token}/not-a-route")

    assert response.status_code == 404
    record = next(item for item in caplog.records if item.name == "app.request")
    assert record.path == "/v1/invites/{redacted}/not-a-route"
    assert token not in repr(record.__dict__)


def test_lifespan_keeps_foreign_root_handlers_and_caplog_works(
    settings: Settings,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Booting the app must not drop a test runner's root capture handler."""
    caplog.set_level(logging.INFO, logger="tests.lifespan")
    root = logging.getLogger()
    foreign = logging.StreamHandler(io.StringIO())
    root.addHandler(foreign)
    json_handlers_before = {
        handler
        for handler in root.handlers
        if getattr(handler, "_umbra_json_handler", False)
    }

    try:
        with TestClient(create_app(settings)):
            logging.getLogger("tests.lifespan").info("captured after startup")

        assert foreign in root.handlers
        assert any(
            record.message == "captured after startup" for record in caplog.records
        )
    finally:
        root.removeHandler(foreign)
        for handler in list(root.handlers):
            if (
                getattr(handler, "_umbra_json_handler", False)
                and handler not in json_handlers_before
            ):
                root.removeHandler(handler)
