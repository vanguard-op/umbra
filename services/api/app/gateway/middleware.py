"""Request identifier, correlation identifier, and structured access logging.

Identifiers are accepted from the client only when they are short and use a safe
character set; otherwise the gateway generates them. The response always echoes
both, so a client report and a server log line can be matched (NFR-021).
"""

from __future__ import annotations

import logging
import re
import time
import uuid

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.telemetry.logging import reset_request_context, set_request_context

REQUEST_ID_HEADER = "x-request-id"
CORRELATION_ID_HEADER = "x-correlation-id"

_SAFE_IDENTIFIER = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")
_MAX_PATH_IN_LOG = 512

# A redacted path segment stands in for a path parameter the contract marks
# sensitive when no route template matched the request.
_REDACTED_SEGMENT = "{redacted}"

# C-001: the plaintext invite token travels in the path. For a request whose
# path did not match a route template, the segment immediately inside each of
# these collections is opaque and is never recorded.
_SENSITIVE_COLLECTIONS = frozenset({"invites"})

access_logger = logging.getLogger("app.request")


def _identifier(value: str | None) -> str | None:
    if value and _SAFE_IDENTIFIER.fullmatch(value):
        return value
    return None


class RequestContextMiddleware:
    """Bind request identifiers for the duration of one HTTP request."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        request_id = _identifier(headers.get(REQUEST_ID_HEADER)) or uuid.uuid4().hex
        correlation_id = _identifier(headers.get(CORRELATION_ID_HEADER)) or request_id

        state = scope.setdefault("state", {})
        state["request_id"] = request_id
        state["correlation_id"] = correlation_id

        tokens = set_request_context(request_id, correlation_id)
        started = time.perf_counter()
        status_code = 500
        sent_response = False
        failed = False

        async def send_with_identifiers(message: Message) -> None:
            nonlocal sent_response, status_code
            if message["type"] == "http.response.start":
                sent_response = True
                status_code = message["status"]
                response_headers = MutableHeaders(scope=message)
                response_headers[REQUEST_ID_HEADER] = request_id
                response_headers[CORRELATION_ID_HEADER] = correlation_id
            await send(message)

        try:
            await self.app(scope, receive, send_with_identifiers)
        except Exception:
            failed = True
            access_logger.error(
                "request failed",
                extra=_access_fields(scope, 500, started),
            )
            raise
        finally:
            if not failed and sent_response:
                access_logger.info(
                    "request completed",
                    extra=_access_fields(scope, status_code, started),
                )
            reset_request_context(tokens)


def _access_fields(scope: Scope, status: int, started: float) -> dict[str, object]:
    """Build the allowlisted access record; the query string and body are excluded."""
    return {
        "method": scope.get("method", ""),
        "path": _loggable_path(scope)[:_MAX_PATH_IN_LOG],
        "status": status,
        "durationMs": round((time.perf_counter() - started) * 1000, 3),
    }


def _loggable_path(scope: Scope) -> str:
    """Return the matched route template, or a path with sensitive segments removed.

    FastAPI records the resolved route on the scope before the endpoint runs.
    The effective route context carries the full template, including the mount
    prefix, so parameter names replace client values (C-001, NFR-017, NFR-018).
    An unmatched request has no template; its opaque path parameters are
    replaced before the path reaches the log.
    """
    fastapi_scope = scope.get("fastapi")
    if isinstance(fastapi_scope, dict):
        template = getattr(
            fastapi_scope.get("effective_route_context"), "path_format", None
        )
        if isinstance(template, str) and template:
            return template
    template = getattr(scope.get("route"), "path", None)
    if isinstance(template, str) and template:
        return template
    return _redact_path(str(scope.get("path", "")))


def _redact_path(path: str) -> str:
    segments = path.split("/")
    redacted_values: set[str] = set()
    redact_next = False
    for index, segment in enumerate(segments):
        if segment in redacted_values:
            segments[index] = _REDACTED_SEGMENT
            continue
        if redact_next and segment:
            redacted_values.add(segment)
            segments[index] = _REDACTED_SEGMENT
            redact_next = False
            continue
        if segment in _SENSITIVE_COLLECTIONS:
            redact_next = True
    return "/".join(segments)
