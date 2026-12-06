"""Typed refusals and failure-code mapping for execution and undo (C-006, FEAT-006).

Every refusal an execution path produces before a provider call is a typed
RFC 9457 problem, so the caller maps it to its stated fallback without parsing
prose. A provider outcome is a typed ExecutionResult or UndoResult instead,
never a transport error (C-006).
"""

from __future__ import annotations

from app.problems import ProblemCode, ProblemError

# The failure classes C-006 declares for an execution and an undo. An adapter
# code outside its set is normalized to provider_rejected so the caller never
# receives a value the contract does not define.
EXECUTION_FAILURE_CODES = frozenset(
    {
        "declined",
        "insufficient_funds",
        "payment_method_expired",
        "authentication_abandoned",
        "authentication_expired",
        "provider_rejected",
        "provider_unavailable",
        "grant_revoked",
        "scope_missing",
        "invalid_parameters",
        "unsupported_action",
    }
)

UNDO_FAILURE_CODES = frozenset(
    {
        "not_refundable",
        "refund_rejected",
        "provider_rejected",
        "provider_unavailable",
        "grant_revoked",
        "scope_missing",
        "unsupported_action",
    }
)


class ExecutionRefusal(ProblemError):
    """A typed refusal returned before any provider call is made."""

    def __init__(
        self,
        *,
        status: int,
        code: ProblemCode,
        detail: str,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(status=status, code=code, detail=detail, headers=headers)


def not_found() -> ExecutionRefusal:
    """The grant does not exist for this owner (C-006 404)."""
    return ExecutionRefusal(
        status=404,
        code="not_found",
        detail="The connection was not found for this owner.",
    )


def grant_revoked() -> ExecutionRefusal:
    """The grant was revoked, so no provider call may happen (NFR-035)."""
    return ExecutionRefusal(
        status=409,
        code="grant_revoked",
        detail="The connection was revoked. Reconnect the account to continue.",
    )


def grant_inactive() -> ExecutionRefusal:
    """The grant is in the reconnect state (invalid_grant or provider invalidation)."""
    return ExecutionRefusal(
        status=409,
        code="connection_inactive",
        detail="The connection needs to be reconnected before it can be used.",
    )


def scope_missing(scopes: tuple[str, ...]) -> ExecutionRefusal:
    """The grant does not carry every scope the capability needs."""
    missing = ", ".join(scopes)
    return ExecutionRefusal(
        status=409,
        code="scope_missing",
        detail=f"The connection is missing the scope this action needs: {missing}.",
    )


def unsupported_capability(capability: str) -> ExecutionRefusal:
    """The adapter does not declare the capability the action requires."""
    return ExecutionRefusal(
        status=422,
        code="unsupported_action",
        detail=f"This connection cannot perform the {capability} action.",
    )


def not_refundable(detail: str) -> ExecutionRefusal:
    """The connection cannot reverse this category at its provider."""
    return ExecutionRefusal(status=409, code="not_refundable", detail=detail)


def invalid_parameters(detail: str) -> ExecutionRefusal:
    """The category and its parameters do not match the contract."""
    return ExecutionRefusal(status=422, code="invalid_parameters", detail=detail)


def not_authenticating(detail: str) -> ExecutionRefusal:
    """The payment is not waiting on a provider-hosted authentication step."""
    return ExecutionRefusal(status=409, code="not_authenticating", detail=detail)


def provider_unavailable(detail: str) -> ExecutionRefusal:
    """The provider is unreachable or unconfigured and no change was made."""
    return ExecutionRefusal(status=503, code="provider_unavailable", detail=detail)


def dependency_unavailable(detail: str) -> ExecutionRefusal:
    """The idempotency store or the token vault could not answer."""
    return ExecutionRefusal(status=503, code="dependency_unavailable", detail=detail)


def execution_in_progress() -> ExecutionRefusal:
    """A concurrent request holds the idempotency key; no second call is made.

    C-006 has no in-progress execution status, so the refusal asks the caller to
    retry shortly; that retry then replays the recorded outcome.
    """
    return ExecutionRefusal(
        status=429,
        code="rate_limited",
        detail="An execution with this idempotency key is still in progress.",
        headers={"Retry-After": "1"},
    )


def execution_failure_code(value: str | None) -> str:
    """Normalize an adapter failure code to C-006's ExecutionFailureCode."""
    if value in EXECUTION_FAILURE_CODES:
        return str(value)
    return "provider_rejected"


def undo_failure_code(value: str | None) -> str:
    """Normalize an adapter failure code to C-006's UndoFailureCode."""
    if value in UNDO_FAILURE_CODES:
        return str(value)
    return "provider_rejected"


__all__ = [
    "EXECUTION_FAILURE_CODES",
    "UNDO_FAILURE_CODES",
    "ExecutionRefusal",
    "dependency_unavailable",
    "execution_failure_code",
    "execution_in_progress",
    "grant_inactive",
    "grant_revoked",
    "invalid_parameters",
    "not_authenticating",
    "not_found",
    "not_refundable",
    "provider_unavailable",
    "scope_missing",
    "undo_failure_code",
    "unsupported_capability",
]