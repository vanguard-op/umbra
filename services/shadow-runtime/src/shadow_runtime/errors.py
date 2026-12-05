"""Typed turn failures rendered as RFC 9457 problem details (C-003).

Every failure carries one of the contract's declared error codes. Response
bodies never contain message text, memory content, a stack trace, provider text,
or the rejected input value.
"""

from __future__ import annotations

import logging
import re
import uuid
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from shadow_runtime.models.turns import ProblemCode, TurnProblem

PROBLEM_BASE_URI = "https://umbra.app/problems"

logger = logging.getLogger("shadow_runtime.errors")

_DEFAULT_TITLES: dict[int, str] = {
    400: "Bad Request",
    401: "Unauthorized",
    403: "Forbidden",
    404: "Not Found",
    405: "Method Not Allowed",
    409: "Conflict",
    422: "Unprocessable Content",
    429: "Too Many Requests",
    500: "Internal Server Error",
    503: "Service Unavailable",
}

_DEFAULT_DETAILS: dict[int, str] = {
    400: "The request is malformed.",
    401: "Authentication is required.",
    403: "The thread or consent does not permit this turn.",
    404: "The requested resource was not found.",
    405: "The method is not allowed for this resource.",
    409: "The turn was held and must not be delivered.",
    422: "The thread is not active.",
    429: "The rate limit was exceeded.",
    500: "A configuration error prevented the turn.",
    503: "A required dependency is unavailable.",
}

# C-003 revision 1 names eight failure classes. A malformed request is the
# fallback for the shapes the contract does not give a more specific class.
_DEFAULT_CODES: dict[int, ProblemCode] = {
    400: "malformed_request",
    401: "consent_withdrawn",
    403: "consent_withdrawn",
    404: "malformed_request",
    405: "malformed_request",
    409: "safety_hold",
    422: "inactive_thread",
    429: "rate_limited",
    500: "configuration_error",
    503: "dependency_unavailable",
}


class TurnFailure(Exception):
    """A deliberately authored turn failure with a contract error code."""

    def __init__(
        self,
        *,
        status: int,
        code: ProblemCode | None = None,
        detail: str | None = None,
        title: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.status = status
        self.code: ProblemCode = code or _DEFAULT_CODES.get(status, "configuration_error")
        self.detail = detail or _DEFAULT_DETAILS.get(status, _DEFAULT_DETAILS[500])
        self.title = title or _title_for(status)
        self.headers = headers or {}
        super().__init__(self.detail)


class MalformedRequest(TurnFailure):
    """The request does not match the declared C-003 shape."""

    def __init__(self, detail: str) -> None:
        super().__init__(status=400, code="malformed_request", detail=detail)


class ConfigurationError(TurnFailure):
    """A prompt, template, pin, or session-state version is missing or inconsistent."""

    def __init__(self, detail: str) -> None:
        super().__init__(status=500, code="configuration_error", detail=detail)


class ConsentWithdrawn(TurnFailure):
    """The thread participant has withdrawn shadow consent."""

    def __init__(self, detail: str) -> None:
        super().__init__(status=403, code="consent_withdrawn", detail=detail)


class InactiveThread(TurnFailure):
    """The thread is not active, so the turn cannot run."""

    def __init__(self, detail: str) -> None:
        super().__init__(status=422, code="inactive_thread", detail=detail)


class SafetyHold(TurnFailure):
    """The turn is held and must not be delivered."""

    def __init__(self, detail: str) -> None:
        super().__init__(status=409, code="safety_hold", detail=detail)


class ModelUnavailable(TurnFailure):
    """The pinned model is unavailable or returned an unusable result."""

    def __init__(self, detail: str) -> None:
        super().__init__(status=503, code="model_unavailable", detail=detail)


class DependencyUnavailable(TurnFailure):
    """A required domain service is unavailable or rejected the call."""

    def __init__(self, detail: str) -> None:
        super().__init__(status=503, code="dependency_unavailable", detail=detail)


class RateLimited(TurnFailure):
    """The caller or an upstream dependency exceeded a rate limit."""

    def __init__(self, detail: str, retry_after: int | None = None) -> None:
        headers = {"Retry-After": str(retry_after)} if retry_after is not None else {}
        super().__init__(status=429, code="rate_limited", detail=detail, headers=headers)


def _title_for(status: int) -> str:
    if status in _DEFAULT_TITLES:
        return _DEFAULT_TITLES[status]
    try:
        return HTTPStatus(status).phrase
    except ValueError:
        return _DEFAULT_TITLES[500]


def _slug_for(status: int) -> str:
    return re.sub(r"[^a-z0-9]+", "-", _title_for(status).lower()).strip("-")


def _correlation_id(request: Request) -> str:
    value = getattr(request.state, "correlation_id", None)
    return str(value) if value else uuid.uuid4().hex


def problem_response(
    request: Request,
    *,
    status: int,
    code: ProblemCode | None = None,
    title: str | None = None,
    detail: str | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """Build a problem-details response bound to this request's correlation id."""
    resolved_title = title or _title_for(status)
    payload = TurnProblem(
        type=f"{PROBLEM_BASE_URI}/{_slug_for(status)}",
        title=resolved_title,
        status=status,
        detail=detail or _DEFAULT_DETAILS.get(status, _DEFAULT_DETAILS[500]),
        instance=request.url.path,
        correlationId=_correlation_id(request),
        code=code or _DEFAULT_CODES.get(status, "configuration_error"),
    )
    return JSONResponse(
        status_code=status,
        content=payload.model_dump(exclude_none=True),
        media_type="application/problem+json",
        headers=headers,
    )


async def _turn_failure_handler(request: Request, exc: TurnFailure) -> JSONResponse:
    return problem_response(
        request,
        status=exc.status,
        code=exc.code,
        title=exc.title,
        detail=exc.detail,
        headers=exc.headers,
    )


async def _http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    status = exc.status_code if 400 <= exc.status_code <= 599 else 500
    detail = "No route matches the requested path." if status == 404 else None
    headers = getattr(exc, "headers", None)
    return problem_response(request, status=status, detail=detail, headers=headers)


async def _validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    # The validation error list echoes the rejected input, which may be message
    # text. Report the class only.
    return problem_response(request, status=400, code="malformed_request")


async def _unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error(
        "unhandled exception",
        exc_info=(type(exc), exc, exc.__traceback__),
        extra={
            "errorType": type(exc).__name__,
            "correlationId": _correlation_id(request),
        },
    )
    return problem_response(request, status=500)


def register_exception_handlers(app: FastAPI) -> None:
    """Install the problem-details handlers on the application."""
    handlers: dict[Any, Any] = {
        TurnFailure: _turn_failure_handler,
        StarletteHTTPException: _http_exception_handler,
        RequestValidationError: _validation_exception_handler,
        Exception: _unhandled_exception_handler,
    }
    for exception_type, handler in handlers.items():
        app.add_exception_handler(exception_type, handler)
