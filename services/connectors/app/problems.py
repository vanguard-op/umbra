"""RFC 9457 problem responses for the connector boundary (C-006).

The body carries the typed connector ``code`` the caller maps to its stated
fallback, plus the request correlation id. Provider bodies, tokens, addresses,
and subjects never enter an error payload (services/connectors/AGENTS.md).
"""

from __future__ import annotations

import logging
import uuid
from typing import Literal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("app.problems")

ProblemCode = Literal[
    "malformed_request",
    "invalid_signature",
    "invalid_state",
    "not_found",
    "grant_revoked",
    "connection_inactive",
    "scope_missing",
    "invalid_parameters",
    "unsupported_action",
    "not_authenticating",
    "not_refundable",
    "rate_limited",
    "provider_unavailable",
    "dependency_unavailable",
]

PROBLEM_BASE_URI = "https://umbra.app/problems"

_DEFAULT_TITLES: dict[int, str] = {
    400: "Bad Request",
    401: "Unauthorized",
    404: "Not Found",
    409: "Conflict",
    422: "Unprocessable Content",
    429: "Too Many Requests",
    500: "Internal Server Error",
    503: "Service Unavailable",
}


class ConnectorProblem(BaseModel):
    """RFC 9457 problem details with the connector failure class."""

    model_config = ConfigDict(extra="forbid")

    type: str
    title: str
    status: int
    detail: str
    instance: str | None = None
    correlationId: str
    code: ProblemCode


class ProblemError(Exception):
    """A deliberately authored problem response raised from a route or service."""

    def __init__(
        self,
        *,
        status: int,
        code: ProblemCode,
        detail: str,
        title: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(detail)
        self.status = status
        self.code = code
        self.detail = detail
        self.title = title or _DEFAULT_TITLES.get(status, "Service Unavailable")
        self.headers = headers


def correlation_id(request: Request) -> str:
    value = getattr(request.state, "correlation_id", None)
    return str(value) if value else uuid.uuid4().hex


def problem_response(
    request: Request,
    *,
    status: int,
    code: ProblemCode,
    detail: str,
    title: str | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """Build the contract's problem body for one request."""
    payload = ConnectorProblem(
        type=f"{PROBLEM_BASE_URI}/{code.replace('_', '-')}",
        title=title or _DEFAULT_TITLES.get(status, "Service Unavailable"),
        status=status,
        detail=detail,
        instance=request.url.path,
        correlationId=correlation_id(request),
        code=code,
    )
    return JSONResponse(
        status_code=status,
        content=payload.model_dump(mode="json", exclude_none=True),
        media_type="application/problem+json",
        headers=headers,
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Install the connector's typed problem handlers."""

    @app.exception_handler(ProblemError)
    async def _problem(request: Request, exc: ProblemError) -> JSONResponse:
        return problem_response(
            request,
            status=exc.status,
            code=exc.code,
            detail=exc.detail,
            title=exc.title,
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        # The rejected value is never echoed: a validation error can carry an
        # authorization code or a token (NFR-018).
        return problem_response(
            request,
            status=400,
            code="malformed_request",
            detail="The request is malformed or does not match the declared shape.",
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code: ProblemCode = "not_found" if exc.status_code == 404 else "malformed_request"
        return problem_response(
            request,
            status=exc.status_code,
            code=code,
            detail=str(exc.detail) if exc.detail else "The request was rejected.",
        )

    @app.exception_handler(Exception)
    async def _unexpected(request: Request, exc: Exception) -> JSONResponse:
        logger.exception(
            "unhandled connector failure",
            extra={"correlationId": correlation_id(request)},
        )
        return problem_response(
            request,
            status=500,
            code="dependency_unavailable",
            detail="An unexpected server condition prevented the request.",
        )


__all__ = [
    "ConnectorProblem",
    "ProblemCode",
    "ProblemError",
    "correlation_id",
    "problem_response",
    "register_exception_handlers",
]
