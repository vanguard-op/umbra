"""ADK agent, runner, and Redis session behavior (C-003, C-004, NFR-010)."""

from __future__ import annotations

import json

from google.adk.agents import LlmAgent
from google.adk.events import Event
from google.genai import types

from shadow_runtime.agents import (
    AGENT_NAME_BY_CAPABILITY,
    ModelGatewayLlm,
    RedisAgentSessionService,
    build_agent,
)
from shadow_runtime.config import RuntimeCapability
from shadow_runtime.models.turns import TurnRequest
from shadow_runtime.telemetry.events import Telemetry
from shadow_runtime.turns.pipeline import TurnPipeline


def make_request(
    *,
    capability: str = "conversation",
    idempotency_key: str = "idem_agent_1",
) -> TurnRequest:
    return TurnRequest(
        capability=capability,
        threadId="thread_1",
        triggeringMessageId="msg_1",
        senderType="human",
        context={"memoryIds": ["mem_1"], "policyDecisionId": "decision_1"},
        idempotencyKey=idempotency_key,
    )


def test_every_capability_has_one_named_adk_agent(settings, model_gateway):
    assert set(AGENT_NAME_BY_CAPABILITY) == set(RuntimeCapability)

    for capability in RuntimeCapability:
        pin = settings.capability_pins.for_capability(capability)
        model = ModelGatewayLlm(
            model=pin.model_version,
            capability=capability,
            pin=pin,
            settings=settings,
            gateway=model_gateway,
            telemetry=Telemetry(),
        )
        agent = build_agent(
            capability=capability,
            model=model,
            instruction="active prompt",
            contents=[],
            pin=pin,
            settings=settings,
        )

        assert isinstance(agent, LlmAgent)
        assert agent.name == AGENT_NAME_BY_CAPABILITY[capability]


async def test_each_capability_turn_is_built_by_its_adk_agent(
    pipeline: TurnPipeline, model_gateway, monkeypatch
):
    from shadow_runtime.agents import runner as runner_module

    built: list[RuntimeCapability] = []
    original = runner_module.build_agent

    def record(**kwargs):
        built.append(kwargs["capability"])
        return original(**kwargs)

    monkeypatch.setattr(runner_module, "build_agent", record)

    outputs = {
        "conversation": json.dumps(
            {"body": "Tuesday at 10 works.", "intent": "confirmation", "confidence": 0.9}
        ),
        "memory_extraction": json.dumps({"memories": []}),
        "action_planning": json.dumps(
            {
                "category": "scheduling",
                "targetService": "calendar",
                "description": "Book Tuesday at 10.",
                "parameters": {
                    "title": "Coffee",
                    "startsAt": "2026-12-09T10:00:00Z",
                    "endsAt": "2026-12-09T10:30:00Z",
                    "participants": ["sam@example.com"],
                },
                "riskLevel": "low",
                "reversible": True,
                "costCents": 0,
                "confidence": 0.91,
            }
        ),
        "tone_preview": json.dumps({"body": "Sounds good.", "confidence": 0.88}),
    }
    for index, (capability, text) in enumerate(outputs.items()):
        model_gateway.text = text
        await pipeline.run(make_request(capability=capability, idempotency_key=f"idem_{index}"))

    assert sorted(capability.value for capability in built) == sorted(
        capability.value for capability in RuntimeCapability
    )


async def test_redis_agent_session_never_persists_message_content(fake_redis):
    service = RedisAgentSessionService(fake_redis, ttl_seconds=60)
    session = await service.create_session(
        app_name="umbra-shadow-runtime",
        user_id="shadow_1",
        session_id="thread_1",
        state={"threadId": "thread_1"},
    )

    await service.append_event(
        session,
        Event(
            author="user",
            content=types.Content(
                role="user", parts=[types.Part(text="Can we do Tuesday at 10?")]
            ),
        ),
    )

    persisted = "\n".join(fake_redis.values.values())
    assert "Tuesday" not in persisted
    assert "thread_1" in persisted

    loaded = await service.get_session(
        app_name="umbra-shadow-runtime",
        user_id="shadow_1",
        session_id="thread_1",
    )
    assert loaded is not None
    assert loaded.events == []
    assert loaded.state == {"threadId": "thread_1"}
