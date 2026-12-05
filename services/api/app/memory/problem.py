"""C-005 failure rendering for the internal memory retrieval route.

The public gateway envelope (``app.errors``) is C-001/C-002 shaped and carries no
``code`` property. The internal boundary declares its own problem with a typed
failure class, so this module renders it and maps validation and store failures
to the contract's 400, 429, and 503.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Coroutine
from enum import StrEnum
from typing import Any

from fastapi import Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel
from sqlalchemy.exc import SQLAlchemyError


class ProblemCode(StrEnum):
    """The typed failure classes C-005 declares."""

    MALFORMED_REQUEST = "malformed_request"
    NOT_FOUND = "not_found"
    DEPENDENCY_UNAVAILABLE = "dependency_unavailable"
    RATE_LIMITED = "rate_limited"


class DomainProblem(BaseModel):
    """RFC 9457 problem details with C-005's failure code."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )

    type: str
    title: str
    status: int = Field(ge=100, le=599)
    detail: str
    instance: str | None = None
    correlation_id: str
    code: ProblemCode


_PROBLEM_BASE_URI = "https://umbra.app/problems/memory"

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


class MemoryProblem(Exception):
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
    def malformed_request(cls) -> MemoryProblem:
        return cls(
            status=400,
            code=ProblemCode.MALFORMED_REQUEST,
            detail="The memory retrieval request does not match the declared shape.",
        )

    @classmethod
    def dependency_unavailable(cls) -> MemoryProblem:
        return cls(
            status=503,
            code=ProblemCode.DEPENDENCY_UNAVAILABLE,
            detail="The memory store is unavailable.",
        )

    @classmethod
    def rate_limited(cls, retry_after: int) -> MemoryProblem:
        return cls(
            status=429,
            code=ProblemCode.RATE_LIMITED,
            detail="The memory retrieval rate limit was exceeded.",
            headers={"Retry-After": str(max(int(retry_after), 1))},
        )


def _correlation_id(request: Request) -> str:
    value = getattr(request.state, "correlation_id", None)
    return str(value) if value else uuid.uuid4().hex


def render_problem(request: Request, problem: MemoryProblem) -> JSONResponse:
    """Render a C-005 problem bound to this request's correlation identifier."""
    payload = DomainProblem(
        type=f"{_PROBLEM_BASE_URI}/{_SLUGS[problem.code]}",
        title=problem.title,
        status=problem.status,
        detail=problem.detail,
        instance=request.url.path,
        correlation_id=_correlation_id(request),
        code=problem.code,
    )
    return JSONResponse(
        status_code=problem.status,
        content=payload.model_dump(by_alias=True, exclude_none=True),
        media_type="application/problem+json",
        headers=problem.headers,
    )


class MemoryRetrievalRoute(APIRoute):
    """Route class that renders C-005 problems instead of the public envelope."""

    def get_route_handler(
        self,
    ) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        handler = super().get_route_handler()

        async def handle(request: Request) -> Response:
            try:
                return await handler(request)
            except MemoryProblem as problem:
                return render_problem(request, problem)
            except SQLAlchemyError:
                return render_problem(request, MemoryProblem.dependency_unavailable())
            except RequestValidationError:
                return render_problem(request, MemoryProblem.malformed_request())

        return handle
