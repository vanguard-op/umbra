"""Unit tests for the staging load harness's own arithmetic and accounting.

These tests do not contact a stack. They pin the profile arithmetic, the
percentile and error-budget accounting, the production guard, the report's
required fields, and the two scenario drivers against a fake product boundary.
"""

from __future__ import annotations

import asyncio
from collections import Counter
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from tests.performance.load_harness.accounts import (
    SyntheticAccount,
    assert_non_production,
    assert_synthetic_email,
    synthetic_email,
)
from tests.performance.load_harness.api import TimedResponse
from tests.performance.load_harness.config import DEFAULT_MAX_IN_FLIGHT, HarnessConfig
from tests.performance.load_harness.metrics import ScenarioResult
from tests.performance.load_harness.profile import NFR_001, NFR_003
from tests.performance.load_harness.report import Environment, LoadReport
from tests.performance.load_harness.scenarios import (
    run_action_scenario,
    run_message_scenario,
)
from tests.performance.load_harness.seed import SeededApproval

START = datetime(2026, 12, 6, 12, 0, tzinfo=UTC)


def _iso(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


def _account(index: int = 0) -> SyntheticAccount:
    return SyntheticAccount(
        index=index,
        user_id=f"user-{index}",
        shadow_id=f"shadow-{index}",
        thread_id=f"thread-{index}",
        email=synthetic_email("test-run", index),
        token="secret-token",
        token_expires_at=START + timedelta(minutes=30),
    )


def _approval(index: int = 0) -> SeededApproval:
    return SeededApproval(
        approval_id=f"approval-{index}",
        action_id=f"action-{index}",
        account=_account(index),
    )


def _result(
    samples: list[float],
    failures: Counter[str] | None = None,
    attempted: int | None = None,
) -> ScenarioResult:
    workload = NFR_001.workload(scale=1, duration_seconds=60)
    return ScenarioResult(
        workload=workload,
        started_at=START,
        finished_at=START + timedelta(seconds=60),
        attempted=workload.planned_operations if attempted is None else attempted,
        samples=samples,
        failures=failures or Counter(),
    )


def test_nfr001_profile_doubles_concurrency_not_the_per_thread_rate() -> None:
    workload = NFR_001.workload(scale=2, duration_seconds=600)

    assert workload.concurrency == 10_000
    assert workload.operations_per_second == pytest.approx(27.777, rel=1e-3)
    assert workload.operations_per_hour == pytest.approx(100_000, rel=1e-3)
    assert workload.planned_operations == 16_667
    assert workload.interval_seconds == pytest.approx(0.036, rel=1e-3)
    assert workload.deadline_seconds == 24.0


def test_nfr003_profile_doubles_the_declared_action_rate() -> None:
    workload = NFR_003.workload(scale=2, duration_seconds=600)

    assert workload.operations_per_minute == pytest.approx(1_000, rel=1e-6)
    assert workload.operations_per_second == pytest.approx(16.667, rel=1e-3)
    assert workload.planned_operations == 10_000
    assert workload.interval_seconds == pytest.approx(0.06, rel=1e-3)
    assert workload.deadline_seconds == 40.0


def test_nearest_rank_percentiles() -> None:
    result = _result([float(value) for value in range(1, 101)])

    assert result.percentile(0.50) == 50.0
    assert result.percentile(0.95) == 95.0
    assert result.percentile(0.99) == 99.0


def test_budget_passes_inside_every_target() -> None:
    result = _result([1.0, 2.0, 3.0, 4.0], Counter())

    assert result.passed
    assert all(check.passed for check in result.checks())


def test_budget_fails_a_p95_over_target() -> None:
    result = _result([1.0, 2.0, 6.5])
    checks = {check.metric: check for check in result.checks()}

    assert not result.passed
    assert not checks["nfr001 p95"].passed


def test_budget_fails_an_error_rate_over_the_availability_target() -> None:
    result = _result([1.0] * 90, Counter({"reply_timeout": 10}), attempted=90)
    checks = {check.metric: check for check in result.checks()}

    assert result.error_rate == pytest.approx(0.10)
    assert not checks["nfr001 error rate"].passed
    assert result.failed == 10


def test_shortfall_marks_the_run_underloaded() -> None:
    planned = NFR_001.workload(scale=1, duration_seconds=60).planned_operations
    result = _result([1.0] * 10, attempted=max(0, planned // 2))
    checks = {check.metric: check for check in result.checks()}

    assert not checks["nfr001 issued load"].passed
    assert not result.passed


def test_environment_guard_refuses_production() -> None:
    with pytest.raises(ValueError):
        assert_non_production(
            environment="production", base_url="https://api.staging.umbra.test"
        )
    with pytest.raises(ValueError):
        assert_non_production(
            environment="staging", base_url="https://api.prod.umbra.test"
        )
    with pytest.raises(ValueError):
        assert_non_production(
            environment="staging", base_url="https://umbra.app"
        )
    assert_non_production(
        environment="staging", base_url="https://api.staging.umbra.test"
    )


def test_synthetic_addresses_are_confined_to_the_load_domain() -> None:
    email = synthetic_email("run-20261206", 7)
    assert email.endswith("@load.umbra.test")
    assert_synthetic_email(email)
    with pytest.raises(ValueError):
        assert_synthetic_email("real.person@example.com")


def test_config_refuses_fewer_accounts_than_nfr001_threads() -> None:
    config = HarnessConfig(
        base_url="https://api.staging.umbra.test",
        environment="staging",
        scale=2,
        duration_seconds=600,
        scenarios=(NFR_001,),
        accounts=100,
    )

    with pytest.raises(ValueError, match="smaller than the NFR-001 thread count"):
        config.validate(require_secrets=False)


def test_config_refuses_a_production_target() -> None:
    config = HarnessConfig(
        base_url="https://api.prod.umbra.test",
        environment="staging",
        scale=2,
        duration_seconds=600,
        scenarios=(NFR_001,),
        accounts=10_000,
    )

    with pytest.raises(ValueError, match="production"):
        config.validate(require_secrets=False)


def test_config_plan_needs_no_secrets() -> None:
    config = HarnessConfig(
        base_url="https://api.staging.umbra.test",
        environment="staging",
        scale=2,
        duration_seconds=600,
        scenarios=(NFR_001, NFR_003),
        accounts=10_000,
        connection_provider="google",
        connection_scopes="calendar",
    )

    config.validate(require_secrets=False)
    plan = config.describe()
    assert plan["scale"] == 2
    assert plan["accounts"] == 10_000
    assert len(plan["scenarios"]) == 2
    assert plan["maxInFlight"] == DEFAULT_MAX_IN_FLIGHT


def test_config_refuses_an_empty_in_flight_cap() -> None:
    config = HarnessConfig(
        base_url="https://api.staging.umbra.test",
        environment="staging",
        scale=2,
        duration_seconds=600,
        scenarios=(NFR_001,),
        accounts=10_000,
        max_in_flight=0,
    )

    with pytest.raises(ValueError, match="in-flight cap"):
        config.validate(require_secrets=False)


def test_report_carries_metrics_sample_failures_and_environment(tmp_path: Path) -> None:
    result = _result([1.0, 2.0, 3.0], Counter({"reply_held": 1}), attempted=4)
    report = LoadReport(
        run_id="run-20261206",
        environment=Environment(
            label="staging",
            base_url="https://api.staging.umbra.test",
            build_version="0.1.0",
            git_sha="abc123",
            account_source="synthetic-seed",
            accounts=10_000,
            poll_interval_seconds=1.0,
            started_at=START,
            finished_at=START + timedelta(minutes=10),
            scale=2,
            duration_seconds=600,
        ),
        results=[result],
    )

    markdown = report.as_markdown()
    assert "staging" in markdown
    assert "0.1.0" in markdown
    assert "reply_held" in markdown
    assert "10,000" in markdown
    assert "secret-token" not in markdown
    assert "postgresql" not in markdown

    json_path, markdown_path = report.write(tmp_path)
    assert json_path.exists() and markdown_path.exists()
    assert json_path.stat().st_mode & 0o077 == 0
    payload = json_path.read_text(encoding="utf-8")
    assert "sampleSize" in payload
    assert "failureSamples" in payload
    assert "baseUrl" in payload


class _FakeApi:
    """A product boundary double that returns scripted entity timestamps."""

    def __init__(
        self,
        *,
        reply_after: float | None = 2.0,
        execute_after: float | None = 3.0,
        failed: bool = False,
        queued_first: bool = False,
    ) -> None:
        self._reply_after = reply_after
        self._execute_after = execute_after
        self._failed = failed
        self._queued_first = queued_first
        self._queued = False
        self._sent = 0

    async def get_health(self) -> TimedResponse:
        return TimedResponse(200, {"status": "ok", "database": "reachable", "version": "test"}, 0.0)

    async def get_connections(self, token: str) -> TimedResponse:
        return TimedResponse(200, {"items": [{"provider": "google", "status": "active"}]}, 0.0)

    async def send_message(
        self, token: str, thread_id: str, body: str, idempotency_key: str
    ) -> TimedResponse:
        self._sent += 1
        return TimedResponse(
            201,
            {"message": {"id": "human", "createdAt": _iso(START)}},
            0.01,
        )

    async def list_messages(self, token: str, thread_id: str, *, limit: int = 10) -> TimedResponse:
        if self._reply_after is None:
            return TimedResponse(200, {"items": []}, 0.01)
        return TimedResponse(
            200,
            {
                "items": [
                    {
                        "message": {
                            "id": "shadow",
                            "senderType": "shadow",
                            "createdAt": _iso(START + timedelta(seconds=self._reply_after)),
                            "disclosureLabel": "AI",
                        },
                        "hold": None,
                    }
                ]
            },
            0.01,
        )

    async def decide_approval(
        self, token: str, approval_id: str, idempotency_key: str
    ) -> TimedResponse:
        return TimedResponse(
            200,
            {
                "approval": {"decidedAt": _iso(START)},
                "action": {"id": "action-0"},
            },
            0.01,
        )

    async def execute_action(
        self, token: str, action_id: str, idempotency_key: str
    ) -> TimedResponse:
        if self._queued_first and not self._queued:
            self._queued = True
            return TimedResponse(503, {"detail": "queued"}, 0.01)
        if self._execute_after is None:
            return TimedResponse(503, {"detail": "queued"}, 0.01)
        if self._failed:
            return TimedResponse(
                200,
                {"id": action_id, "status": "failed", "executedAt": None},
                0.01,
            )
        return TimedResponse(
            200,
            {
                "id": action_id,
                "status": "executed",
                "executedAt": _iso(START + timedelta(seconds=self._execute_after)),
                "externalReference": "provider-ref",
            },
            0.01,
        )

    async def get_action(self, token: str, action_id: str) -> TimedResponse:
        return TimedResponse(
            200,
            {
                "id": action_id,
                "status": "executed",
                "executedAt": _iso(START + timedelta(seconds=self._execute_after or 0)),
                "externalReference": "provider-ref",
            },
            0.01,
        )

    async def aclose(self) -> None:
        return None


def test_message_scenario_measures_from_product_timestamps() -> None:
    workload = NFR_001.workload(scale=1, duration_seconds=0.1)
    result = asyncio.run(
        run_message_scenario(
            api=_FakeApi(reply_after=2.0),  # type: ignore[arg-type]
            accounts=[_account()],
            workload=workload,
            run_id="test-run",
            poll_interval=0.001,
        )
    )

    assert result.sample_size == workload.planned_operations
    assert result.samples[0] == pytest.approx(2.0)
    assert result.failed == 0


def test_message_scenario_counts_a_missing_reply() -> None:
    workload = replace(
        NFR_001.workload(scale=1, duration_seconds=0.01),
        deadline_seconds=0.05,
    )
    result = asyncio.run(
        run_message_scenario(
            api=_FakeApi(reply_after=None),  # type: ignore[arg-type]
            accounts=[_account()],
            workload=workload,
            run_id="test-run",
            poll_interval=0.001,
        )
    )

    assert result.failures["reply_timeout"] >= 1
    assert not result.passed


def test_action_scenario_measures_decision_to_confirmation() -> None:
    workload = NFR_003.workload(scale=1, duration_seconds=0.1)
    result = asyncio.run(
        run_action_scenario(
            api=_FakeApi(execute_after=3.0),  # type: ignore[arg-type]
            approvals=[_approval()],
            workload=workload,
            run_id="test-run",
            poll_interval=0.001,
        )
    )

    assert result.sample_size == workload.planned_operations
    assert result.samples[0] == pytest.approx(3.0)
    assert result.failed == 0


def test_action_scenario_polls_a_queued_execution_to_confirmation() -> None:
    workload = NFR_003.workload(scale=1, duration_seconds=0.1)
    result = asyncio.run(
        run_action_scenario(
            api=_FakeApi(execute_after=3.0, queued_first=True),  # type: ignore[arg-type]
            approvals=[_approval()],
            workload=workload,
            run_id="test-run",
            poll_interval=0.001,
        )
    )

    assert result.sample_size == workload.planned_operations
    assert result.samples[0] == pytest.approx(3.0)
    assert result.failed == 0


def test_action_scenario_counts_a_failed_execution() -> None:
    workload = NFR_003.workload(scale=1, duration_seconds=0.01)
    result = asyncio.run(
        run_action_scenario(
            api=_FakeApi(failed=True),  # type: ignore[arg-type]
            approvals=[_approval()],
            workload=workload,
            run_id="test-run",
            poll_interval=0.001,
        )
    )

    assert result.failures["action_failed"] >= 1
    assert not result.passed

class _SlotTrackingApi(_FakeApi):
    """A boundary double that records how many operations overlap."""

    def __init__(self) -> None:
        super().__init__(reply_after=0.0)
        self.open = 0
        self.peak = 0

    async def send_message(
        self, token: str, thread_id: str, body: str, idempotency_key: str
    ) -> TimedResponse:
        self.open += 1
        self.peak = max(self.peak, self.open)
        try:
            await asyncio.sleep(0.01)
            return await super().send_message(token, thread_id, body, idempotency_key)
        finally:
            self.open -= 1


def test_message_scenario_honours_the_configured_in_flight_cap() -> None:
    workload = replace(
        NFR_001.workload(scale=1, duration_seconds=0.05),
        planned_operations=20,
        interval_seconds=0.002,
    )
    api = _SlotTrackingApi()
    result = asyncio.run(
        run_message_scenario(
            api=api,  # type: ignore[arg-type]
            accounts=[_account()],
            workload=workload,
            run_id="test-run",
            poll_interval=0.001,
            max_in_flight=3,
        )
    )

    assert result.sample_size == 20
    assert 1 <= api.peak <= 3
