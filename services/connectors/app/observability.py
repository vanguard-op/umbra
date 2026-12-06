"""Request correlation and structured logging for the connector service.

Logs carry connection id, provider, action id, correlation id, outcome, and
latency only. Authorization headers, authorization codes, OAuth state, tokens,
and request bodies are never logged (services/connectors/AGENTS.md).
"""

from __future__ import annotations

import logging
import re
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

_CORRELATION_HEADER = "X-Correlation-Id"
_CORRELATION_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")
_SENSITIVE_PATTERN = re.compile(
    r"(?i)(authorization|access_token|refresh_token|code_verifier|state|signature)"
    r"([=: ]+)([^\s,;\"']+)"
)


class RedactingFilter(logging.Filter):
    """Remove token-shaped values from a formatted log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = _SENSITIVE_PATTERN.sub(r"\1\2[redacted]", record.msg)
        return True


def configure_logging(level: str) -> None:
    """Configure one process logger without disabling another service's loggers."""
    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    )
    handler.addFilter(RedactingFilter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level)


class RequestContextMiddleware(BaseHTTPMiddleware):
    """Attach a correlation id to the request and echo it on the response."""

    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        incoming = request.headers.get(_CORRELATION_HEADER)
        correlation_id = (
            incoming if incoming and _CORRELATION_PATTERN.fullmatch(incoming) else uuid.uuid4().hex
        )
        request.state.correlation_id = correlation_id
        response = await call_next(request)
        response.headers[_CORRELATION_HEADER] = correlation_id
        return response
