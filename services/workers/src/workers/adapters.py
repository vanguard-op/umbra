"""Production provider adapters and the boot composition that selects them.

The notification job depends on the :class:`workers.jobs.notifications.PushClient`
and :class:`workers.jobs.notifications.EmailClient` ports; the analytics job
depends on :class:`workers.jobs.analytics.WarehouseSink`. This module supplies
the SMTP and FCM implementations of those ports and builds the set the process
runs with (FEAT-003, NFR-004, NFR-017, ``docs/Umbra/architecture.md``).

FCM is the push integration: the HTTP v1 API delivers to Android devices and
forwards iOS notifications to APNs, so one adapter covers both mobile clients
named in the architecture's APNs/FCM integration row.

Credentials come from :class:`workers.config.Settings` as ``SecretStr`` values
with no defaults. A missing value leaves a channel unconfigured in development
and test, and fails boot in a deployed profile before a job can silently drop a
notice or swallow an event. Tests inject the same ports with doubles instead of
opening a socket.

No adapter logs a recipient address, a message body, a device token, or a
provider credential. Provider response text is never copied into an exception or
a log line: a failure is reported only as the job's retryable or terminal class.
"""

from __future__ import annotations

import asyncio
import smtplib
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from email.message import EmailMessage as SmtpMessage
from typing import Any, Protocol
from urllib.parse import unquote, urlparse

import httpx

from workers.config import Settings
from workers.jobs.analytics import (
    ANALYTICS_INGEST_TOPIC,
    HttpWarehouseSink,
    WarehouseSink,
)
from workers.jobs.deletion import (
    DELETION_PURGE_TOPIC,
    DELETION_SCHEDULE_TOPIC,
    PhotoStore,
)
from workers.jobs.notifications import (
    NOTIFICATION_DELIVERY_TOPIC,
    DeliveryRejected,
    DeliveryUnavailable,
    EmailClient,
    EmailMessage,
    PushClient,
    PushMessage,
)
from workers.storage import S3PhotoStore


class ProviderConfigurationError(RuntimeError):
    """A deployed process is missing an adapter setting it cannot run without."""


# -- Provider credential providers --------------------------------------------


class TokenProvider(Protocol):
    """Supply the short-lived bearer credential an HTTP provider needs."""

    async def token(self) -> str: ...


class StaticTokenProvider:
    """A bearer credential supplied directly by the secret store.

    FCM access tokens expire, so a deployment normally supplies
    :class:`OAuthTokenProvider`. This provider exists for a controlled
    environment where an external process refreshes the value and for tests
    that never call a provider.
    """

    def __init__(self, token: str) -> None:
        if not token:
            raise ValueError("a static provider token must not be blank")
        self._token = token

    async def token(self) -> str:
        return self._token


# -- SMTP ---------------------------------------------------------------------


SmtpFactory = Callable[[str, str, int, float], Any]


def _open_smtp(scheme: str, host: str, port: int, timeout: float) -> Any:
    """Open the SMTP connection the configured URL describes."""
    if scheme == "smtps":
        return smtplib.SMTP_SSL(host, port, timeout=timeout)
    return smtplib.SMTP(host, port, timeout=timeout)


class SmtpEmailClient:
    """Deliver plain-text transactional email over SMTP or SMTPS.

    A 4xx response is retryable and a 5xx response is terminal, matching the
    notification job's classification (``services/workers/AGENTS.md``). The
    connection is opened off the event loop with the job's email budget as its
    timeout, so a stalled mail server neither blocks the worker nor exceeds
    NFR-004's delivery window.
    """

    def __init__(
        self,
        smtp_url: str,
        *,
        sender: str,
        timeout_seconds: float = 10.0,
        smtp_factory: SmtpFactory | None = None,
    ) -> None:
        parsed = urlparse(smtp_url)
        if parsed.scheme not in {"smtp", "smtps"} or not parsed.hostname:
            raise ProviderConfigurationError(
                "SMTP_URL must be an smtp:// or smtps:// URL with a host"
            )
        self._scheme = parsed.scheme
        self._host = parsed.hostname
        self._port = parsed.port or (465 if parsed.scheme == "smtps" else 587)
        self._username = unquote(parsed.username) if parsed.username else None
        self._password = unquote(parsed.password) if parsed.password else None
        self._sender = sender
        self._timeout = timeout_seconds
        self._smtp_factory = smtp_factory or _open_smtp

    @classmethod
    def from_settings(cls, settings: Settings) -> SmtpEmailClient | None:
        """Build the adapter when a transport is configured, else ``None``."""
        if settings.smtp_url is None:
            return None
        return cls(
            settings.smtp_url.get_secret_value(),
            sender=settings.email_from,
            timeout_seconds=settings.notification_email_timeout_seconds,
        )

    async def send(self, message: EmailMessage) -> str | None:
        outgoing = SmtpMessage()
        outgoing["Subject"] = message.subject
        outgoing["From"] = self._sender
        outgoing["To"] = message.to
        outgoing.set_content(message.text)
        await asyncio.to_thread(self._deliver, outgoing)
        # SMTP assigns no provider message id; the absence is explicit.
        return None

    def _deliver(self, message: SmtpMessage) -> None:
        try:
            client = self._smtp_factory(
                self._scheme, self._host, self._port, self._timeout
            )
            try:
                if self._scheme == "smtp":
                    client.starttls()
                if self._username and self._password:
                    client.login(self._username, self._password)
                client.send_message(message)
            finally:
                try:
                    client.quit()
                except Exception:
                    client.close()
        except smtplib.SMTPRecipientsRefused as exc:
            if _all_client_errors(exc.recipients.values()):
                raise DeliveryUnavailable("the mail server deferred the message") from None
            raise DeliveryRejected("the mail server rejected the recipient") from None
        except smtplib.SMTPResponseException as exc:
            if 400 <= exc.smtp_code < 500:
                raise DeliveryUnavailable("the mail server deferred the message") from None
            raise DeliveryRejected("the mail server rejected the message") from None
        except (smtplib.SMTPException, OSError, TimeoutError):
            raise DeliveryUnavailable("the mail server did not answer") from None


def _all_client_errors(results: Iterable[tuple[int, bytes]]) -> bool:
    """Whether every recipient refusal carries a 4xx (transient) code."""
    codes = [code for code, _response in results]
    return bool(codes) and all(400 <= code < 500 for code in codes)


# -- FCM ----------------------------------------------------------------------


_TOKEN_REFRESH_SKEW_SECONDS = 60.0


class OAuthTokenProvider:
    """Exchange an OAuth refresh token for an FCM access token.

    The refresh token is held in the secret store (NFR-017) and never leaves the
    token request. The access token is cached until just before it expires. A
    network or 5xx failure is retryable; a rejected grant is terminal for the
    job.
    """

    def __init__(
        self,
        *,
        client_id: str,
        client_secret: str,
        refresh_token: str,
        token_url: str = "https://oauth2.googleapis.com/token",
        timeout_seconds: float = 10.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not client_id or not client_secret or not refresh_token:
            raise ProviderConfigurationError(
                "the FCM OAuth client id, secret, and refresh token are required"
            )
        self._client_id = client_id
        self._client_secret = client_secret
        self._refresh_token = refresh_token
        self._token_url = token_url
        self._timeout = timeout_seconds
        self._transport = transport
        self._token: str | None = None
        self._expires_at = 0.0

    async def token(self) -> str:
        if self._token is not None and time.monotonic() < self._expires_at:
            return self._token

        try:
            async with httpx.AsyncClient(
                timeout=self._timeout, transport=self._transport
            ) as client:
                response = await client.post(
                    self._token_url,
                    data={
                        "grant_type": "refresh_token",
                        "client_id": self._client_id,
                        "client_secret": self._client_secret,
                        "refresh_token": self._refresh_token,
                    },
                )
        except httpx.HTTPError:
            raise DeliveryUnavailable(
                "the push credential endpoint did not answer"
            ) from None

        if response.status_code >= 500 or response.status_code == 429:
            raise DeliveryUnavailable("the push credential endpoint is unavailable")
        if response.status_code >= 400:
            raise DeliveryRejected("the push credential was rejected")
        try:
            body = response.json()
            token = str(body["access_token"])
            expires_in = float(body.get("expires_in", 3600))
        except (KeyError, TypeError, ValueError):
            raise DeliveryRejected(
                "the push credential endpoint returned no token"
            ) from None

        self._token = token
        self._expires_at = time.monotonic() + max(
            0.0, expires_in - _TOKEN_REFRESH_SKEW_SECONDS
        )
        return token


class FcmPushClient:
    """Deliver one push message through the FCM HTTP v1 API.

    The job supplies the provider target in ``PushMessage.user_id``; the
    producer that resolves an owner to registered devices supplies that target.
    """

    def __init__(
        self,
        *,
        project_id: str,
        token_provider: TokenProvider,
        endpoint: str = "https://fcm.googleapis.com",
        timeout_seconds: float = 5.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not project_id:
            raise ProviderConfigurationError("FCM_PROJECT_ID must not be blank")
        self._project_id = project_id
        self._tokens = token_provider
        self._endpoint = endpoint.rstrip("/")
        self._timeout = timeout_seconds
        self._transport = transport

    @classmethod
    def from_settings(cls, settings: Settings) -> FcmPushClient | None:
        """Build the FCM adapter when its project and credential are present."""
        if (
            settings.fcm_project_id is None
            or settings.fcm_client_id is None
            or settings.fcm_client_secret is None
            or settings.fcm_refresh_token is None
        ):
            return None
        return cls(
            project_id=settings.fcm_project_id,
            token_provider=OAuthTokenProvider(
                client_id=settings.fcm_client_id,
                client_secret=settings.fcm_client_secret.get_secret_value(),
                refresh_token=settings.fcm_refresh_token.get_secret_value(),
                token_url=settings.fcm_token_url,
            ),
            endpoint=settings.fcm_endpoint,
            timeout_seconds=settings.notification_push_timeout_seconds,
        )

    async def send(self, message: PushMessage) -> str | None:
        token = await self._tokens.token()
        payload = {
            "message": {
                "token": message.user_id,
                "notification": {"title": message.title, "body": message.body},
                "data": dict(message.data),
            }
        }
        url = f"{self._endpoint}/v1/projects/{self._project_id}/messages:send"
        try:
            async with httpx.AsyncClient(
                timeout=self._timeout, transport=self._transport
            ) as client:
                response = await client.post(
                    url,
                    json=payload,
                    headers={"Authorization": f"Bearer {token}"},
                )
        except httpx.HTTPError:
            raise DeliveryUnavailable("the push provider did not answer") from None

        _raise_for_provider_status(response.status_code)
        try:
            name = response.json().get("name")
        except (AttributeError, ValueError):
            return None
        return str(name) if name else None


def _raise_for_provider_status(status_code: int) -> None:
    """Classify a push provider response the way the job declares it."""
    if 200 <= status_code < 300:
        return
    if status_code in {408, 425, 429} or status_code >= 500:
        raise DeliveryUnavailable("the push provider is unavailable")
    raise DeliveryRejected("the push provider rejected the message")


# -- Boot composition ---------------------------------------------------------


@dataclass(frozen=True, slots=True)
class ProviderAdapters:
    """The provider clients one worker process runs with."""

    push: PushClient | None
    email: EmailClient | None
    warehouse: WarehouseSink | None
    photos: PhotoStore | None


_DEPLOYED_ENVIRONMENTS = frozenset({"staging", "production"})


def _is_set(value: object) -> bool:
    """Treat an absent or blank secret as unset for the boot gate."""
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    get_secret_value = getattr(value, "get_secret_value", None)
    if callable(get_secret_value):
        return bool(str(get_secret_value()).strip())
    return True


def _missing_notification_settings(settings: Settings) -> list[str]:
    missing: list[str] = []
    for name, value in (
        ("SMTP_URL", settings.smtp_url),
        ("FCM_PROJECT_ID", settings.fcm_project_id),
        ("FCM_CLIENT_ID", settings.fcm_client_id),
        ("FCM_CLIENT_SECRET", settings.fcm_client_secret),
        ("FCM_REFRESH_TOKEN", settings.fcm_refresh_token),
    ):
        if not _is_set(value):
            missing.append(name)
    return missing


def build_provider_adapters(settings: Settings) -> ProviderAdapters:
    """Compose the adapters the configured topics need.

    A deployed profile fails boot when the notification or analytics topic is
    configured without its provider settings; a development or test process
    keeps the channel unconfigured and the handler records that outcome.
    """
    notifications = NOTIFICATION_DELIVERY_TOPIC in settings.queues
    analytics = ANALYTICS_INGEST_TOPIC in settings.queues
    deletion = (
        DELETION_SCHEDULE_TOPIC in settings.queues
        or DELETION_PURGE_TOPIC in settings.queues
    )

    missing: list[str] = []
    if settings.environment in _DEPLOYED_ENVIRONMENTS:
        if notifications:
            missing.extend(_missing_notification_settings(settings))
        if analytics and settings.analytics_warehouse_url is None:
            missing.append("ANALYTICS_WAREHOUSE_URL")
        if deletion:
            for name, value in (
                ("S3_ENDPOINT_URL", settings.s3_endpoint_url),
                ("S3_BUCKET", settings.s3_bucket),
                ("S3_ACCESS_KEY_ID", settings.s3_access_key_id),
                ("S3_SECRET_ACCESS_KEY", settings.s3_secret_access_key),
            ):
                if not _is_set(value):
                    missing.append(name)
    if missing:
        raise ProviderConfigurationError(
            "the worker is missing required provider settings: "
            + ", ".join(dict.fromkeys(missing))
        )

    push: PushClient | None = (
        FcmPushClient.from_settings(settings) if notifications else None
    )
    email = SmtpEmailClient.from_settings(settings) if notifications else None
    warehouse: WarehouseSink | None = None
    if analytics and settings.analytics_warehouse_url is not None:
        warehouse = HttpWarehouseSink(
            settings.analytics_warehouse_url,
            timeout_seconds=settings.analytics_warehouse_timeout_seconds,
        )
    photos = S3PhotoStore.from_settings(settings) if deletion else None
    return ProviderAdapters(
        push=push, email=email, warehouse=warehouse, photos=photos
    )


__all__ = [
    "FcmPushClient",
    "OAuthTokenProvider",
    "ProviderAdapters",
    "ProviderConfigurationError",
    "S3PhotoStore",
    "SmtpEmailClient",
    "StaticTokenProvider",
    "TokenProvider",
    "build_provider_adapters",
]
