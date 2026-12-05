"""Structured logging with a redaction filter at the process boundary.

Every line is one JSON object. The filter strips message bodies, memory content,
display names, email addresses, access tokens, and provider credentials before a
record is serialized, so a log line carries the correlation id, job id, topic,
attempt, entity ids, and status only (``services/workers/AGENTS.md``).
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from typing import Any

_REDACTED = "[redacted]"

# Field names a job may put on a record. Anything here is removed whether it
# arrived through ``extra`` or a library's own record attributes.
_SENSITIVE_KEYS = frozenset(
    {
        "access_token",
        "body",
        "content",
        "credentials",
        "detail",
        "display_name",
        "email",
        "memory_content",
        "message_body",
        "password",
        "refresh_token",
        "text",
        "token",
    }
)

_RESERVED = frozenset(logging.LogRecord("", 0, "", 0, "", (), None).__dict__) | {
    "message",
    "asctime",
}


class RedactionFilter(logging.Filter):
    """Remove or mask sensitive values before serialization."""

    def filter(self, record: logging.LogRecord) -> bool:
        for key in list(record.__dict__):
            if key.lower() in _SENSITIVE_KEYS:
                record.__dict__[key] = _REDACTED
        return True


class JsonFormatter(logging.Formatter):
    """Serialize one record as a single JSON object."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "time": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key, value in record.__dict__.items():
            if key in _RESERVED or key.startswith("_"):
                continue
            if key.lower() in _SENSITIVE_KEYS:
                payload[key] = _REDACTED
                continue
            payload[key] = value
        return json.dumps(payload, default=str, separators=(",", ":"))


def configure_logging(level: str = "INFO") -> None:
    """Install the JSON handler and redaction filter on the root logger."""
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    handler.addFilter(RedactionFilter())

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)


def worker_logger(name: str = "workers") -> logging.Logger:
    """Return the logger a job writes through."""
    return logging.getLogger(name)


__all__ = [
    "JsonFormatter",
    "RedactionFilter",
    "configure_logging",
    "worker_logger",
]
