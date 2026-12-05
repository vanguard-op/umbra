"""Delivery boundaries for push and transactional email.

A notification never talks to a provider directly. The dispatcher calls one of
these protocols, so tests replace the provider with a recorder and the worker
environment can supply the APNs/FCM or SMTP adapter without touching the domain
rules (``docs/Umbra/architecture.md``: Notification Service).

The SMTP adapter is the transactional-email implementation this process uses for
invites. The push adapter is supplied by the notification worker, which owns
device-token registration and the APNs/FCM client (issue #70); the dispatcher
accepts ``None`` when that channel is not configured and records the failure
instead of raising.
"""

from __future__ import annotations

import asyncio
import smtplib
from dataclasses import dataclass
from email.message import EmailMessage as SmtpMessage
from typing import Protocol
from urllib.parse import unquote, urlparse

from app.notifications.config import NotificationSettings


@dataclass(frozen=True, slots=True)
class EmailMessage:
    """One transactional email; the body is plain text."""

    to: str
    subject: str
    text: str


@dataclass(frozen=True, slots=True)
class PushMessage:
    """One push prompt for an owner's registered devices."""

    user_id: str
    title: str
    body: str
    data: dict[str, str]


class TransactionalEmailClient(Protocol):
    """The email boundary; a provider message id is returned when one exists."""

    async def send(self, message: EmailMessage) -> str | None: ...


class PushClient(Protocol):
    """The push boundary; a provider message id is returned when one exists."""

    async def send(self, message: PushMessage) -> str | None: ...


class SmtpTransactionalEmailClient:
    """Deliver plain-text email over SMTP or SMTPS from the configured URL."""

    def __init__(self, smtp_url: str, *, sender: str) -> None:
        parsed = urlparse(smtp_url)
        if parsed.scheme not in {"smtp", "smtps"} or not parsed.hostname:
            raise ValueError("SMTP_URL must be an smtp:// or smtps:// URL with a host")
        self._scheme = parsed.scheme
        self._host = parsed.hostname
        self._port = parsed.port or (465 if parsed.scheme == "smtps" else 587)
        self._username = unquote(parsed.username) if parsed.username else None
        self._password = unquote(parsed.password) if parsed.password else None
        self._sender = sender

    @classmethod
    def from_settings(
        cls, settings: NotificationSettings
    ) -> SmtpTransactionalEmailClient | None:
        """Build the adapter when a transport is configured, else ``None``."""
        if settings.smtp_url is None:
            return None
        return cls(settings.smtp_url.get_secret_value(), sender=settings.email_from)

    async def send(self, message: EmailMessage) -> str | None:
        outgoing = SmtpMessage()
        outgoing["Subject"] = message.subject
        outgoing["From"] = self._sender
        outgoing["To"] = message.to
        outgoing.set_content(message.text)
        await asyncio.to_thread(self._deliver, outgoing)
        # SMTP does not assign a message id; the absence is explicit.
        return None

    def _deliver(self, message: SmtpMessage) -> None:
        if self._scheme == "smtps":
            client: smtplib.SMTP = smtplib.SMTP_SSL(self._host, self._port, timeout=10)
        else:
            client = smtplib.SMTP(self._host, self._port, timeout=10)
        try:
            if self._scheme == "smtp":
                client.starttls()
            if self._username and self._password:
                client.login(self._username, self._password)
            client.send_message(message)
        finally:
            client.quit()


__all__ = [
    "EmailMessage",
    "PushClient",
    "PushMessage",
    "SmtpTransactionalEmailClient",
    "TransactionalEmailClient",
]
