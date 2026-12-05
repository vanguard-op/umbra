"""Claim, dispatch, acknowledge, and dead-letter every worker topic.

The queue is a Redis sorted set keyed by due time, so a retry is scheduled by
writing a new score instead of sleeping inside the process. One consumer loop per
topic claims due envelopes, hands each to its registered handler, and applies the
bounded retry policy: a retryable failure is re-enqueued with backoff until the
bound, then the envelope and a redacted failure are published to the dead-letter
topic. The ack is implicit in the claim: a member is removed from the queue only
after the handler's transaction commits.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, datetime

from pydantic import ValidationError
from redis.asyncio import Redis

from workers.config import Settings
from workers.dispatch import HandlerRegistry
from workers.envelope import Envelope
from workers.metrics import JobMetrics
from workers.retry import (
    RetryableJobError,
    TerminalJobError,
    backoff_delay,
    failure_from,
)

_QUEUE_PREFIX = "worker:queue:"


@dataclass(frozen=True, slots=True)
class Claimed:
    """One member taken from the queue, parsed when it is valid."""

    raw: str
    envelope: Envelope | None
    error: str | None = None


class RedisQueue:
    """Claim and publish jobs on Redis sorted sets keyed by due time."""

    def __init__(self, redis: Redis, *, clock: Callable[[], float] | None = None) -> None:
        self._redis = redis
        self._clock = clock or time.time

    @staticmethod
    def _key(topic: str) -> str:
        return f"{_QUEUE_PREFIX}{topic}"

    async def enqueue(self, topic: str, envelope: Envelope, *, delay_seconds: float = 0.0) -> None:
        """Add ``envelope`` to ``topic`` at now plus an optional delay."""
        score = self._clock() + max(0.0, delay_seconds)
        await self._redis.zadd(self._key(topic), {envelope.to_json(): score})

    async def claim_due(self, topic: str, *, limit: int) -> list[Claimed]:
        """Take up to ``limit`` due jobs, each claimed by one consumer only."""
        members = await self._redis.zrangebyscore(
            self._key(topic),
            "-inf",
            self._clock(),
            start=0,
            num=max(1, limit),
        )
        claimed: list[Claimed] = []
        for member in members:
            raw = member if isinstance(member, str) else member.decode()
            # The conditional remove is the claim: only the worker whose ZREM
            # returns 1 owns the job. A loser skips it.
            removed = await self._redis.zrem(self._key(topic), raw)
            if not removed:
                continue
            try:
                envelope = Envelope.model_validate_json(raw)
            except ValidationError as exc:
                claimed.append(
                    Claimed(raw=raw, envelope=None, error=f"invalid envelope: {exc.error_count()}")
                )
                continue
            claimed.append(Claimed(raw=raw, envelope=envelope))
        return claimed

    async def dead_letter(
        self,
        topic: str,
        envelope: Envelope | None,
        raw: str,
        failure: object,
    ) -> None:
        """Publish the job and its redacted failure to the dead-letter topic."""
        record = {
            "topic": topic,
            "deadLetteredAt": datetime.now(UTC).isoformat(),
            "failure": {
                "errorType": getattr(failure, "error_type", "Unknown"),
                "reason": getattr(failure, "reason", "unexpected failure"),
            },
        }
        if envelope is not None:
            record["envelope"] = json.loads(envelope.to_json())
        else:
            record["raw"] = raw
        await self._redis.zadd(self._key(topic), {json.dumps(record): self._clock()})

    async def depth(self, topic: str) -> int:
        """Return the number of queued members for a topic."""
        return int(await self._redis.zcard(self._key(topic)))


class Consumer:
    """The queue loop shared by every topic."""

    def __init__(
        self,
        *,
        settings: Settings,
        registry: HandlerRegistry,
        queue: RedisQueue,
        metrics: JobMetrics | None = None,
        logger: logging.Logger | None = None,
        monotonic: Callable[[], float] | None = None,
    ) -> None:
        self._settings = settings
        self._registry = registry
        self._queue = queue
        self._metrics = metrics or JobMetrics()
        self._logger = logger or logging.getLogger("workers.consumer")
        self._monotonic = monotonic or time.monotonic
        self._stopping = asyncio.Event()

    def stop(self) -> None:
        """Ask the loop to finish the in-flight job and exit."""
        self._stopping.set()

    async def process(self, envelope: Envelope) -> None:
        """Run one job and apply the retry or dead-letter policy."""
        started = self._monotonic()
        self._metrics.started(envelope)
        try:
            handler = self._registry.resolve(envelope.topic)
            await handler(envelope)
        except RetryableJobError as exc:
            await self._on_retryable(envelope, exc, started)
        except TerminalJobError as exc:
            await self._on_terminal(envelope, exc, started)
        except Exception as exc:
            await self._on_terminal(envelope, exc, started)
        else:
            duration_ms = int((self._monotonic() - started) * 1000)
            self._metrics.succeeded(envelope, duration_ms)

    async def _on_retryable(self, envelope: Envelope, exc: Exception, started: float) -> None:
        failure = failure_from(exc)
        if envelope.attempt >= self._settings.max_attempts:
            await self._dead_letter(envelope, failure)
            return
        delay = backoff_delay(
            envelope.attempt,
            base_seconds=self._settings.backoff_base_seconds,
            max_seconds=self._settings.backoff_max_seconds,
        )
        await self._queue.enqueue(envelope.topic, envelope.next_attempt(), delay_seconds=delay)
        duration_ms = int((self._monotonic() - started) * 1000)
        self._metrics.retried(envelope, delay)
        self._metrics.failed(envelope, duration_ms, failure.error_type)
        self._logger.info(
            "job retry scheduled",
            extra={
                "jobId": envelope.job_id,
                "topic": envelope.topic,
                "attempt": envelope.attempt,
                "delaySeconds": round(delay, 3),
                "errorType": failure.error_type,
                "reason": failure.reason,
            },
        )

    async def _on_terminal(self, envelope: Envelope, exc: Exception, started: float) -> None:
        failure = failure_from(exc)
        await self._dead_letter(envelope, failure)
        duration_ms = int((self._monotonic() - started) * 1000)
        self._metrics.failed(envelope, duration_ms, failure.error_type)

    async def _dead_letter(self, envelope: Envelope, failure: object) -> None:
        await self._queue.dead_letter(
            self._settings.dead_letter_topic,
            envelope,
            envelope.to_json(),
            failure,
        )
        self._metrics.dead_lettered(envelope, getattr(failure, "error_type", "Unknown"))
        self._logger.warning(
            "job dead-lettered",
            extra={
                "jobId": envelope.job_id,
                "topic": envelope.topic,
                "attempt": envelope.attempt,
                "correlationId": envelope.correlation_id,
                "errorType": getattr(failure, "error_type", "Unknown"),
                "reason": getattr(failure, "reason", "unexpected failure"),
            },
        )

    async def drain_once(self, topics: Iterable[str] | None = None) -> int:
        """Process every currently due job and return the count handled."""
        handled = 0
        for topic in topics or self._settings.queues:
            self._registry.validate([topic])
            for claimed in await self._queue.claim_due(
                topic, limit=self._settings.batch_size
            ):
                if claimed.envelope is None:
                    failure = TerminalJobError(claimed.error or "invalid envelope")
                    await self._queue.dead_letter(
                        self._settings.dead_letter_topic,
                        None,
                        claimed.raw,
                        failure_from(failure),
                    )
                    self._logger.warning(
                        "invalid envelope dead-lettered",
                        extra={"topic": topic, "reason": failure_from(failure).reason},
                    )
                    continue
                await self.process(claimed.envelope)
                handled += 1
        return handled

    async def run(self, topics: Iterable[str] | None = None) -> None:
        """Drain the topics until :meth:`stop` is called."""
        configured = list(topics or self._settings.queues)
        while not self._stopping.is_set():
            handled = await self.drain_once(configured)
            if handled == 0:
                try:
                    await asyncio.wait_for(
                        self._stopping.wait(),
                        timeout=self._settings.poll_interval_seconds,
                    )
                except TimeoutError:
                    continue


__all__ = ["Claimed", "Consumer", "RedisQueue"]
