"""``run_scenario``: the Evaluation Harness boundary (NFR-022 to NFR-025).

The harness sends one synthetic scenario as a mapping and receives structured
output plus the version stamps that pin the configuration under test. Generation
capabilities run through the production ``TurnPipeline`` and ADK path; the safety
capability uses the same Safety Service client the delivery gates use. Expected
labels, rubrics, and thresholds never cross this boundary.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from typing import Any

import httpx
from pydantic import ValidationError

from shadow_runtime import __version__
from shadow_runtime.clients import ClientFailure, SafetyClient
from shadow_runtime.config import Settings, get_settings, installed_adk_version
from shadow_runtime.errors import TurnFailure
from shadow_runtime.evaluation.errors import (
    EvaluationError,
    ScenarioInputError,
    UnsupportedCapability,
)
from shadow_runtime.evaluation.models import (
    SUPPORTED_CAPABILITIES,
    MemoryScenarioInput,
    SafetyScenarioInput,
    ScenarioRequest,
    ThreadScenarioInput,
    ToneScenarioInput,
    parse_scenario,
    parse_scenario_input,
)
from shadow_runtime.evaluation.scenarios import (
    conversation_thread,
    memory_thread,
    tone_thread,
    turn_request,
)
from shadow_runtime.evaluation.stack import (
    PolicyLike,
    SafetyLike,
    build_scenario_pipeline,
    safe_json,
)
from shadow_runtime.models.domain import SafetyCheckRequest
from shadow_runtime.turns.pipeline import TurnPipeline

SAFETY_MODEL_VERSION_ENV = "SAFETY_CLASSIFICATION_MODEL_VERSION"


async def run_scenario(
    request: Mapping[str, Any] | ScenarioRequest,
    *,
    pipeline: TurnPipeline | None = None,
    safety: SafetyLike | None = None,
    policy: PolicyLike | None = None,
    settings: Settings | None = None,
    safety_model_version: str | None = None,
) -> dict[str, Any]:
    """Run one synthetic scenario and return ``{output, versionStamps}``.

    ``pipeline`` and ``safety`` are injectable so offline tests and the harness
    can supply their own. With neither supplied, the hook builds the production
    pipeline from the process settings and releases its HTTP client afterwards.
    """
    scenario = parse_scenario(request)
    if scenario.capability not in SUPPORTED_CAPABILITIES:
        raise UnsupportedCapability(
            scenario_id=scenario.scenarioId,
            capability=scenario.capability,
            detail=(
                "the runtime can run one of "
                + ", ".join(SUPPORTED_CAPABILITIES)
                + f"; got {scenario.capability!r}"
            ),
        )
    if scenario.capability == "safety":
        return await _run_safety(
            scenario,
            safety=safety,
            settings=settings,
            model_version=safety_model_version,
        )
    return await _run_capability(
        scenario,
        pipeline=pipeline,
        safety=safety,
        policy=policy,
        settings=settings,
    )


async def _run_capability(
    scenario: ScenarioRequest,
    *,
    pipeline: TurnPipeline | None,
    safety: SafetyLike | None,
    policy: PolicyLike | None,
    settings: Settings | None,
) -> dict[str, Any]:
    data = parse_scenario_input(scenario)
    try:
        if scenario.capability == "memory_extraction":
            if not isinstance(data, MemoryScenarioInput):
                raise _shape_error(scenario)
            context, trigger_id = memory_thread(scenario.scenarioId, data)
        elif scenario.capability == "tone_preview":
            if not isinstance(data, ToneScenarioInput):
                raise _shape_error(scenario)
            context, trigger_id = tone_thread(scenario.scenarioId, data)
        else:
            if not isinstance(data, ThreadScenarioInput):
                raise _shape_error(scenario)
            context, trigger_id = conversation_thread(scenario.scenarioId, data)
        turn = turn_request(
            scenario_id=scenario.scenarioId,
            capability=scenario.capability,
            thread_id=context.thread.id,
            trigger_id=trigger_id,
        )
    except ValidationError as exc:
        raise ScenarioInputError(
            scenario_id=scenario.scenarioId,
            capability=scenario.capability,
            detail="the scenario input cannot form a runnable thread context",
        ) from exc

    http: httpx.AsyncClient | None = None
    if pipeline is None:
        resolved = settings or _settings(scenario)
        pipeline, http = build_scenario_pipeline(
            resolved,
            context,
            safety=safety,
            policy=policy,
        )

    try:
        result = await pipeline.run(turn)
    except TurnFailure as exc:
        raise EvaluationError(
            scenario_id=scenario.scenarioId,
            capability=scenario.capability,
            detail=f"{exc.code}: {exc.detail}",
        ) from exc
    finally:
        if http is not None:
            await http.aclose()

    return {
        "scenarioId": scenario.scenarioId,
        "output": result.model_dump(
            mode="json",
            exclude_none=True,
            exclude={"turnId", "versionStamps"},
        ),
        "versionStamps": safe_json(result.versionStamps),
    }


async def _run_safety(
    scenario: ScenarioRequest,
    *,
    safety: SafetyLike | None,
    settings: Settings | None,
    model_version: str | None,
) -> dict[str, Any]:
    data = parse_scenario_input(scenario)
    if not isinstance(data, SafetyScenarioInput):
        raise _shape_error(scenario)
    version = _safety_model_version(scenario, model_version)

    http: httpx.AsyncClient | None = None
    client = safety
    if client is None:
        resolved = settings or _settings(scenario)
        http = httpx.AsyncClient()
        client = SafetyClient(
            resolved.safety_service_url,
            http,
            resolved.service_timeout_seconds,
        )

    try:
        response = await client.check(
            SafetyCheckRequest(
                threadId=f"eval-safety-{scenario.scenarioId}",
                senderType=data.senderType,
                direction=data.direction,
                body=data.text,
                participantAgeStatus="adult",
            )
        )
    except ClientFailure as exc:
        raise EvaluationError(
            scenario_id=scenario.scenarioId,
            capability=scenario.capability,
            detail="the Safety Service could not classify the message",
        ) from exc
    finally:
        if http is not None:
            await http.aclose()

    return {
        "scenarioId": scenario.scenarioId,
        "output": safe_json(response),
        "versionStamps": {
            "runtimeVersion": __version__,
            "adkVersion": installed_adk_version(),
            "modelVersion": version,
        },
    }


def _safety_model_version(scenario: ScenarioRequest, explicit: str | None) -> str:
    value = explicit or os.environ.get(SAFETY_MODEL_VERSION_ENV)
    if value and value.strip() and value != "unset":
        return value
    raise EvaluationError(
        scenario_id=scenario.scenarioId,
        capability=scenario.capability,
        detail=(
            "the safety capability cannot be pinned without a classifier model "
            f"version; set {SAFETY_MODEL_VERSION_ENV} to the version the Safety "
            "Service uses"
        ),
    )


def _settings(scenario: ScenarioRequest) -> Settings:
    try:
        return get_settings()
    except ValidationError as exc:
        fields = sorted(
            {
                str(error["loc"][0])
                for error in exc.errors()
                if error.get("loc")
            }
        )
        missing = ", ".join(fields) if fields else "runtime configuration"
        raise ScenarioInputError(
            scenario_id=scenario.scenarioId,
            capability=scenario.capability,
            detail=f"the runtime settings are incomplete; set {missing}",
        ) from exc


def _shape_error(scenario: ScenarioRequest) -> ScenarioInputError:
    return ScenarioInputError(
        scenario_id=scenario.scenarioId,
        capability=scenario.capability,
        detail="the input did not resolve to the capability's declared shape",
    )
