"""Typed C-004 failures rendered as RFC 9457 problem details.

Every failure carries one of the contract's failure codes and exactly one of its
declared HTTP statuses. Responses never include a stack trace, provider text, or
the rejected input value (NFR-017, NFR-018).
"""

from __future__ import annotations

import logging
import uuid
from enum import StrEnum
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from model_gateway.contract import ModelProblem

PROBLEM_BASE_URI = "https://umbra.app/problems/model-gateway"

logger = logging.getLogger("model_gateway.errors")


class FailureCode(StrEnum):
    """The failure classes C-004 declares."""

    MODEL_UNAVAILABLE = "model_unavailable"
    TIMEOUT = "timeout"
    RATE_LIMITED = "rate_limited"
    REFUSAL = "refusal"
    MALFORMED_OUTPUT = "malformed_output"
    CONFIGURATION_ERROR = "configuration_error"


class GatewayError(Exception):
    """A typed capability failure the caller maps to its stated fallback."""

    def __init__(
        self,
        *,
        status: int,
        code: FailureCode,
        detail: str,
        title: str,
        problem_slug: str,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(detail)
        self.status = status
        self.code = code
        self.detail = detail
        self.title = title
        self.problem_slug = problem_slug
        self.headers = headers

    @classmethod
    def malformed_request(cls) -> GatewayError:
        # C-004 declares a 400 response but has no distinct code for a malformed
        # request; ``refusal`` is the declared class for a request that violates
        # the contract's constraints. A change request should add the code.
        return cls(
            status=400,
            code=FailureCode.REFUSAL,
            title="Malformed Request",
            detail="The request does not match the capability contract.",
            problem_slug="malformed-request",
        )

    @classmethod
    def refusal(cls, detail: str | None = None) -> GatewayError:
        return cls(
            status=422,
            code=FailureCode.REFUSAL,
            title="Model Refusal",
            detail=detail or "The request was refused by the pinned model.",
            problem_slug="refusal",
        )

    @classmethod
    def rate_limited(cls, retry_after: int) -> GatewayError:
        return cls(
            status=429,
            code=FailureCode.RATE_LIMITED,
            title="Rate Limited",
            detail="The capability rate limit was exceeded.",
            problem_slug="rate-limited",
            headers={"Retry-After": str(max(0, retry_after))},
        )

    @classmethod
    def configuration(cls, detail: str | None = None) -> GatewayError:
        return cls(
            status=500,
            code=FailureCode.CONFIGURATION_ERROR,
            title="Configuration Error",
            detail=detail
            or "The capability pin or provider configuration is missing or inconsistent.",
            problem_slug="configuration-error",
        )

    @classmethod
    def malformed_output(cls) -> GatewayError:
        return cls(
            status=502,
            code=FailureCode.MALFORMED_OUTPUT,
            title="Malformed Model Output",
            detail=(
                "The provider returned output that does not match the capability response model."
            ),
            problem_slug="malformed-output",
        )

    @classmethod
    def unavailable(cls) -> GatewayError:
        return cls(
            status=503,
            code=FailureCode.MODEL_UNAVAILABLE,
            title="Model Unavailable",
            detail="The pinned model is unavailable.",
            problem_slug="model-unavailable",
        )

    @classmethod
    def timeout(cls) -> GatewayError:
        return cls(
            status=504,
            code=FailureCode.TIMEOUT,
            title="Model Timeout",
            detail="The provider did not answer inside the gateway timeout.",
            problem_slug="timeout",
        )


def _correlation_id(request: Request) -> str:
    value = getattr(request.state, "correlation_id", None)
    return str(value) if value else uuid.uuid4().hex


def problem_response(request: Request, error: GatewayError) -> JSONResponse:
    """Render a typed failure bound to this request's correlation identifier."""
    payload = ModelProblem(
        type=f"{PROBLEM_BASE_URI}/{error.problem_slug}",
        title=error.title,
        status=error.status,
        detail=error.detail,
        instance=request.url.path,
        correlation_id=_correlation_id(request),
        code=error.code.value,
    )
    return JSONResponse(
        status_code=error.status,
        content=payload.model_dump(by_alias=True, exclude_none=True),
        media_type="application/problem+json",
        headers=error.headers,
    )


async def _gateway_error_handler(request: Request, exc: GatewayError) -> JSONResponse:
    return problem_response(request, exc)


async def _validation_error_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    # The validation list carries the rejected input, which may be message or
    # memory content. Return the failure class only.
    return problem_response(request, GatewayError.malformed_request())


async def _unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    # C-004 has a single 500 class. Log only the exception type: the message can
    # carry provider text or input content.
    logger.error(
        "unhandled capability failure",
        extra={"errorType": type(exc).__name__},
    )
    return problem_response(request, GatewayError.configuration())


def register_exception_handlers(app: FastAPI) -> None:
    """Install the typed failure handlers on the application."""
    handlers: dict[Any, Any] = {
        GatewayError: _gateway_error_handler,
        RequestValidationError: _validation_error_handler,
        Exception: _unhandled_error_handler,
    }
    for exception_type, handler in handlers.items():
        app.add_exception_handler(exception_type, handler)
