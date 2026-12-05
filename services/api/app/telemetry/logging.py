"""Structured JSON logging with request context and redaction.

Log records carry an allowlist of operational fields and never a message body,
memory content, token, or unmasked identity (NFR-017, NFR-018, NFR-021). The
formatter also redacts structured extras whose names identify sensitive data, so a
misplaced field cannot leak through a log line.
"""

from __future__ import annotations

import json
import logging
import re
import sys
from contextvars import ContextVar, Token
from datetime import UTC, datetime
from typing import Any

REQUEST_ID: ContextVar[str | None] = ContextVar("request_id", default=None)
CORRELATION_ID: ContextVar[str | None] = ContextVar("correlation_id", default=None)

REDACTED = "[REDACTED]"

# Names, or parts of names, that identify content or credentials which must not
# reach a log sink. Normalisation drops case and punctuation before comparison.
_SENSITIVE_KEY_PARTS = frozenset(
    {
        "authorization",
        "cookie",
        "token",
        "password",
        "secret",
        "apikey",
        "accesskey",
        "pin",
        "body",
        "content",
        "prompt",
        "email",
        "displayname",
    }
)

# Fields the formatter sets itself; anything else on the record is an extra.
_RESERVED_ATTRS = frozenset(logging.LogRecord("", 0, "", 0, "", (), None).__dict__) | {
    "asctime",
    "message",
    "taskName",
}


def set_request_context(request_id: str, correlation_id: str) -> tuple[Token, Token]:
    """Bind the current request's identifiers for log records emitted downstream."""
    return REQUEST_ID.set(request_id), CORRELATION_ID.set(correlation_id)


def reset_request_context(tokens: tuple[Token, Token]) -> None:
    request_token, correlation_token = tokens
    REQUEST_ID.reset(request_token)
    CORRELATION_ID.reset(correlation_token)


def current_request_id() -> str | None:
    return REQUEST_ID.get()


def current_correlation_id() -> str | None:
    return CORRELATION_ID.get()


def _normalise_key(key: str) -> str:
    return re.sub(r"[^a-z0-9]", "", key.lower())


def is_sensitive_key(key: str) -> bool:
    normalised = _normalise_key(key)
    return any(part in normalised for part in _SENSITIVE_KEY_PARTS)


def redact_value(key: str, value: Any) -> Any:
    """Redact a structured value by its key name, recursing into containers."""
    if is_sensitive_key(key):
        return REDACTED
    if isinstance(value, dict):
        return {item_key: redact_value(item_key, item) for item_key, item in value.items()}
    if isinstance(value, list | tuple):
        return [redact_value(key, item) for item in value]
    return value


class JsonFormatter(logging.Formatter):
    """Render a log record as one JSON object with no free-form traceback."""

    def format(self, record: logging.LogRecord) -> str:
        timestamp = datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        payload: dict[str, Any] = {
            "timestamp": timestamp,
            "level": record.levelname.lower(),
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
        }

        request_id = current_request_id()
        correlation_id = current_correlation_id()
        if request_id:
            payload["requestId"] = request_id
        if correlation_id:
            payload["correlationId"] = correlation_id

        for key, value in record.__dict__.items():
            if key in _RESERVED_ATTRS or key.startswith("_"):
                continue
            redacted = redact_value(key, value)
            if redacted is not None:
                payload[key] = redacted

        if record.exc_info and record.exc_info[0] is not None:
            # The class name is enough to triage; the message can carry SQL or provider text.
            payload["errorType"] = record.exc_info[0].__name__

        return json.dumps(payload, default=str, separators=(",", ":"))


def configure_logging(level: str) -> None:
    """Add the structured JSON handler once, leaving other root handlers alone.

    A test runner, an embedding process, or a platform collector may already own a
    root handler. Removing it would silently drop those records, so configuration
    is additive: the first call installs the JSON handler and later calls only
    refresh its level.
    """
    root = logging.getLogger()
    root.setLevel(level)

    json_handler = next(
        (
            handler
            for handler in root.handlers
            if getattr(handler, "_umbra_json_handler", False)
        ),
        None,
    )
    if json_handler is None:
        json_handler = logging.StreamHandler(sys.stdout)
        json_handler.setFormatter(JsonFormatter())
        json_handler._umbra_json_handler = True  # type: ignore[attr-defined]
        root.addHandler(json_handler)
    json_handler.setLevel(level)

    # Route uvicorn's own events through the JSON handler, and let the gateway's
    # access record replace uvicorn's unredacted access line.
    for name in ("uvicorn", "uvicorn.error"):
        uvicorn_logger = logging.getLogger(name)
        uvicorn_logger.handlers.clear()
        uvicorn_logger.propagate = True
    logging.getLogger("uvicorn.access").disabled = True
