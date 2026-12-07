"""Resolved configuration for one load run.

Every input has an environment-variable form so the staging workflow can pass
secrets without writing them into a command line that a log records. The
database and Redis URLs and the vault reference are marked ``repr=False`` and
are never included in the report. The run refuses ``production`` and any
production-looking target host before it seeds a row.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .accounts import assert_non_production, validate_run_id
from .profile import SUPPORTED_SCALE, ScenarioProfile, Workload
from .seed import SESSION_TTL_SECONDS

ACTION_ACCOUNT_TARGET = 100
"""Enough owners to stay under the 30/min approval-write limit at 2x load."""

DEFAULT_MAX_IN_FLIGHT = 200
"""Operations the driver keeps open at once, one per client connection.

The schedule is open-loop: an operation is due at an absolute time whatever the
server does. A high cap lets a slow window pile hundreds of timed-out turns into
the next second, which turns a brief stall into a connection storm the declared
concurrency never offered. The cap is the driver's own resource, not a rate
limit; a run that cannot issue the declared schedule still fails the issued-load
check. 200 covers the concurrency the NFR-001 p99 budget implies at 2x
(27.8 turns/s x 12s = 333) without holding more connections than the client
opens by default.
"""


@dataclass(frozen=True)
class HarnessConfig:
    """One run's resolved inputs."""

    base_url: str
    environment: str
    scale: int
    duration_seconds: float
    scenarios: tuple[ScenarioProfile, ...]
    database_url: str | None = field(default=None, repr=False)
    redis_url: str | None = field(default=None, repr=False)
    connection_provider: str | None = None
    connection_scopes: str = ""
    connection_token_ref: str | None = field(default=None, repr=False)
    report_dir: Path = Path("/tmp/opencode/umbra-load")
    run_id: str = "load-run"
    poll_interval_seconds: float = 1.0
    accounts: int | None = None
    action_parameters: dict[str, Any] | None = None
    max_in_flight: int = DEFAULT_MAX_IN_FLIGHT

    @property
    def require_nfr001(self) -> bool:
        return any(profile.key == "nfr001" for profile in self.scenarios)

    @property
    def require_nfr003(self) -> bool:
        return any(profile.key == "nfr003" for profile in self.scenarios)

    @property
    def account_count(self) -> int:
        """The synthetic owner count this run needs."""
        if self.accounts is not None:
            return self.accounts
        if self.require_nfr001:
            nfr001 = next(p for p in self.scenarios if p.key == "nfr001")
            assert nfr001.threads is not None
            return nfr001.threads * self.scale
        return ACTION_ACCOUNT_TARGET

    def workloads(self) -> tuple[Workload, ...]:
        return tuple(
            profile.workload(scale=self.scale, duration_seconds=self.duration_seconds)
            for profile in self.scenarios
        )

    def validate(self, *, require_secrets: bool = True) -> None:
        """Refuse every input that could target production or skip seeding."""
        validate_run_id(self.run_id)
        assert_non_production(environment=self.environment, base_url=self.base_url)
        if self.scale < 1:
            raise ValueError("scale must be at least 1")
        if self.duration_seconds <= 0:
            raise ValueError("duration must be positive")
        if self.poll_interval_seconds <= 0:
            raise ValueError("poll interval must be positive")
        if self.max_in_flight < 1:
            raise ValueError("the in-flight cap must be at least one operation")
        if self.duration_seconds + 180 > SESSION_TTL_SECONDS:
            raise ValueError(
                "one measured window must fit inside the access-token lifetime; "
                f"use at most {SESSION_TTL_SECONDS - 180} seconds"
            )
        if self.require_nfr003 and self.connection_provider not in {
            "google",
            "microsoft",
        }:
            raise ValueError(
                "NFR-003 needs a google or microsoft calendar connection provider"
            )
        if self.require_nfr003 and self.connection_token_ref and not self.connection_scopes:
            raise ValueError(
                "a seeded connection needs the granted scope string the provider uses"
            )
        if require_secrets and not self.database_url:
            raise ValueError(
                "the harness seeds a synthetic dataset; set UMBRA_LOAD_DATABASE_URL"
            )
        if require_secrets and not self.redis_url:
            raise ValueError(
                "the harness issues synthetic sessions; set UMBRA_LOAD_REDIS_URL"
            )
        # The target guard applies to the data stores too: a staging label with a
        # production endpoint in the secret must not seed live stores.
        if require_secrets and self.database_url:
            assert_non_production(
                environment=self.environment, base_url=self.database_url
            )
        if require_secrets and self.redis_url:
            assert_non_production(environment=self.environment, base_url=self.redis_url)
        if self.require_nfr001 and self.account_count < self._nfr001_threads():
            raise ValueError(
                "the account count is smaller than the NFR-001 thread count "
                f"({self.account_count} < {self._nfr001_threads()}); each owner has "
                "one open owner-shadow thread"
            )
        if self.account_count < 1:
            raise ValueError("the run needs at least one synthetic account")

    def _nfr001_threads(self) -> int:
        profile = next((p for p in self.scenarios if p.key == "nfr001"), None)
        if profile is None or profile.threads is None:
            return 0
        return profile.threads * self.scale

    def describe(self) -> dict[str, object]:
        """The non-secret plan a ``--dry-run`` prints."""
        return {
            "runId": self.run_id,
            "environment": self.environment,
            "baseUrl": self.base_url,
            "scale": self.scale,
            "supportedScale": SUPPORTED_SCALE,
            "durationSeconds": self.duration_seconds,
            "accounts": self.account_count,
            "pollIntervalSeconds": self.poll_interval_seconds,
            "maxInFlight": self.max_in_flight,
            "scenarios": [
                {
                    "key": workload.profile.key,
                    "nfrs": list(workload.profile.nfrs),
                    "concurrency": workload.concurrency,
                    "concurrencyUnit": workload.concurrency_unit,
                    "operationsPerSecond": round(workload.operations_per_second, 3),
                    "plannedOperations": workload.planned_operations,
                    "budget": {
                        "p50": workload.profile.budget.p50,
                        "p95": workload.profile.budget.p95,
                        "p99": workload.profile.budget.p99,
                        "errorRate": workload.profile.budget.error_rate,
                    },
                }
                for workload in self.workloads()
            ],
        }


def load_action_parameters(value: str | None) -> dict[str, Any] | None:
    """Read an optional JSON object for the C-003 action parameters.

    The staging operator supplies the shape the phase's schema settles; the
    harness never hard-codes a parameter schema the specification owns.
    """
    if not value:
        return None
    text = value
    candidate = Path(value)
    if candidate.is_file():
        text = candidate.read_text(encoding="utf-8")
    parsed = json.loads(text)
    if not isinstance(parsed, dict):
        raise ValueError("action parameters must be a JSON object")
    return parsed


def env(name: str) -> str | None:
    value = os.environ.get(name)
    return value.strip() if value is not None and value.strip() else None


__all__ = [
    "ACTION_ACCOUNT_TARGET",
    "HarnessConfig",
    "env",
    "load_action_parameters",
]