"""Job counters and the gauges an operator acts on.

The worker emits jobs started, succeeded, failed, retried, and dead-lettered,
the duration of each attempt, and queue and dead-letter depth. Every line is a
fixed-shape metric record with identifiers only; no message content reaches it.
"""

from __future__ import annotations

import logging

from workers.envelope import Envelope


class JobMetrics:
    """Emit the worker metrics on the structured logger."""

    def __init__(self, logger: logging.Logger | None = None) -> None:
        self._logger = logger or logging.getLogger("workers.metrics")

    def _emit(self, metric: str, value: int, envelope: Envelope, **extra: object) -> None:
        self._logger.info(
            "worker metric",
            extra={
                "metric": metric,
                "value": value,
                "jobId": envelope.job_id,
                "topic": envelope.topic,
                "attempt": envelope.attempt,
                "correlationId": envelope.correlation_id,
                **extra,
            },
        )

    def started(self, envelope: Envelope) -> None:
        self._emit("jobs_started", 1, envelope)

    def succeeded(self, envelope: Envelope, duration_ms: int) -> None:
        self._emit("jobs_succeeded", 1, envelope, durationMs=duration_ms)

    def retried(self, envelope: Envelope, delay_seconds: float) -> None:
        self._emit("jobs_retried", 1, envelope, delaySeconds=round(delay_seconds, 3))

    def failed(self, envelope: Envelope, duration_ms: int, error_type: str) -> None:
        self._emit(
            "jobs_failed",
            1,
            envelope,
            durationMs=duration_ms,
            errorType=error_type,
        )

    def dead_lettered(self, envelope: Envelope, error_type: str) -> None:
        self._emit("jobs_dead_lettered", 1, envelope, errorType=error_type)

    def queue_depth(self, topic: str, depth: int) -> None:
        self._logger.info(
            "worker metric",
            extra={"metric": "queue_depth", "value": depth, "topic": topic},
        )


__all__ = ["JobMetrics"]
