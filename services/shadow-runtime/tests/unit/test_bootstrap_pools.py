"""Process clients are sized for the declared 2x turn concurrency (NFR-001).

redis-py defaults a client pool to 100 connections. At twice the declared
thread count a slow window can leave more than 100 turns in flight, and an
exhausted pool raises inside the turn instead of answering it. These tests pin
the runtime settings that keep the shared Redis and HTTP pools large enough.
"""

from __future__ import annotations

import asyncio

import httpx

from shadow_runtime import bootstrap
from shadow_runtime.bootstrap import build_services
from shadow_runtime.config import Settings


def _build(session, monkeypatch, fake_redis):
    captured: dict[str, object] = {}
    real_http = httpx.AsyncClient

    def fake_http(*args, **kwargs):
        captured["http"] = kwargs
        return real_http(*args, **kwargs)

    def fake_from_url(url: str, **kwargs):
        captured["redis"] = kwargs
        return fake_redis

    monkeypatch.setattr(httpx, "AsyncClient", fake_http)
    monkeypatch.setattr(bootstrap.redis, "from_url", fake_from_url)
    services = asyncio.run(build_services(session))
    return captured, services


def test_shared_redis_and_http_pools_are_sized_for_2x(settings: Settings, monkeypatch, fake_redis):
    captured, services = _build(settings, monkeypatch, fake_redis)
    try:
        assert captured["redis"]["max_connections"] == settings.redis_max_connections
        limits = captured["http"]["limits"]
        assert limits.max_connections == settings.service_max_connections
        assert (
            limits.max_keepalive_connections
            == settings.service_max_keepalive_connections
        )
    finally:
        asyncio.run(services.aclose())

    # The stock redis-py default (100) is smaller than the turns a 2x window can
    # hold open, so a regression to the default fails here.
    assert settings.redis_max_connections > 100
    assert settings.service_max_connections > 100
