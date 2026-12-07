"""The two measured scenarios: reply generation and action execution.

NFR-001 measures the time from a message being accepted to its shadow reply being
delivered. The driver sends the declared per-thread message rate to the
provisioned threads and observes each thread until the reply appears; the
latency is the shadow message's server timestamp minus the human message's.

NFR-003 measures approval to external confirmation. The driver approves a
pre-seeded high-risk proposal, calls the execution route with a per-action
idempotency key, and waits for the action to reach ``executed`` with an external
reference; the latency is ``executedAt - decidedAt``.

Both drivers run against an absolute schedule, so a slow operation does not move
the next send. An operation that misses its deadline is a failure, and a run that
cannot issue at least 98% of the planned operations fails the issued-load check.
"""

from __future__ import annotations

import asyncio
from collections import Counter
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime

from .accounts import SyntheticAccount
from .api import LoadApi, TimedResponse
from .metrics import FailureSample, ScenarioResult, evaluate
from .profile import Workload
from .seed import SeededApproval

POLL_INTERVAL_SECONDS = 1.0
"""How often a pending reply or execution is observed; the timestamp is server-side."""

MAX_IN_FLIGHT_MESSAGES = 200
MAX_IN_FLIGHT_ACTIONS = 200
"""Default in-flight caps; the runner passes the run's configured cap."""


@dataclass(frozen=True)
class Outcome:
    """One operation's measured latency or its failure reason."""

    latency: float | None = None
    failure: str | None = None
    status: int | None = None
    detail: str | None = None

    @property
    def ok(self) -> bool:
        return self.failure is None and self.latency is not None


@dataclass
class _Tally:
    attempted: int = 0
    samples: list[float] = field(default_factory=list)
    failures: Counter[str] = field(default_factory=Counter)
    failure_samples: list[FailureSample] = field(default_factory=list)

    def record(self, outcome: Outcome) -> None:
        if outcome.ok:
            self.samples.append(max(0.0, outcome.latency or 0.0))
            return
        reason = outcome.failure or "unknown"
        self.failures[reason] += 1
        if len(self.failure_samples) < 20:
            self.failure_samples.append(
                FailureSample(
                    reason=reason,
                    status=outcome.status,
                    detail=outcome.detail,
                )
            )


def _parse_timestamp(value: object) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed


def _reason(prefix: str, response: TimedResponse) -> Outcome:
    if response.error is not None:
        return Outcome(failure=f"{prefix}_error", detail=response.error)
    return Outcome(
        failure=f"{prefix}_{response.status}",
        status=response.status,
        detail="unexpected status",
    )


async def _message_round_trip(
    api: LoadApi,
    account: SyntheticAccount,
    *,
    body: str,
    idempotency_key: str,
    deadline_seconds: float,
    poll_interval: float,
) -> Outcome:
    sent = await api.send_message(
        account.token, account.thread_id, body, idempotency_key
    )
    if not sent.ok:
        return _reason("send", sent)
    payload = sent.payload if isinstance(sent.payload, dict) else {}
    human = payload.get("message") if isinstance(payload.get("message"), dict) else {}
    human_id = human.get("id")
    accepted = _parse_timestamp(human.get("createdAt"))
    if not human_id or accepted is None:
        return Outcome(failure="send_projection")

    loop = asyncio.get_running_loop()
    deadline = loop.time() + deadline_seconds
    while loop.time() < deadline:
        listed = await api.list_messages(account.token, account.thread_id)
        if listed.ok:
            page = listed.payload if isinstance(listed.payload, dict) else {}
            items = page.get("items") if isinstance(page.get("items"), list) else []
            for item in items:
                if not isinstance(item, dict):
                    continue
                message = item.get("message")
                if not isinstance(message, dict):
                    continue
                if message.get("id") == human_id:
                    continue
                if message.get("senderType") != "shadow":
                    continue
                created = _parse_timestamp(message.get("createdAt"))
                if created is None or created < accepted:
                    continue
                if item.get("hold") is not None:
                    return Outcome(failure="reply_held")
                if not message.get("disclosureLabel"):
                    return Outcome(failure="reply_unlabeled")
                latency = (created - accepted).total_seconds()
                if latency < 0:  # pragma: no cover - guarded by the comparison
                    return Outcome(failure="clock_skew")
                return Outcome(latency=latency)
        await asyncio.sleep(poll_interval)
    return Outcome(failure="reply_timeout", detail=f">{deadline_seconds:g}s")


async def _action_round_trip(
    api: LoadApi,
    approval: SeededApproval,
    *,
    idempotency_key: str,
    deadline_seconds: float,
    poll_interval: float,
) -> Outcome:
    account = approval.account
    decision = await api.decide_approval(
        account.token, approval.approval_id, f"{idempotency_key}:decision"
    )
    if not decision.ok:
        return _reason("decision", decision)
    payload = decision.payload if isinstance(decision.payload, dict) else {}
    approval_body = (
        payload.get("approval") if isinstance(payload.get("approval"), dict) else {}
    )
    decided_at = _parse_timestamp(approval_body.get("decidedAt"))
    action = payload.get("action") if isinstance(payload.get("action"), dict) else {}
    action_id = action.get("id") or approval.action_id
    if decided_at is None:
        return Outcome(failure="decision_projection")

    execution = await api.execute_action(
        account.token, str(action_id), f"{idempotency_key}:execution"
    )
    observed = _execution_outcome(execution, decided_at)
    if observed is not None:
        return observed

    loop = asyncio.get_running_loop()
    deadline = loop.time() + deadline_seconds
    while loop.time() < deadline:
        current = await api.get_action(account.token, str(action_id))
        if current.ok:
            observed = _execution_outcome(current, decided_at)
            if observed is not None:
                return observed
        await asyncio.sleep(poll_interval)
    return Outcome(failure="execution_timeout", detail=f">{deadline_seconds:g}s")


def _execution_outcome(response: TimedResponse, decided_at: datetime) -> Outcome | None:
    """Interpret an action projection, or return ``None`` while it is pending."""
    if not response.ok:
        if response.status == 503:
            return None
        return _reason("execute", response)
    action = response.payload if isinstance(response.payload, dict) else {}
    status = action.get("status")
    if status == "failed":
        return Outcome(failure="action_failed")
    if status in {"cancelled", "denied"}:
        return Outcome(failure=f"action_{status}")
    if status != "executed":
        return None
    executed_at = _parse_timestamp(action.get("executedAt"))
    if executed_at is None:
        return Outcome(failure="executed_without_timestamp")
    if not action.get("externalReference"):
        return Outcome(failure="executed_without_reference")
    latency = (executed_at - decided_at).total_seconds()
    if latency < 0:  # pragma: no cover - server timestamps are ordered
        return Outcome(failure="clock_skew")
    return Outcome(latency=latency)


async def _drive(
    *,
    workload: Workload,
    operation: Callable[[int], Awaitable[Outcome]],
    max_in_flight: int,
    notes: dict[str, object],
) -> ScenarioResult:
    """Run ``operation`` on the workload's absolute schedule."""
    tally = _Tally()
    semaphore = asyncio.Semaphore(max_in_flight)
    loop = asyncio.get_running_loop()
    started_mono = loop.time()
    started_at = datetime.now(UTC)

    async def one(index: int) -> None:
        async with semaphore:
            tally.attempted += 1
            try:
                outcome = await operation(index)
            except Exception as exc:  # a harness fault is a failed operation
                outcome = Outcome(failure="harness_error", detail=type(exc).__name__)
            tally.record(outcome)

    async with asyncio.TaskGroup() as group:
        for index in range(workload.planned_operations):
            target = started_mono + index * workload.interval_seconds
            delay = target - loop.time()
            if delay > 0:
                await asyncio.sleep(delay)
            group.create_task(one(index))

    finished_at = datetime.now(UTC)
    notes = {
        **notes,
        "plannedOperations": workload.planned_operations,
        "issuedOperations": tally.attempted,
        "intervalSeconds": round(workload.interval_seconds, 4),
        "deadlineSeconds": workload.deadline_seconds,
        "wallSeconds": round(loop.time() - started_mono, 2),
    }
    return evaluate(
        workload=workload,
        started_at=started_at,
        finished_at=finished_at,
        attempted=tally.attempted,
        samples=tally.samples,
        failures=tally.failures,
        failure_samples=tally.failure_samples,
        notes=notes,
    )


async def run_message_scenario(
    *,
    api: LoadApi,
    accounts: Sequence[SyntheticAccount],
    workload: Workload,
    run_id: str,
    poll_interval: float = POLL_INTERVAL_SECONDS,
    max_in_flight: int = MAX_IN_FLIGHT_MESSAGES,
) -> ScenarioResult:
    """Drive NFR-001: send at the per-thread rate and observe each reply."""
    if not accounts:
        raise ValueError("NFR-001 needs at least one thread")

    async def operation(index: int) -> Outcome:
        account = accounts[index % len(accounts)]
        return await _message_round_trip(
            api,
            account,
            body=f"Load run {run_id} message {index}",
            idempotency_key=f"load:{run_id}:msg:{index}",
            deadline_seconds=workload.deadline_seconds,
            poll_interval=poll_interval,
        )

    return await _drive(
        workload=workload,
        operation=operation,
        max_in_flight=max_in_flight,
        notes={"accounts": len(accounts)},
    )


async def run_action_scenario(
    *,
    api: LoadApi,
    approvals: Sequence[SeededApproval],
    workload: Workload,
    run_id: str,
    poll_interval: float = POLL_INTERVAL_SECONDS,
    max_in_flight: int = MAX_IN_FLIGHT_ACTIONS,
) -> ScenarioResult:
    """Drive NFR-003: approve, execute, and wait for the external reference."""
    if not approvals:
        raise ValueError("NFR-003 needs at least one pending approval")

    async def operation(index: int) -> Outcome:
        return await _action_round_trip(
            api,
            approvals[index % len(approvals)],
            idempotency_key=f"load:{run_id}:act:{index}",
            deadline_seconds=workload.deadline_seconds,
            poll_interval=poll_interval,
        )

    return await _drive(
        workload=workload,
        operation=operation,
        max_in_flight=max_in_flight,
        notes={"approvals": len(approvals)},
    )


__all__ = [
    "POLL_INTERVAL_SECONDS",
    "Outcome",
    "run_action_scenario",
    "run_message_scenario",
]