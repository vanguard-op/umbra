"""Production provider adapters and the deployed-profile boot gate.

FEAT-003 (invite email and push), NFR-004 (delivery budgets), NFR-017 (secrets),
and EVT-001..EVT-044 (the analytics warehouse boundary). Every test runs offline.
"""

from __future__ import annotations

import json
import smtplib
from collections.abc import Callable
from email.message import Message

import httpx
import pytest

from workers.adapters import (
    FcmPushClient,
    OAuthTokenProvider,
    ProviderConfigurationError,
    SmtpEmailClient,
    StaticTokenProvider,
    build_provider_adapters,
)
from workers.config import Settings
from workers.jobs.analytics import ANALYTICS_INGEST_TOPIC, HttpWarehouseSink
from workers.jobs.notifications import (
    NOTIFICATION_DELIVERY_TOPIC,
    DeliveryRejected,
    DeliveryUnavailable,
    EmailMessage,
    PushMessage,
)
from workers.storage import S3PhotoStore


def _settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "database_url": "sqlite+aiosqlite://",
        "redis_url": "redis://localhost:0/0",
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


def _fcm_settings() -> dict[str, object]:
    return {
        "fcm_project_id": "umbra-test",
        "fcm_client_id": "client-id.apps.googleusercontent.com",
        "fcm_client_secret": "client-secret",
        "fcm_refresh_token": "refresh-token",
    }


def _s3_settings() -> dict[str, object]:
    return {
        "s3_endpoint_url": "https://objects.test",
        "s3_bucket": "umbra-test",
        "s3_access_key_id": "access-key",
        "s3_secret_access_key": "secret-key",
    }


# -- SMTP ---------------------------------------------------------------------


class FakeSmtpConnection:
    def __init__(self, *, error: Exception | None = None) -> None:
        self.error = error
        self.started_tls = False
        self.credentials: tuple[str, str] | None = None
        self.sent: list[Message] = []
        self.quit_called = False
        self.closed = False

    def starttls(self) -> None:
        self.started_tls = True

    def login(self, username: str, password: str) -> None:
        self.credentials = (username, password)

    def send_message(self, message: Message) -> None:
        if self.error is not None:
            raise self.error
        self.sent.append(message)

    def quit(self) -> None:
        self.quit_called = True

    def close(self) -> None:
        self.closed = True


def _smtp_client(
    connection: FakeSmtpConnection,
    *,
    url: str = "smtp://mailer.test:587",
) -> SmtpEmailClient:
    return SmtpEmailClient(
        url,
        sender="no-reply@umbra.test",
        timeout_seconds=5.0,
        smtp_factory=lambda *_args: connection,
    )


async def test_smtp_adapter_sends_the_invite_once() -> None:
    connection = FakeSmtpConnection()
    adapter = _smtp_client(
        connection, url="smtp://umbra:secret@mailer.test:587"
    )

    result = await adapter.send(
        EmailMessage(
            to="friend@example.test",
            subject="You're invited to Umbra",
            text="Dana invited you.",
        )
    )

    assert result is None
    assert connection.started_tls is True
    assert connection.credentials == ("umbra", "secret")
    assert len(connection.sent) == 1
    message = connection.sent[0]
    assert message["To"] == "friend@example.test"
    assert message["From"] == "no-reply@umbra.test"
    assert message["Subject"] == "You're invited to Umbra"
    assert "Dana invited you." in message.get_content()
    assert connection.quit_called is True


@pytest.mark.parametrize("status", [421, 450, 451])
async def test_smtp_adapter_classifies_a_4xx_as_retryable(status: int) -> None:
    connection = FakeSmtpConnection(
        error=smtplib.SMTPResponseException(status, b"try later")
    )

    with pytest.raises(DeliveryUnavailable):
        await _smtp_client(connection).send(
            EmailMessage(to="friend@example.test", subject="Hello", text="Body")
        )


@pytest.mark.parametrize("status", [550, 551, 554])
async def test_smtp_adapter_classifies_a_5xx_as_terminal(status: int) -> None:
    connection = FakeSmtpConnection(
        error=smtplib.SMTPResponseException(status, b"no such recipient")
    )

    with pytest.raises(DeliveryRejected):
        await _smtp_client(connection).send(
            EmailMessage(to="friend@example.test", subject="Hello", text="Body")
        )


async def test_smtp_adapter_classifies_a_deferred_recipient_as_retryable() -> None:
    connection = FakeSmtpConnection(
        error=smtplib.SMTPRecipientsRefused(
            {"friend@example.test": (450, b"mailbox busy")}
        )
    )

    with pytest.raises(DeliveryUnavailable):
        await _smtp_client(connection).send(
            EmailMessage(to="friend@example.test", subject="Hello", text="Body")
        )


async def test_smtp_adapter_classifies_a_disconnect_as_retryable() -> None:
    connection = FakeSmtpConnection(error=smtplib.SMTPServerDisconnected())

    with pytest.raises(DeliveryUnavailable):
        await _smtp_client(connection).send(
            EmailMessage(to="friend@example.test", subject="Hello", text="Body")
        )


async def test_smtp_adapter_classifies_bad_credentials_as_terminal() -> None:
    connection = FakeSmtpConnection(
        error=smtplib.SMTPAuthenticationError(535, b"bad password")
    )

    with pytest.raises(DeliveryRejected):
        await _smtp_client(connection).send(
            EmailMessage(to="friend@example.test", subject="Hello", text="Body")
        )


def test_smtp_adapter_requires_a_transport_url() -> None:
    with pytest.raises(ProviderConfigurationError):
        SmtpEmailClient("https://mailer.test", sender="no-reply@umbra.test")

    assert SmtpEmailClient.from_settings(_settings()) is None


# -- FCM ----------------------------------------------------------------------


def _fcm(
    handler: Callable[[httpx.Request], httpx.Response],
    *,
    token: str = "access-token",
) -> tuple[FcmPushClient, list[httpx.Request]]:
    requests: list[httpx.Request] = []

    def record(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return handler(request)

    return (
        FcmPushClient(
            project_id="umbra-test",
            token_provider=StaticTokenProvider(token),
            endpoint="https://fcm.test",
            transport=httpx.MockTransport(record),
        ),
        requests,
    )


async def test_fcm_adapter_sends_the_notification_and_returns_its_id() -> None:
    adapter, requests = _fcm(
        lambda _request: httpx.Response(
            200, json={"name": "projects/umbra-test/messages/1"}
        )
    )

    message_id = await adapter.send(
        PushMessage(
            user_id="device-token-1",
            title="Open Umbra",
            body="Dana sent a friend request.",
            data={"threadId": "thread-1"},
        )
    )

    assert message_id == "projects/umbra-test/messages/1"
    assert len(requests) == 1
    request = requests[0]
    assert request.method == "POST"
    assert str(request.url) == (
        "https://fcm.test/v1/projects/umbra-test/messages:send"
    )
    assert request.headers["authorization"] == "Bearer access-token"
    body = json.loads(request.content)
    assert body["message"]["token"] == "device-token-1"
    assert body["message"]["notification"] == {
        "title": "Open Umbra",
        "body": "Dana sent a friend request.",
    }
    assert body["message"]["data"] == {"threadId": "thread-1"}


@pytest.mark.parametrize("status", [408, 429, 500, 503])
async def test_fcm_adapter_classifies_a_transient_failure_as_retryable(
    status: int,
) -> None:
    adapter, _requests = _fcm(lambda _request: httpx.Response(status))

    with pytest.raises(DeliveryUnavailable):
        await adapter.send(
            PushMessage(user_id="device-token-1", title="T", body="B", data={})
        )


@pytest.mark.parametrize("status", [400, 401, 403, 404])
async def test_fcm_adapter_classifies_a_provider_rejection_as_terminal(
    status: int,
) -> None:
    adapter, _requests = _fcm(lambda _request: httpx.Response(status))

    with pytest.raises(DeliveryRejected):
        await adapter.send(
            PushMessage(user_id="device-token-1", title="T", body="B", data={})
        )


async def test_fcm_adapter_classifies_a_transport_error_as_retryable() -> None:
    def fail(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no route")

    adapter, _requests = _fcm(fail)

    with pytest.raises(DeliveryUnavailable):
        await adapter.send(
            PushMessage(user_id="device-token-1", title="T", body="B", data={})
        )


async def test_oauth_provider_exchanges_and_caches_the_access_token() -> None:
    calls: list[httpx.Request] = []

    def token_endpoint(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(
            200, json={"access_token": "fcm-access", "expires_in": 3600}
        )

    provider = OAuthTokenProvider(
        client_id="client-id",
        client_secret="client-secret",
        refresh_token="refresh-token",
        token_url="https://oauth2.test/token",
        transport=httpx.MockTransport(token_endpoint),
    )

    assert await provider.token() == "fcm-access"
    assert await provider.token() == "fcm-access"
    assert len(calls) == 1
    form = calls[0].content.decode("ascii")
    assert "grant_type=refresh_token" in form
    assert "client_id=client-id" in form
    assert "client_secret=client-secret" in form
    assert "refresh_token=refresh-token" in form


@pytest.mark.parametrize("status", [429, 500, 503])
async def test_oauth_provider_classifies_a_transient_failure_as_retryable(
    status: int,
) -> None:
    provider = OAuthTokenProvider(
        client_id="client-id",
        client_secret="client-secret",
        refresh_token="refresh-token",
        token_url="https://oauth2.test/token",
        transport=httpx.MockTransport(lambda _request: httpx.Response(status)),
    )

    with pytest.raises(DeliveryUnavailable):
        await provider.token()


@pytest.mark.parametrize("status", [400, 401, 403])
async def test_oauth_provider_classifies_a_rejected_grant_as_terminal(
    status: int,
) -> None:
    provider = OAuthTokenProvider(
        client_id="client-id",
        client_secret="client-secret",
        refresh_token="refresh-token",
        token_url="https://oauth2.test/token",
        transport=httpx.MockTransport(lambda _request: httpx.Response(status)),
    )

    with pytest.raises(DeliveryRejected):
        await provider.token()


# -- Boot composition ---------------------------------------------------------


def test_a_development_process_runs_without_provider_adapters() -> None:
    adapters = build_provider_adapters(_settings(environment="development"))

    assert adapters.push is None
    assert adapters.email is None
    assert adapters.warehouse is None
    assert adapters.photos is None


def test_a_deployed_profile_fails_boot_without_required_settings() -> None:
    with pytest.raises(ProviderConfigurationError) as raised:
        build_provider_adapters(
            _settings(
                environment="production",
                smtp_url="smtps://umbra:top-secret@mailer.test:465",
            )
        )

    message = str(raised.value)
    assert "FCM_PROJECT_ID" in message
    assert "FCM_CLIENT_ID" in message
    assert "FCM_CLIENT_SECRET" in message
    assert "FCM_REFRESH_TOKEN" in message
    assert "ANALYTICS_WAREHOUSE_URL" in message
    assert "top-secret" not in message
    assert "mailer.test" not in message


def test_a_deployed_profile_builds_the_configured_adapters() -> None:
    adapters = build_provider_adapters(
        _settings(
            environment="production",
            smtp_url="smtps://umbra:secret@mailer.test:465",
            analytics_warehouse_url="https://warehouse.test",
            **_fcm_settings(),
            **_s3_settings(),
        )
    )

    assert isinstance(adapters.push, FcmPushClient)
    assert isinstance(adapters.email, SmtpEmailClient)
    assert isinstance(adapters.warehouse, HttpWarehouseSink)
    assert isinstance(adapters.photos, S3PhotoStore)


def test_a_blank_secret_counts_as_missing() -> None:
    fcm = _fcm_settings()
    fcm["fcm_refresh_token"] = ""
    settings = _settings(
        environment="production",
        smtp_url="smtp://mailer.test:587",
        analytics_warehouse_url="https://warehouse.test",
        **fcm,
    )

    with pytest.raises(ProviderConfigurationError, match="FCM_REFRESH_TOKEN"):
        build_provider_adapters(settings)


def test_a_safety_only_worker_needs_no_delivery_settings() -> None:
    adapters = build_provider_adapters(
        _settings(
            environment="production",
            worker_queues="safety.check,safety.release",
        )
    )

    assert adapters.push is None
    assert adapters.email is None
    assert adapters.warehouse is None


def test_analytics_only_worker_requires_only_the_warehouse() -> None:
    adapters = build_provider_adapters(
        _settings(
            environment="production",
            worker_queues=ANALYTICS_INGEST_TOPIC,
            analytics_warehouse_url="https://warehouse.test",
        )
    )

    assert adapters.push is None
    assert adapters.email is None
    assert isinstance(adapters.warehouse, HttpWarehouseSink)


def test_staging_is_a_deployed_profile() -> None:
    with pytest.raises(ProviderConfigurationError):
        build_provider_adapters(
            _settings(
                environment="staging",
                worker_queues=NOTIFICATION_DELIVERY_TOPIC,
            )
        )
