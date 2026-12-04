"""Typed failure model and exception handlers (C-001, C-002).

Every error is rendered as RFC 9457 problem details with the Umbra correlation
envelope. Responses never carry a stack trace, SQL fragment, provider text, or the
rejected input value, so a validation failure cannot echo a message body or token
(NFR-018, NFR-021).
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
from pydantic import BaseModel, ConfigDict
from starlette.exceptions import HTTPException as StarletteHTTPException

PROBLEM_BASE_URI = "https://umbra.app/problems"

logger = logging.getLogger("app.errors")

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
    403: "The caller is not allowed to perform this operation.",
    404: "The requested resource was not found.",
    405: "The method is not allowed for this resource.",
    409: "The request conflicts with the current state of the resource.",
    422: "The request did not match the declared schema.",
    429: "The rate limit was exceeded.",
    500: "An unexpected server condition prevented the request.",
    503: "A required dependency is unavailable.",
}


class Problem(BaseModel):
    """RFC 9457 problem details with the Umbra correlation identifier."""

    model_config = ConfigDict(extra="forbid")

    type: str
    title: str
    status: int
    detail: str
    instance: str | None = None
    correlationId: str


class ProblemException(Exception):
    """Raise a deliberately authored problem response from a route or service."""

    def __init__(
        self,
        *,
        status: int,
        detail: str,
        title: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(detail)
        self.status = status
        self.detail = detail
        self.title = title or _title_for(status)
        self.headers = headers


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
    title: str | None = None,
    detail: str | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """Build a problem-details response bound to this request's correlation id."""
    resolved_title = title or _title_for(status)
    payload = Problem(
        type=f"{PROBLEM_BASE_URI}/{_slug_for(status)}",
        title=resolved_title,
        status=status,
        detail=detail or _DEFAULT_DETAILS.get(status, _DEFAULT_DETAILS[500]),
        instance=request.url.path,
        correlationId=_correlation_id(request),
    )
    return JSONResponse(
        status_code=status,
        content=payload.model_dump(exclude_none=True),
        media_type="application/problem+json",
        headers=headers,
    )


async def _problem_exception_handler(request: Request, exc: ProblemException) -> JSONResponse:
    return problem_response(
        request,
        status=exc.status,
        title=exc.title,
        detail=exc.detail,
        headers=exc.headers,
    )


async def _http_exception_handler(
    request: Request,
    exc: StarletteHTTPException,
) -> JSONResponse:
    status = exc.status_code if 400 <= exc.status_code <= 599 else 500
    detail = None
    if status == 404:
        detail = "No route matches the requested path."
    headers = getattr(exc, "headers", None)
    return problem_response(request, status=status, detail=detail, headers=headers)


async def _validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    # The validation error list carries the rejected input, which may be a message
    # body or a credential. Report the class of failure only.
    return problem_response(request, status=422)


async def _unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    # The request context is unbound by the time the outer error middleware runs,
    # so carry the identifiers explicitly. The formatter omits the traceback text.
    logger.error(
        "unhandled exception",
        exc_info=(type(exc), exc, exc.__traceback__),
        extra={
            "errorType": type(exc).__name__,
            "requestId": getattr(request.state, "request_id", None),
            "correlationId": _correlation_id(request),
        },
    )
    return problem_response(request, status=500)


def register_exception_handlers(app: FastAPI) -> None:
    """Install the problem-details handlers on the application."""
    handlers: dict[Any, Any] = {
        ProblemException: _problem_exception_handler,
        StarletteHTTPException: _http_exception_handler,
        RequestValidationError: _validation_exception_handler,
        Exception: _unhandled_exception_handler,
    }
    for exception_type, handler in handlers.items():
        app.add_exception_handler(exception_type, handler)
