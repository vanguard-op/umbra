"""Redis idempotency reservations, replay, and in-progress handling (C-006)."""

from __future__ import annotations

import pytest
from conftest import FakeRedis

from app.actions.idempotency import (
    IdempotencyStore,
    IdempotencyUnavailable,
    ReservationState,
)


class UnreadableRedis(FakeRedis):
    """Redis double holding a record the connector cannot parse."""

    async def get(self, name: str) -> str | None:
        return "not-json"


class RacingRedis(FakeRedis):
    """Redis double that loses the first claim and wins the second."""

    def __init__(self) -> None:
        super().__init__()
        self._raced = False

    async def set(self, name, value, *, ex: int | None = None, nx: bool = False):
        if nx and name not in self.values and not self._raced:
            self._raced = True
            return None
        return await super().set(name, value, ex=ex, nx=nx)


class FailingRedis(FakeRedis):
    """Redis double whose reads fail after the claim."""

    def __init__(self) -> None:
        super().__init__()
        self.fail_get = False

    async def get(self, name: str) -> str | None:
        if self.fail_get:
            raise ConnectionError("redis is down")
        return await super().get(name)


async def test_reserving_a_new_key_claims_it():
    store = IdempotencyStore(FakeRedis(), ttl_seconds=60)

    reservation = await store.reserve(operation="execute", key="key-1")

    assert reservation.state is ReservationState.RESERVED
    assert reservation.outcome is None


async def test_a_recorded_outcome_replays_on_the_same_key():
    redis = FakeRedis()
    store = IdempotencyStore(redis, ttl_seconds=60)
    await store.reserve(operation="execute", key="key-1")
    await store.record(operation="execute", key="key-1", outcome={"status": "executed"})

    replay = await store.reserve(operation="execute", key="key-1")

    assert replay.state is ReservationState.REPLAYED
    assert replay.outcome == {"status": "executed"}


async def test_a_held_key_reports_in_progress():
    redis = FakeRedis()
    store = IdempotencyStore(redis, ttl_seconds=60)
    await store.reserve(operation="execute", key="key-1")

    second = await store.reserve(operation="execute", key="key-1")

    assert second.state is ReservationState.IN_PROGRESS


async def test_execute_and_undo_keys_are_namespaced():
    redis = FakeRedis()
    store = IdempotencyStore(redis, ttl_seconds=60)
    await store.reserve(operation="execute", key="shared")

    undo = await store.reserve(operation="undo", key="shared")

    assert undo.state is ReservationState.RESERVED


async def test_releasing_a_reservation_allows_a_retry():
    redis = FakeRedis()
    store = IdempotencyStore(redis, ttl_seconds=60)
    await store.reserve(operation="execute", key="key-1")
    await store.release(operation="execute", key="key-1")

    retry = await store.reserve(operation="execute", key="key-1")

    assert retry.state is ReservationState.RESERVED


async def test_an_unreadable_record_refuses_the_call():
    redis = UnreadableRedis()
    redis.values["connector:idempotency:execute:key-1"] = "not-json"
    store = IdempotencyStore(redis, ttl_seconds=60)

    with pytest.raises(IdempotencyUnavailable):
        await store.reserve(operation="execute", key="key-1")


async def test_a_redis_read_failure_refuses_the_call():
    redis = FailingRedis()
    store = IdempotencyStore(redis, ttl_seconds=60)
    await store.reserve(operation="execute", key="key-1")
    redis.fail_get = True

    with pytest.raises(IdempotencyUnavailable):
        await store.reserve(operation="execute", key="key-1")


async def test_a_claim_that_races_an_expiry_is_retried():
    store = IdempotencyStore(RacingRedis(), ttl_seconds=60)

    reservation = await store.reserve(operation="execute", key="key-1")

    assert reservation.state is ReservationState.RESERVED