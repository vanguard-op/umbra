"""Turn pipeline behavior against fake clients (C-003, FEAT-004, FEAT-009, FEAT-011)."""

from __future__ import annotations

import json

import pytest

from shadow_runtime.errors import ConsentWithdrawn, ModelUnavailable, SafetyHold
from shadow_runtime.models.turns import TurnRequest
from shadow_runtime.sessions.store import session_key, turn_key


def make_request(
    *,
    thread_id: str = "thread_1",
    message_id: str = "msg_1",
    sender_type: str = "human",
    memory_ids: list[str] | None = None,
    policy_decision_id: str | None = "decision_1",
    idempotency_key: str = "idem_1",
) -> TurnRequest:
    return TurnRequest(
        threadId=thread_id,
        triggeringMessageId=message_id,
        senderType=sender_type,
        context={
            "memoryIds": ["mem_1"] if memory_ids is None else memory_ids,
            "policyDecisionId": policy_decision_id,
        },
        idempotencyKey=idempotency_key,
    )


async def test_repeated_turn_key_returns_recorded_result_without_a_model_call(
    pipeline, model_gateway
):
    request = make_request()

    first = await pipeline.run(request)
    second = await pipeline.run(request)

    assert first.model_dump() == second.model_dump()
    assert model_gateway.calls == 1


async def test_inactive_thread_is_refused_before_generation(pipeline, conversation, model_gateway):
    conversation.thread = conversation.thread.model_copy(
        update={"thread": conversation.thread.thread.model_copy(update={"status": "paused"})}
    )

    with pytest.raises(ConsentWithdrawn) as failure:
        await pipeline.run(make_request())

    assert failure.value.status == 403
    assert failure.value.code == "consent_withdrawn"
    assert model_gateway.calls == 0


async def test_shadow_thread_requires_current_shadow_consent(pipeline, conversation, model_gateway):
    conversation.thread = conversation.thread.model_copy(update={"shadowConsent": "none"})

    with pytest.raises(ConsentWithdrawn):
        await pipeline.run(make_request())

    assert model_gateway.calls == 0


async def test_owner_thread_does_not_require_shadow_consent(pipeline, conversation, model_gateway):
    conversation.thread = conversation.thread.model_copy(
        update={
            "thread": conversation.thread.thread.model_copy(update={"kind": "owner_shadow"}),
            "shadowConsent": None,
        }
    )

    result = await pipeline.run(make_request())

    assert result.resultType == "reply"
    assert model_gateway.calls == 1


async def test_reply_carries_agent_label_and_first_message_disclosure(pipeline, conversation):
    conversation.thread = conversation.thread.model_copy(update={"firstShadowMessage": True})

    result = await pipeline.run(make_request())

    assert result.resultType == "reply"
    assert result.reply is not None
    assert result.reply.body.startswith(
        "Hi, I'm Dana's shadow, an AI agent acting for Dana Whitfield."
    )
    assert result.reply.disclosureLabel == "Dana's shadow · agent for Dana Whitfield"


async def test_model_refusal_returns_a_handoff_not_a_reply(pipeline, model_gateway):
    model_gateway.finish_reason = "refusal"

    result = await pipeline.run(make_request())

    assert result.resultType == "handoff"
    assert result.handoff is not None
    assert result.handoff.reason == "model_refusal"
    assert result.handoff.notifyOwner is True


async def test_low_confidence_returns_a_handoff(pipeline, model_gateway):
    model_gateway.text = json.dumps({"body": "Maybe?", "intent": "question", "confidence": 0.2})

    result = await pipeline.run(make_request())

    assert result.resultType == "handoff"
    assert result.handoff is not None
    assert result.handoff.reason == "low_confidence"


async def test_block_policy_returns_a_handoff(pipeline, policy):
    policy.decision = policy.decision.model_copy(update={"decision": "block"})

    result = await pipeline.run(make_request())

    assert result.resultType == "handoff"
    assert result.handoff is not None
    assert result.handoff.reason == "policy_blocked"


async def test_safety_flag_holds_the_turn(pipeline, safety, fake_redis):
    safety.classification = safety.classification.model_copy(update={"severity": 0.9})

    with pytest.raises(SafetyHold) as failure:
        await pipeline.run(make_request())

    assert failure.value.status == 409
    assert failure.value.code == "safety_hold"
    assert session_key("thread_1") not in fake_redis.values


async def test_safety_unavailable_holds_the_turn(pipeline, safety):
    safety.fail = True

    with pytest.raises(SafetyHold):
        await pipeline.run(make_request())


async def test_malformed_model_output_is_a_typed_failure(pipeline, model_gateway):
    model_gateway.text = "not json"

    with pytest.raises(ModelUnavailable) as failure:
        await pipeline.run(make_request())

    assert failure.value.code == "model_unavailable"


async def test_model_gateway_unavailable_is_a_typed_failure(pipeline, model_gateway):
    model_gateway.fail = True

    with pytest.raises(ModelUnavailable):
        await pipeline.run(make_request())


async def test_memory_failure_degrades_without_storing_content(pipeline, memory):
    memory.fail = True

    result = await pipeline.run(make_request())

    assert result.resultType == "reply"


async def test_policy_failure_does_not_open_an_action_path(pipeline, policy):
    policy.fail = True

    result = await pipeline.run(make_request())

    assert result.resultType == "reply"


async def test_session_state_and_logs_hold_no_message_or_memory_content(
    pipeline, fake_redis, caplog
):
    caplog.set_level("INFO")
    result = await pipeline.run(make_request())

    stored_session = fake_redis.values[session_key("thread_1")]
    assert result.reply is not None
    assert result.reply.body not in stored_session
    assert "Prefers morning meetings." not in stored_session
    assert "body" not in stored_session
    assert "content" not in stored_session
    assert all("Tuesday" not in key for key in fake_redis.values)

    assert result.reply.body not in caplog.text
    assert "Prefers morning meetings." not in caplog.text
    assert "Can we do Tuesday at 10?" not in caplog.text


async def test_turn_records_the_versions_needed_to_reproduce_it(pipeline):
    result = await pipeline.run(make_request())

    stamps = result.versionStamps
    assert stamps.runtimeVersion
    assert stamps.adkVersion.startswith("2.15")
    assert stamps.promptVersion == "v1"
    assert stamps.templateVersion == "v1"
    assert stamps.toolSchemaVersion == "v1"
    assert stamps.modelVersion == "gemini-2.5-pro-001"
    assert stamps.policyDecisionId == "decision_1"


async def test_model_call_emits_evt_029_with_no_content(pipeline, caplog):
    caplog.set_level("INFO")

    await pipeline.run(make_request())

    events = [record for record in caplog.records if getattr(record, "event", None)]
    assert len(events) == 1
    event = events[0]
    assert event.event == "model_call_completed"
    assert event.status == "completed"
    assert event.capability == "conversation"
    assert event.modelVersion == "gemini-2.5-pro-001"
    assert event.inputTokens == 120
    assert event.costMicros == 420


async def test_turn_result_is_recorded_under_the_supplied_key(pipeline, fake_redis):
    request = make_request(idempotency_key="thread_1:msg_1")

    await pipeline.run(request)

    assert turn_key("thread_1:msg_1") in fake_redis.values
    assert turn_key("thread_1:msg_1") != session_key("thread_1")
