"""The per-reply memory outcome on a conversation turn (C-003 revision 4, FEAT-002).

An owner statement in the owner-shadow conversation is extracted in the same
turn that answers it, so the reply reports exactly one outcome: a proposed
memory, nothing extracted, or memory unavailable. Any other turn runs no
extraction and reports null.
"""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from shadow_runtime.app import create_app
from shadow_runtime.clients import ServiceUnavailable
from shadow_runtime.models.turns import TurnRequest
from shadow_runtime.sessions.store import turn_key

OWNER_STATEMENT = "I prefer afternoon calls from now on."


def make_request(
    *,
    capability: str = "conversation",
    sender_type: str = "human",
    memory_ids: list[str] | None = None,
    idempotency_key: str = "idem_outcome",
) -> TurnRequest:
    return TurnRequest(
        capability=capability,
        threadId="thread_1",
        triggeringMessageId="msg_1",
        senderType=sender_type,
        context={
            "memoryIds": ["mem_1"] if memory_ids is None else memory_ids,
            "policyDecisionId": "decision_1",
        },
        idempotencyKey=idempotency_key,
    )


def make_owner_thread(conversation) -> None:
    """Point the fake thread context at an owner's statement in their own thread."""
    conversation.context = conversation.context.model_copy(
        update={
            "thread": conversation.context.thread.model_copy(update={"kind": "owner_shadow"}),
            "shadowConsent": None,
            "messages": [
                conversation.context.messages[0].model_copy(update={"body": OWNER_STATEMENT})
            ],
        }
    )


def extraction(*memories: dict) -> str:
    return json.dumps({"memories": list(memories)})


def proposal(
    content: str = "Prefers afternoon calls.",
    *,
    confidence: float = 0.94,
    kind: str = "preference",
    source: str = "msg_1",
) -> dict:
    return {
        "kind": kind,
        "content": content,
        "confidence": confidence,
        "sourceMessageId": source,
    }


async def test_an_owner_statement_returns_the_proposed_memory_on_the_reply(
    pipeline, conversation, model_gateway
):
    make_owner_thread(conversation)
    model_gateway.texts["memory_extraction"] = extraction(proposal())

    result = await pipeline.run(make_request())

    assert result.resultType == "reply"
    assert result.reply is not None
    assert result.reply.memoryOutcome == "proposed"
    assert result.memoryCandidates is not None
    assert len(result.memoryCandidates) == 1
    candidate = result.memoryCandidates[0]
    assert candidate.content == "Prefers afternoon calls."
    assert candidate.sourceThreadId == "thread_1"
    assert candidate.sourceMessageId == "msg_1"
    assert model_gateway.capabilities == ["conversation", "memory_extraction"]


async def test_extraction_below_the_threshold_reports_nothing_extracted(
    pipeline, conversation, model_gateway
):
    make_owner_thread(conversation)
    model_gateway.texts["memory_extraction"] = extraction(proposal(confidence=0.49))

    result = await pipeline.run(make_request())

    assert result.reply is not None
    assert result.reply.memoryOutcome == "nothing_extracted"
    assert result.memoryCandidates == []


async def test_an_empty_extraction_reports_nothing_extracted(pipeline, conversation, model_gateway):
    make_owner_thread(conversation)
    model_gateway.texts["memory_extraction"] = extraction()

    result = await pipeline.run(make_request())

    assert result.reply is not None
    assert result.reply.memoryOutcome == "nothing_extracted"
    assert result.memoryCandidates == []


async def test_extraction_dedupes_a_statement_the_owner_already_holds(
    pipeline, conversation, model_gateway
):
    # The fake Memory Service already holds "Prefers morning meetings." active.
    make_owner_thread(conversation)
    model_gateway.texts["memory_extraction"] = extraction(proposal("Prefers morning meetings."))

    result = await pipeline.run(make_request())

    assert result.reply is not None
    assert result.reply.memoryOutcome == "nothing_extracted"
    assert result.memoryCandidates == []


async def test_a_failed_extraction_reports_nothing_extracted_and_fabricates_no_candidate(
    pipeline, conversation, model_gateway
):
    make_owner_thread(conversation)
    model_gateway.errors["memory_extraction"] = ServiceUnavailable()

    result = await pipeline.run(make_request())

    assert result.resultType == "reply"
    assert result.reply is not None
    assert result.reply.body
    assert result.reply.memoryOutcome == "nothing_extracted"
    assert result.memoryCandidates == []


async def test_malformed_extraction_output_reports_nothing_extracted(
    pipeline, conversation, model_gateway
):
    make_owner_thread(conversation)
    model_gateway.texts["memory_extraction"] = "not json"

    result = await pipeline.run(make_request())

    assert result.reply is not None
    assert result.reply.memoryOutcome == "nothing_extracted"
    assert result.memoryCandidates == []


async def test_a_degraded_memory_store_reports_limited_without_an_extraction(
    pipeline, conversation, memory, model_gateway
):
    make_owner_thread(conversation)
    memory.fail = True

    result = await pipeline.run(make_request())

    assert result.resultType == "reply"
    assert result.reply is not None
    assert result.reply.memoryOutcome == "limited"
    assert result.memoryCandidates == []
    # FEAT-002: the reply used the owner's profile only, so nothing is proposed.
    assert model_gateway.capabilities == ["conversation"]


async def test_a_vector_index_fallback_is_a_normal_reply_never_limited(
    pipeline, conversation, memory, model_gateway
):
    # The Memory Service answers a vector-index fallback with recent confirmed
    # memories, so the runtime sees an ordinary retrieval and reports normally.
    make_owner_thread(conversation)
    model_gateway.texts["memory_extraction"] = extraction(proposal())

    result = await pipeline.run(make_request(memory_ids=["mem_1"]))

    assert memory.calls == 1
    assert result.reply is not None
    assert result.reply.memoryOutcome == "proposed"
    assert result.reply.memoryOutcome != "limited"


async def test_a_shadow_to_shadow_reply_reports_no_outcome(pipeline, model_gateway):
    result = await pipeline.run(make_request())

    assert result.reply is not None
    assert result.reply.memoryOutcome is None
    assert result.memoryCandidates is None
    assert model_gateway.capabilities == ["conversation"]


@pytest.mark.parametrize("sender_type", ["shadow", "system"])
async def test_a_shadow_or_opening_turn_in_an_owner_thread_runs_no_extraction(
    pipeline, conversation, model_gateway, sender_type
):
    make_owner_thread(conversation)

    result = await pipeline.run(make_request(sender_type=sender_type))

    assert result.reply is not None
    assert result.reply.memoryOutcome is None
    assert model_gateway.capabilities == ["conversation"]


async def test_a_tone_preview_reports_no_outcome(pipeline, conversation, model_gateway):
    make_owner_thread(conversation)
    model_gateway.texts["tone"] = json.dumps({"body": "Sounds good to me.", "confidence": 0.88})

    result = await pipeline.run(make_request(capability="tone_preview"))

    assert result.reply is not None
    assert result.reply.memoryOutcome is None
    assert model_gateway.capabilities == ["tone"]


async def test_the_outcome_and_candidates_are_recorded_with_the_reply(
    pipeline, conversation, model_gateway, fake_redis
):
    make_owner_thread(conversation)
    model_gateway.texts["memory_extraction"] = extraction(proposal())
    request = make_request()

    await pipeline.run(request)

    recorded = json.loads(fake_redis.values[turn_key(request.idempotencyKey)])
    assert recorded["reply"]["memoryOutcome"] == "proposed"
    assert recorded["memoryCandidates"][0]["content"] == "Prefers afternoon calls."


async def test_a_replayed_turn_returns_the_same_outcome_without_calling_a_model_again(
    pipeline, conversation, model_gateway
):
    make_owner_thread(conversation)
    model_gateway.texts["memory_extraction"] = extraction(proposal())
    request = make_request()

    first = await pipeline.run(request)
    second = await pipeline.run(request)

    assert first.model_dump() == second.model_dump()
    assert second.reply is not None
    assert second.reply.memoryOutcome == "proposed"
    assert model_gateway.calls == 2


async def test_a_reply_that_ran_no_extraction_replays_with_a_null_outcome(pipeline, model_gateway):
    request = make_request()

    first = await pipeline.run(request)
    second = await pipeline.run(request)

    assert first.model_dump() == second.model_dump()
    assert second.reply is not None
    assert second.reply.memoryOutcome is None
    assert model_gateway.calls == 1


async def test_the_turn_route_returns_the_outcome_on_the_reply(
    settings, services, conversation, model_gateway
):
    make_owner_thread(conversation)
    model_gateway.texts["memory_extraction"] = extraction(proposal())
    payload = {
        "capability": "conversation",
        "threadId": "thread_1",
        "triggeringMessageId": "msg_1",
        "senderType": "human",
        "context": {"memoryIds": ["mem_1"]},
        "idempotencyKey": "idem_http_outcome",
    }

    with TestClient(create_app(settings, services=services)) as client:
        response = client.post("/internal/v1/turns", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["reply"]["memoryOutcome"] == "proposed"
    assert body["memoryCandidates"][0]["sourceMessageId"] == "msg_1"
