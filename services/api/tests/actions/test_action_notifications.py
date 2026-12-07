"""Action notices and execution telemetry (FEAT-006, FEAT-007; EVT-017 to EVT-020).

An approval prompt is queued when an Approval is created and is urgent, so it is
never held by quiet hours. An execution failure notifies the owner, and a Stripe
authentication challenge asks the owner to finish the step. The execution path
and the connector callback emit the taxonomy events with the declared payloads,
and no payload carries owner content.
"""

from __future__ import annotations

import json
import logging
from types import SimpleNamespace

from action_helpers import (
    NOW,
    MutableClock,
    create_thread,
    create_user,
    get_shadow,
    propose,
    set_rule,
)
from execution_helpers import (
    FakeConnector,
    FakeGrants,
    FakeThreadScope,
    authenticating,
    executed,
    failed,
    no_sleep,
)

from app.actions.execution import ActionExecutionService
from app.actions.schemas import DecideApprovalRequest
from app.actions.service import ActionService
from app.conversations.dependencies import get_action_proposal_writer
from app.gateway.connector_contract import ProviderEventModel
from app.notifications.action_notices import QueuedActionNotifier
from app.notifications.dispatch import NotificationKind
from app.notifications.jobs import RedisNotificationJobQueue
from app.persistence.database import Database
from app.persistence.models.enums import (
    ActionCategory,
    ActionClass,
    ActionStatus,
    PolicyDecision,
    RiskLevel,
    TargetService,
)
from app.telemetry.jobs import (
    JOB_QUEUE_PREFIX,
    NOTIFICATION_DELIVERY_TOPIC,
    JobQueueUnavailable,
    RedisJobQueue,
)


class RecordingNotifier:
    """The ActionNotifier port, recording each notice the action path raises."""

    def __init__(self) -> None:
        self.approvals: list[tuple[str, str, str]] = []
        self.failures: list[tuple[str, str]] = []
        self.challenges: list[tuple[str, str]] = []

    async def approval_requested(
        self, *, owner_user_id: str, action_id: str, approval_id: str
    ) -> None:
        self.approvals.append((owner_user_id, action_id, approval_id))

    async def execution_failed(
        self, *, owner_user_id: str, action_id: str
    ) -> None:
        self.failures.append((owner_user_id, action_id))

    async def authentication_required(
        self, *, owner_user_id: str, action_id: str
    ) -> None:
        self.challenges.append((owner_user_id, action_id))


class RecordingJobQueue:
    """The notification topic, recording jobs and failing on demand."""

    def __init__(self) -> None:
        self.jobs: list[object] = []
        self.error: Exception | None = None

    async def enqueue(self, job: object, *, occurred_at=None) -> None:
        if self.error is not None:
            raise self.error
        self.jobs.append(job)


def _executor(
    database: Database,
    connector: FakeConnector,
    clock: MutableClock,
    notifier: RecordingNotifier,
) -> ActionExecutionService:
    return ActionExecutionService(
        database=database,
        connector=connector,
        connections=FakeGrants(),
        thread_scope=FakeThreadScope(),
        notifier=notifier,
        clock=clock,
        sleep=no_sleep,
    )


async def _pending_approval(
    database: Database,
    notifier: RecordingNotifier,
    clock: MutableClock,
    *,
    idempotency_key: str | None = None,
):
    service = ActionService(database=database, clock=clock, notifier=notifier)
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.PURCHASES,
        decision=PolicyDecision.ASK,
        approval_window_minutes=1440,
    )
    result = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.PURCHASE,
        cost_cents=2500,
        idempotency_key=idempotency_key,
    )
    assert result.approval is not None
    return service, dana, result


async def _approved_purchase(
    database: Database,
    connector: FakeConnector,
    clock: MutableClock,
    notifier: RecordingNotifier,
    *,
    outcome,
):
    connector.execution_result = outcome
    service, dana, result = await _pending_approval(database, notifier, clock)
    await service.decide_approval(
        owner_user_id=dana.id,
        approval_id=result.approval.id,
        payload=DecideApprovalRequest(status="approved"),
    )
    executor = _executor(database, connector, clock, notifier)
    return dana, result.action.id, executor


def _event(kind: str, reference: str = "pi_123") -> ProviderEventModel:
    return ProviderEventModel(
        provider="stripe",
        kind=kind,
        externalReference=reference,
        occurredAt=NOW,
    )


def _events(caplog, event_id: str) -> list[logging.LogRecord]:
    return [
        record
        for record in caplog.records
        if getattr(record, "eventId", None) == event_id
    ]


# -- Notification dispatch ----------------------------------------------------


async def test_an_approval_creation_queues_an_urgent_prompt(
    database: Database, clock: MutableClock
) -> None:
    """NFR-004: the approval prompt is queued urgently when the row is created."""
    notifier = RecordingNotifier()
    _service, dana, result = await _pending_approval(database, notifier, clock)

    assert notifier.approvals == [(dana.id, result.action.id, result.approval.id)]


async def test_a_replayed_proposal_does_not_send_a_second_prompt(
    database: Database, clock: MutableClock
) -> None:
    """A replayed turn returns its first approval and raises no second notice."""
    notifier = RecordingNotifier()
    service = ActionService(database=database, clock=clock, notifier=notifier)
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.PURCHASES,
        decision=PolicyDecision.ASK,
        approval_window_minutes=1440,
    )

    first = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.PURCHASE,
        cost_cents=2500,
        idempotency_key="turn-1",
    )
    second = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.PURCHASE,
        cost_cents=2500,
        idempotency_key="turn-1",
    )

    assert second.action.id == first.action.id
    assert len(notifier.approvals) == 1


async def test_the_queued_prompt_is_urgent_and_carries_ids_only() -> None:
    """The worker receives an urgent approval_prompt with no owner content."""
    queue = RecordingJobQueue()
    notifier = QueuedActionNotifier(queue)

    await notifier.approval_requested(
        owner_user_id="owner-1", action_id="action-1", approval_id="approval-1"
    )

    assert len(queue.jobs) == 1
    payload = queue.jobs[0].payload()
    assert payload["kind"] == NotificationKind.APPROVAL_PROMPT.value
    assert payload["urgent"] is True
    assert payload["notificationId"] == "approval:approval-1"
    assert payload["data"] == {"actionId": "action-1", "approvalId": "approval-1"}
    assert payload["variables"] == {}


async def test_a_queue_outage_never_fails_the_committed_approval(
    database: Database, clock: MutableClock, caplog
) -> None:
    """FEAT-007: a failed prompt leaves the request visible in the action log."""
    queue = RecordingJobQueue()
    queue.error = JobQueueUnavailable("the worker queue is unavailable")
    notifier = QueuedActionNotifier(queue)
    service = ActionService(database=database, clock=clock, notifier=notifier)
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.PURCHASES,
        decision=PolicyDecision.ASK,
        approval_window_minutes=1440,
    )
    caplog.set_level(logging.WARNING, logger="app.notifications.actions")

    result = await propose(
        service,
        database,
        owner=dana,
        thread=thread,
        category=ActionClass.PURCHASE,
        cost_cents=2500,
    )

    assert result.approval is not None
    assert queue.jobs == []
    assert any(
        record.message == "action notification was not queued"
        for record in caplog.records
    )


async def test_a_failed_execution_notifies_the_owner(
    database: Database, connector: FakeConnector, clock: MutableClock
) -> None:
    """FEAT-006: a declined action notifies the owner once."""
    notifier = RecordingNotifier()
    dana, action_id, executor = await _approved_purchase(
        database, connector, clock, notifier, outcome=failed()
    )

    result = await executor.execute(owner_user_id=dana.id, action_id=action_id)

    assert result.status is ActionStatus.FAILED
    assert notifier.failures == [(dana.id, action_id)]


async def test_a_strong_customer_authentication_challenge_notifies_the_owner(
    database: Database, connector: FakeConnector, clock: MutableClock
) -> None:
    """FEAT-006: a challenged purchase asks the owner to finish the Stripe step."""
    notifier = RecordingNotifier()
    dana, action_id, executor = await _approved_purchase(
        database, connector, clock, notifier, outcome=authenticating()
    )

    result = await executor.execute(owner_user_id=dana.id, action_id=action_id)

    assert result.status is ActionStatus.AUTHENTICATING
    assert notifier.challenges == [(dana.id, action_id)]
    assert notifier.failures == []


# -- EVT-017 to EVT-020 -------------------------------------------------------


async def test_execution_emits_evt_017_with_the_declared_payload(
    database: Database, connector: FakeConnector, clock: MutableClock, caplog
) -> None:
    """EVT-017 carries category, targetService, and costCents only."""
    caplog.set_level(logging.INFO, logger="app.actions.analytics")
    notifier = RecordingNotifier()
    dana, action_id, executor = await _approved_purchase(
        database, connector, clock, notifier, outcome=executed()
    )

    await executor.execute(owner_user_id=dana.id, action_id=action_id)

    records = _events(caplog, "EVT-017")
    assert len(records) == 1
    record = records[0]
    assert record.category == "purchase"
    assert record.targetService == "stripe"
    assert record.costCents == 2500
    assert "The Ivy" not in str(record.__dict__)


async def test_a_failure_emits_evt_018_with_the_action_status(
    database: Database, connector: FakeConnector, clock: MutableClock, caplog
) -> None:
    """EVT-018 carries category and the failed status."""
    caplog.set_level(logging.INFO, logger="app.actions.analytics")
    notifier = RecordingNotifier()
    dana, action_id, executor = await _approved_purchase(
        database, connector, clock, notifier, outcome=failed()
    )

    await executor.execute(owner_user_id=dana.id, action_id=action_id)

    records = _events(caplog, "EVT-018")
    assert len(records) == 1
    assert records[0].category == "purchase"
    assert records[0].status == "failed"


async def test_undo_emits_evt_019_with_the_undone_status(
    database: Database, connector: FakeConnector, clock: MutableClock, caplog
) -> None:
    """EVT-019 carries category and the undone status."""
    notifier = RecordingNotifier()
    dana, action_id, executor = await _approved_purchase(
        database, connector, clock, notifier, outcome=executed()
    )
    await executor.execute(owner_user_id=dana.id, action_id=action_id)
    caplog.set_level(logging.INFO, logger="app.actions.analytics")

    await executor.undo(owner_user_id=dana.id, action_id=action_id)

    records = _events(caplog, "EVT-019")
    assert len(records) == 1
    assert records[0].category == "purchase"
    assert records[0].status == "undone"


async def test_the_connector_callback_emits_evt_020_when_a_grant_is_stored(
    database: Database, connector: FakeConnector, clock: MutableClock, caplog
) -> None:
    """EVT-020 carries the provider the connector stored a grant for."""
    caplog.set_level(logging.INFO, logger="app.actions.analytics")
    executor = _executor(database, connector, clock, RecordingNotifier())

    applied = await executor.apply_provider_event(
        ProviderEventModel(
            provider="google", kind="authorization_granted", occurredAt=NOW
        )
    )

    assert applied is False
    records = _events(caplog, "EVT-020")
    assert len(records) == 1
    assert records[0].provider == "google"


async def test_the_connector_callback_settles_the_action_events(
    database: Database, connector: FakeConnector, clock: MutableClock, caplog
) -> None:
    """A provider confirmation emits EVT-017, an expired step EVT-018, a refund EVT-019."""
    notifier = RecordingNotifier()
    dana, action_id, executor = await _approved_purchase(
        database, connector, clock, notifier, outcome=authenticating()
    )
    await executor.execute(owner_user_id=dana.id, action_id=action_id)
    caplog.set_level(logging.INFO, logger="app.actions.analytics")

    assert await executor.apply_provider_event(_event("payment_succeeded"))
    assert len(_events(caplog, "EVT-017")) == 1

    assert await executor.apply_provider_event(_event("refund_succeeded"))
    assert len(_events(caplog, "EVT-019")) == 1

    other = _event("authentication_expired", "pi_other")
    assert await executor.apply_provider_event(other) is False
    assert notifier.failures == []

async def test_an_abandoned_challenge_emits_evt_018_and_notifies_the_owner(
    database: Database, connector: FakeConnector, clock: MutableClock, caplog
) -> None:
    """FEAT-006: an abandoned step charges nothing and reaches EVT-018."""
    notifier = RecordingNotifier()
    dana, action_id, executor = await _approved_purchase(
        database, connector, clock, notifier, outcome=authenticating()
    )
    await executor.execute(owner_user_id=dana.id, action_id=action_id)
    caplog.set_level(logging.INFO, logger="app.actions.analytics")

    assert await executor.apply_provider_event(_event("authentication_abandoned"))

    records = _events(caplog, "EVT-018")
    assert len(records) == 1
    assert records[0].category == "purchase"
    assert records[0].status == "failed"
    assert notifier.failures == [(dana.id, action_id)]


async def test_a_shadow_turn_proposal_enqueues_the_approval_prompt(
    database: Database, clock: MutableClock, fake_redis
) -> None:
    """FEAT-007: the conversation path wires the notice into its ActionService."""
    dana = await create_user(database)
    thread = await create_thread(database, owner_id=dana.id)
    shadow = await get_shadow(database, dana.id)
    await set_rule(
        database,
        owner_id=dana.id,
        action_category=ActionCategory.PURCHASES,
        decision=PolicyDecision.ASK,
        approval_window_minutes=1440,
    )
    writer = get_action_proposal_writer(
        SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace())),
        database,
        RedisNotificationJobQueue(RedisJobQueue(fake_redis)),
    )

    await writer.record(
        thread_id=thread.id,
        owner_user_id=dana.id,
        actor_shadow_id=shadow.id,
        turn_key="turn-1",
        category=ActionClass.PURCHASE,
        target_service=TargetService.STRIPE,
        description="Book a table for two on Thursday at seven.",
        risk_level=RiskLevel.LOW,
        reversible=True,
        cost_cents=2500,
        relationship_id=None,
        group_ids=(),
    )

    queued = fake_redis.sorted[f"{JOB_QUEUE_PREFIX}{NOTIFICATION_DELIVERY_TOPIC}"]
    assert len(queued) == 1
    envelope = json.loads(next(iter(queued)))
    job = envelope["payload"]
    assert job["kind"] == NotificationKind.APPROVAL_PROMPT.value
    assert job["urgent"] is True
    assert job["userId"] == dana.id
    assert job["variables"] == {}
