"""Cross-area API acceptance suite configuration.

The integration module imports the gateway package, which lives under
``services/api``. Add that directory to ``sys.path`` so ``import app`` resolves
for the whole-workspace pytest invocation as well as a scoped run.

The Phase 1 gate modules are marked ``gate`` and run only against the stack the
gate boots (``UMBRA_GATE_INTEGRATION=1``); the ordinary workspace run collects
them without a stack and skips them.
"""

from __future__ import annotations

import os
import sys
from collections.abc import AsyncIterator
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
_API_ROOT = REPO_ROOT / "services" / "api"
for _path in (str(REPO_ROOT), str(_API_ROOT)):
    if _path not in sys.path:
        sys.path.insert(0, _path)

GATE_ENABLED = os.environ.get("UMBRA_GATE_INTEGRATION") == "1"


def pytest_configure(config: pytest.Config) -> None:
    """Register the gate marker."""
    config.addinivalue_line(
        "markers",
        "gate: cross-area acceptance against the booted Compose stack "
        "(requires UMBRA_GATE_INTEGRATION=1)",
    )


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Skip gate modules when the stack is not booted for the run."""
    if GATE_ENABLED:
        return
    skip = pytest.mark.skip(
        "set UMBRA_GATE_INTEGRATION=1 with the Compose stack, the API, and both web "
        "clients running to execute the Phase 1 gate suite"
    )
    for item in items:
        if "gate" in item.keywords:
            item.add_marker(skip)


@pytest.fixture
async def gate_http() -> AsyncIterator[object]:
    """An HTTP client bound to the booted gateway."""
    if not GATE_ENABLED:  # pragma: no cover - the collection hook skips first
        pytest.skip("the gate stack is not running")
    from tests.support.gate import api_client

    client = api_client()
    try:
        yield client
    finally:
        await client.aclose()


@pytest.fixture
async def gate_redis() -> AsyncIterator[object]:
    """A Redis client over the gateway's store, with rate counters cleared."""
    if not GATE_ENABLED:  # pragma: no cover - the collection hook skips first
        pytest.skip("the gate stack is not running")
    from tests.support.gate import redis_client, reset_rate_limits

    client = redis_client()
    await reset_rate_limits(client)
    try:
        yield client
    finally:
        await client.aclose()


@pytest.fixture
async def owned_emails() -> AsyncIterator[list[str]]:
    """Collect the synthetic accounts a scenario creates and delete them after."""
    emails: list[str] = []
    try:
        yield emails
    finally:
        if emails:
            from tests.support.gate import cleanup_owners

            await cleanup_owners(emails)
