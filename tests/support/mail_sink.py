"""A local SMTP sink for the gate's boot checks.

The product sends one-time codes and invitations through ``SMTP_URL``. The gate
must exercise the real mail transport — ``SmtpEmailSender`` opens an SMTPS
connection and authenticates — without reaching a live provider. This module
starts an implicit-TLS SMTP server with a freshly generated self-signed
certificate, records each accepted message as one JSON line, and prints the code
the message carried.

It is test configuration, not product code: it lives under ``tests/support`` and
is started beside the stack the gate boots (``tests/AGENTS.md``).
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import os
import re
import ssl
import tempfile
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from email import message_from_bytes
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 1465
DEFAULT_PATH = "/tmp/opencode/umbra-mail.jsonl"
_CODE_PATTERN = re.compile(r"\b(\d{6})\b")
_INVITE_PATTERN = re.compile(r"https?://\S+/invite/[A-Za-z0-9_-]+")


@dataclass
class CapturedMail:
    """One accepted message in the sink's record."""

    to: str
    subject: str
    body: str
    received_at: str

    def as_record(self) -> dict[str, str]:
        return {
            "to": self.to,
            "subject": self.subject,
            "body": self.body,
            "receivedAt": self.received_at,
        }


def _certificate(directory: Path) -> tuple[Path, Path]:
    """Write a private key and self-signed certificate for ``localhost``."""
    key = ec.generate_private_key(ec.SECP256R1())
    subject = issuer = x509.Name(
        [
            x509.NameAttribute(NameOID.COMMON_NAME, "localhost"),
        ]
    )
    now = datetime.now(UTC)
    certificate = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=5))
        .not_valid_after(now + timedelta(days=2))
        .add_extension(
            x509.SubjectAlternativeName(
                [
                    x509.DNSName("localhost"),
                    x509.IPAddress(ipaddress.ip_address("127.0.0.1")),
                ]
            ),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )
    key_path = directory / "mail-sink.key"
    cert_path = directory / "mail-sink.crt"
    key_path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.TraditionalOpenSSL,
            serialization.NoEncryption(),
        )
    )
    cert_path.write_bytes(certificate.public_bytes(serialization.Encoding.PEM))
    return key_path, cert_path


class MailSink:
    """A minimal implicit-TLS SMTP server that records delivered messages."""

    def __init__(self, host: str, port: int, path: Path) -> None:
        self._host = host
        self._port = port
        self._path = path

    @property
    def url(self) -> str:
        return f"smtps://{self._host}:{self._port}"

    async def serve_forever(self) -> None:
        import asyncio

        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.touch(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="umbra-mail-") as directory:
            key_path, cert_path = _certificate(Path(directory))
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.load_cert_chain(cert_path, key_path)
            server = await asyncio.start_server(
                self._handle,
                self._host,
                self._port,
                ssl=context,
            )
            print(
                json.dumps(
                    {
                        "status": "listening",
                        "url": self.url,
                        "path": str(self._path),
                    }
                ),
                flush=True,
            )
            async with server:
                await server.serve_forever()

    async def _handle(self, reader, writer) -> None:
        try:
            await self._session(reader, writer)
        finally:
            writer.close()
            try:
                await writer.wait_closed()
            except (ConnectionError, OSError):
                pass

    async def _session(self, reader, writer) -> None:
        await self._reply(writer, "220 localhost Umbra ESMTP")
        sender = ""
        recipients: list[str] = []
        while True:
            line = await reader.readline()
            if not line:
                return
            command = line.decode("utf-8", "replace").strip()
            verb = command.split(" ", 1)[0].upper()
            if verb in {"EHLO", "HELO"}:
                await self._reply_multi(
                    writer,
                    [
                        "250-localhost",
                        "250-AUTH PLAIN LOGIN",
                        "250-8BITMIME",
                        "250 SMTPUTF8",
                    ],
                )
            elif verb == "AUTH":
                await self._reply(writer, "235 2.7.0 Authentication successful")
            elif verb == "MAIL":
                sender = command[10:].strip()
                recipients = []
                await self._reply(writer, "250 2.1.0 Ok")
            elif verb == "RCPT":
                recipients.append(command[8:].strip())
                await self._reply(writer, "250 2.1.5 Ok")
            elif verb == "DATA":
                await self._reply(writer, "354 End data with <CR><LF>.<CR><LF>")
                raw = await self._read_data(reader)
                self._record(sender, recipients, raw)
                await self._reply(writer, "250 2.0.0 Ok: queued")
            elif verb == "RSET":
                sender = ""
                recipients = []
                await self._reply(writer, "250 2.0.0 Ok")
            elif verb == "NOOP":
                await self._reply(writer, "250 2.0.0 Ok")
            elif verb == "QUIT":
                await self._reply(writer, "221 2.0.0 Bye")
                return
            else:
                await self._reply(writer, "250 2.0.0 Ok")

    async def _read_data(self, reader) -> bytes:
        chunks: list[bytes] = []
        while True:
            line = await reader.readline()
            if not line or line in {b".\r\n", b".\n"}:
                break
            if line.startswith(b".."):
                line = line[1:]
            chunks.append(line)
        return b"".join(chunks)

    def _record(self, sender: str, recipients: list[str], raw: bytes) -> None:
        parsed = message_from_bytes(raw)
        body = ""
        if parsed.is_multipart():
            for part in parsed.walk():
                if part.get_content_type() == "text/plain":
                    body = part.get_payload(decode=True).decode("utf-8", "replace")
                    break
        else:
            payload = parsed.get_payload(decode=True)
            body = payload.decode("utf-8", "replace") if payload else ""
        record = CapturedMail(
            to=", ".join(recipients) or parsed.get("To", ""),
            subject=parsed.get("Subject", ""),
            body=body,
            received_at=datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        )
        with self._path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record.as_record(), ensure_ascii=False) + "\n")
        code = _CODE_PATTERN.search(body)
        invite = _INVITE_PATTERN.search(body)
        print(
            json.dumps(
                {
                    "status": "delivered",
                    "to": record.to,
                    "subject": record.subject,
                    "code": code.group(1) if code else None,
                    "invite": invite.group(0) if invite else None,
                }
            ),
            flush=True,
        )

    @staticmethod
    async def _reply(writer, line: str) -> None:
        writer.write((line + "\r\n").encode("utf-8"))
        await writer.drain()

    @staticmethod
    async def _reply_multi(writer, lines: list[str]) -> None:
        writer.write(("\r\n".join(lines) + "\r\n").encode("utf-8"))
        await writer.drain()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Umbra gate SMTP sink")
    parser.add_argument("--host", default=os.environ.get("UMBRA_MAIL_SINK_HOST", DEFAULT_HOST))
    parser.add_argument(
        "--port", type=int, default=int(os.environ.get("UMBRA_MAIL_SINK_PORT", DEFAULT_PORT))
    )
    parser.add_argument(
        "--path", type=Path, default=Path(os.environ.get("UMBRA_MAIL_SINK_PATH", DEFAULT_PATH))
    )
    arguments = parser.parse_args()
    import asyncio

    asyncio.run(MailSink(arguments.host, arguments.port, arguments.path).serve_forever())


if __name__ == "__main__":
    main()
