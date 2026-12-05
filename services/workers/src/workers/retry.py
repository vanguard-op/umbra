"""Failure classification, backoff, and dead-letter records.

Handlers classify a failure by raising :class:`RetryableJobError` for a timeout,
a rate limit, or a 5xx and :class:`TerminalJobError` for a schema violation, an
unknown topic, or revoked consent. An uncaught exception is terminal. The
consumer applies exponential backoff with jitter up to the configured bound,
then publishes the envelope and a redacted error to the dead-letter topic; no
handler retries forever or discards a failed job.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from dataclasses import dataclass


class RetryableJobError(Exception):
    """A transient failure worth another attempt."""


class TerminalJobError(Exception):
    """A failure no retry can fix; dead-letter it now."""


@dataclass(frozen=True, slots=True)
class Failure:
    """A redacted failure record safe to put on the dead-letter topic.

    Only the exception type and a fixed reason are kept. Provider bodies, model
    output, and message content never reach this record.
    """

    error_type: str
    reason: str


def failure_from(exc: BaseException) -> Failure:
    """Reduce an exception to its class and a bounded, redacted reason."""
    if isinstance(exc, (RetryableJobError, TerminalJobError)):
        reason = str(exc).strip() or type(exc).__name__
    else:
        # An unexpected exception's message may carry a request body or a
        # provider echo, so only its type is recorded.
        reason = "unexpected failure"
    return Failure(error_type=type(exc).__name__, reason=reason[:200])


def backoff_delay(
    attempt: int,
    *,
    base_seconds: float,
    max_seconds: float,
    rng: Callable[[], float] | None = None,
) -> float:
    """Return the delay before the next attempt with jitter.

    ``attempt`` is the attempt that just failed (1-based). The delay is the
    exponential bound cut at ``max_seconds`` and scaled by a random factor in
    ``[0.5, 1.0)`` so a burst of failures does not re-enter the queue in step.
    """
    if attempt < 1:
        raise ValueError("attempt must be at least 1")
    ceiling = min(max_seconds, base_seconds * (2 ** (attempt - 1)))
    draw = (rng or random.random)()
    return max(0.0, ceiling * (0.5 + draw * 0.5))


__all__ = [
    "Failure",
    "RetryableJobError",
    "TerminalJobError",
    "backoff_delay",
    "failure_from",
]
