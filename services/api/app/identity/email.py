"""Mail transport for one-time sign-in codes (FEAT-001, Flow 1 alternate path B).

The gateway never brands a code response with account existence; this module only
delivers the code the caller asked for. The SMTP URL carries a credential and is
read from configuration, never defaulted.
"""

from __future__ import annotations

import asyncio
import smtplib
from email.message import EmailMessage
from typing import Protocol
from urllib.parse import unquote, urlparse

from app.identity.config import IdentitySettings


class EmailSender(Protocol):
    """A boundary the identity service calls; tests replace it with a recorder."""

    async def send_login_code(self, email: str, code: str, *, minutes: int) -> None: ...

    async def send_registration_code(self, email: str, code: str, *, minutes: int) -> None: ...


class SmtpEmailSender:
    """Deliver codes over SMTP or SMTPS from the configured URL."""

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
    def from_settings(cls, settings: IdentitySettings) -> SmtpEmailSender | None:
        if settings.smtp_url is None:
            return None
        return cls(settings.smtp_url.get_secret_value(), sender=settings.email_from)

    async def send_login_code(self, email: str, code: str, *, minutes: int) -> None:
        message = EmailMessage()
        message["Subject"] = "Your Umbra sign-in code"
        message["From"] = self._sender
        message["To"] = email
        message.set_content(
            "Enter this code to finish signing in to Umbra:\n\n"
            f"{code}\n\n"
            f"It expires in {minutes} minutes. If you did not ask for it, "
            "you can ignore this email."
        )
        await asyncio.to_thread(self._deliver, message)

    async def send_registration_code(self, email: str, code: str, *, minutes: int) -> None:
        message = EmailMessage()
        message["Subject"] = "Your Umbra account code"
        message["From"] = self._sender
        message["To"] = email
        message.set_content(
            "Enter this code to create your Umbra account:\n\n"
            f"{code}\n\n"
            f"It expires in {minutes} minutes. If you did not ask for it, "
            "you can ignore this email."
        )
        await asyncio.to_thread(self._deliver, message)

    def _deliver(self, message: EmailMessage) -> None:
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
