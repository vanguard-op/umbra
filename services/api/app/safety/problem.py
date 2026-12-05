"""C-005 failure rendering for the internal safety-check route.

The public gateway envelope (``app.errors``) is C-001/C-002 shaped and carries no
``code`` property. The internal boundary declares its own ``DomainProblem`` with
a typed failure class, so this module renders it and maps body validation, a
throttled caller, and an unavailable classifier to the contract's 400, 429, and
503.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Coroutine
from typing import Any

from fastapi import Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute

from app.safety.schemas import DomainProblem, ProblemCode

_PROBLEM_BASE_URI = "https://umbra.app/problems/safety"

_TITLES: dict[ProblemCode, str] = {
    ProblemCode.MALFORMED_REQUEST: "Malformed Request",
    ProblemCode.NOT_FOUND: "Not Found",
    ProblemCode.DEPENDENCY_UNAVAILABLE: "Service Unavailable",
    ProblemCode.RATE_LIMITED: "Too Many Requests",
}

_SLUGS: dict[ProblemCode, str] = {
    ProblemCode.MALFORMED_REQUEST: "malformed-request",
    ProblemCode.NOT_FOUND: "not-found",
    ProblemCode.DEPENDENCY_UNAVAILABLE: "dependency-unavailable",
    ProblemCode.RATE_LIMITED: "rate-limited",
}


class SafetyProblem(Exception):
    """A deliberate C-005 failure with one of the contract's statuses and codes."""

    def __init__(
        self,
        *,
        status: int,
        code: ProblemCode,
        detail: str,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(detail)
        self.status = status
        self.code = code
        self.detail = detail
        self.title = _TITLES[code]
        self.headers = headers

    @classmethod
    def malformed_request(cls) -> SafetyProblem:
        return cls(
            status=400,
            code=ProblemCode.MALFORMED_REQUEST,
            detail="The safety-check request does not match the declared shape.",
        )

    @classmethod
    def dependency_unavailable(cls) -> SafetyProblem:
        return cls(
            status=503,
            code=ProblemCode.DEPENDENCY_UNAVAILABLE,
            detail="The safety classifier is unavailable.",
        )

    @classmethod
    def rate_limited(cls, retry_after: int) -> SafetyProblem:
        return cls(
            status=429,
            code=ProblemCode.RATE_LIMITED,
            detail="The safety-check rate limit was exceeded.",
            headers={"Retry-After": str(max(int(retry_after), 1))},
        )


def _correlation_id(request: Request) -> str:
    value = getattr(request.state, "correlation_id", None)
    return str(value) if value else uuid.uuid4().hex


def render_problem(request: Request, problem: SafetyProblem) -> JSONResponse:
    """Render a C-005 problem bound to this request's correlation identifier."""
    payload = DomainProblem(
        type=f"{_PROBLEM_BASE_URI}/{_SLUGS[problem.code]}",
        title=problem.title,
        status=problem.status,
        detail=problem.detail,
        instance=request.url.path,
        correlationId=_correlation_id(request),
        code=problem.code,
    )
    return JSONResponse(
        status_code=problem.status,
        content=payload.model_dump(by_alias=True, exclude_none=True),
        media_type="application/problem+json",
        headers=problem.headers,
    )


class SafetyCheckRoute(APIRoute):
    """Render C-005 problems instead of the public envelope for this route."""

    def get_route_handler(
        self,
    ) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        handler = super().get_route_handler()

        async def handle(request: Request) -> Response:
            try:
                return await handler(request)
            except SafetyProblem as problem:
                return render_problem(request, problem)
            except RequestValidationError:
                return render_problem(request, SafetyProblem.malformed_request())

        return handle


__all__ = ["SafetyCheckRoute", "SafetyProblem", "render_problem"]
