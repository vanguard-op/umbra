"""C-005 failure rendering for the internal thread-context route.

C-001's public problem envelope carries no ``code`` property, while the internal
domain-context boundary declares one. This module renders the internal shape and
wires the per-route adapter that maps body validation, a missing thread, and a
store outage to the contract's 400, 404, 429, and 503.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Coroutine
from typing import Any

from fastapi import Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute

from app.conversations.schemas import DomainProblem, ProblemCode

_PROBLEM_BASE_URI = "https://umbra.app/problems/thread-context"

_DEFAULT_TITLES: dict[ProblemCode, str] = {
    ProblemCode.MALFORMED_REQUEST: "Malformed Request",
    ProblemCode.NOT_FOUND: "Not Found",
    ProblemCode.DEPENDENCY_UNAVAILABLE: "Service Unavailable",
    ProblemCode.RATE_LIMITED: "Too Many Requests",
}

_PROBLEM_SLUGS: dict[ProblemCode, str] = {
    ProblemCode.MALFORMED_REQUEST: "malformed-request",
    ProblemCode.NOT_FOUND: "not-found",
    ProblemCode.DEPENDENCY_UNAVAILABLE: "dependency-unavailable",
    ProblemCode.RATE_LIMITED: "rate-limited",
}


class ConversationProblem(Exception):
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
        self.title = _DEFAULT_TITLES[code]
        self.headers = headers

    @classmethod
    def malformed_request(cls) -> ConversationProblem:
        return cls(
            status=400,
            code=ProblemCode.MALFORMED_REQUEST,
            detail="The thread-context request does not match the declared shape.",
        )

    @classmethod
    def not_found(cls) -> ConversationProblem:
        return cls(
            status=404,
            code=ProblemCode.NOT_FOUND,
            detail="The requested thread was not found.",
        )

    @classmethod
    def dependency_unavailable(cls) -> ConversationProblem:
        return cls(
            status=503,
            code=ProblemCode.DEPENDENCY_UNAVAILABLE,
            detail="The conversation store is unavailable.",
        )

    @classmethod
    def rate_limited(cls, retry_after: int) -> ConversationProblem:
        return cls(
            status=429,
            code=ProblemCode.RATE_LIMITED,
            detail="The thread-context rate limit was exceeded.",
            headers={"Retry-After": str(max(int(retry_after), 1))},
        )


def _correlation_id(request: Request) -> str:
    value = getattr(request.state, "correlation_id", None)
    return str(value) if value else uuid.uuid4().hex


def render_problem(request: Request, problem: ConversationProblem) -> JSONResponse:
    """Render a C-005 problem bound to this request's correlation identifier."""
    payload = DomainProblem(
        type=f"{_PROBLEM_BASE_URI}/{_PROBLEM_SLUGS[problem.code]}",
        title=problem.title,
        status=problem.status,
        detail=problem.detail,
        instance=request.url.path,
        correlationId=_correlation_id(request),
        code=problem.code,
    )
    return JSONResponse(
        status_code=problem.status,
        content=payload.model_dump(exclude_none=True),
        media_type="application/problem+json",
        headers=problem.headers,
    )


class ThreadContextRoute(APIRoute):
    """Render C-005 problems instead of the public envelope for this route."""

    def get_route_handler(
        self,
    ) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        handler = super().get_route_handler()

        async def handle(request: Request) -> Response:
            try:
                return await handler(request)
            except ConversationProblem as problem:
                return render_problem(request, problem)
            except RequestValidationError:
                return render_problem(request, ConversationProblem.malformed_request())

        return handle
