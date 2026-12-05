"""Structured JSON logging and request context for the Model Gateway.

Records carry an allowlist of operational fields: identifiers, capability,
model version, token counts, cost, latency, and typed codes. Prompt text, message
content, memory content, vectors, credentials, and provider error bodies never
enter a log line (NFR-017, NFR-018).
"""

from __future__ import annotations

import json
import logging
import sys
from contextvars import ContextVar, Token
from datetime import UTC, datetime
from typing import Any

REQUEST_ID: ContextVar[str | None] = ContextVar("request_id", default=None)
CORRELATION_ID: ContextVar[str | None] = ContextVar("correlation_id", default=None)

# Only these record extras are emitted. A field added by mistake is dropped
# rather than relying on a redaction list staying complete.
_ALLOWED_EXTRA_KEYS = frozenset(
    {
        "method",
        "path",
        "status",
        "durationMs",
        "capability",
        "modelVersion",
        "provider",
        "outcome",
        "inputTokens",
        "outputTokens",
        "totalTokens",
        "costMicros",
        "currency",
        "latencyMs",
        "attempts",
        "code",
        "environment",
        "buildVersion",
        "errorType",
    }
)

_RESERVED_ATTRS = frozenset(logging.LogRecord("", 0, "", 0, "", (), None).__dict__) | {
    "asctime",
    "message",
    "taskName",
}


def set_request_context(request_id: str, correlation_id: str) -> tuple[Token, Token]:
    """Bind the current request's identifiers for records emitted downstream."""
    return REQUEST_ID.set(request_id), CORRELATION_ID.set(correlation_id)


def reset_request_context(tokens: tuple[Token, Token]) -> None:
    request_token, correlation_token = tokens
    REQUEST_ID.reset(request_token)
    CORRELATION_ID.reset(correlation_token)


def current_request_id() -> str | None:
    return REQUEST_ID.get()


def current_correlation_id() -> str | None:
    return CORRELATION_ID.get()


class JsonFormatter(logging.Formatter):
    """Render a log record as one JSON object with allowlisted extras only."""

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
            if key in _ALLOWED_EXTRA_KEYS:
                payload[key] = value

        if record.exc_info and record.exc_info[0] is not None:
            # The class name is enough to triage; the message can carry input or
            # provider text.
            payload["errorType"] = record.exc_info[0].__name__

        return json.dumps(payload, default=str, separators=(",", ":"))


def configure_logging(level: str) -> None:
    """Route process logging through the JSON formatter exactly once."""
    root = logging.getLogger()
    root.setLevel(level)
    for handler in list(root.handlers):
        if not getattr(handler, "_umbra_json_handler", False):
            root.removeHandler(handler)

    if not any(getattr(handler, "_umbra_json_handler", False) for handler in root.handlers):
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        handler.setLevel(level)
        handler._umbra_json_handler = True  # type: ignore[attr-defined]
        root.addHandler(handler)

    for name in ("uvicorn", "uvicorn.error"):
        uvicorn_logger = logging.getLogger(name)
        uvicorn_logger.handlers.clear()
        uvicorn_logger.propagate = True
    logging.getLogger("uvicorn.access").disabled = True
