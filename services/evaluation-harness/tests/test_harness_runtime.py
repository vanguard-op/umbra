"""The runtime hook boundary accepts sync or async hooks and strips labels."""

from __future__ import annotations

import sys
from types import ModuleType
from typing import Any

import pytest
from evaluation_harness.models import HarnessError, RuntimeHookUnavailable
from evaluation_harness.runtime import ShadowRuntimeHook
from harness_helpers import make_case


def _install(monkeypatch: pytest.MonkeyPatch, function: Any) -> None:
    module = ModuleType("shadow_runtime.evaluation")
    module.run_scenario = function  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "shadow_runtime.evaluation", module)


async def test_a_sync_hook_returns_output_and_stamps(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[dict[str, Any]] = []

    def run_scenario(request: dict[str, Any]) -> dict[str, Any]:
        seen.append(request)
        return {
            "output": {"candidates": []},
            "versionStamps": {
                "runtimeVersion": "r1",
                "adkVersion": "2.15.1",
                "modelVersion": "m1",
            },
        }

    _install(monkeypatch, run_scenario)
    case = make_case("CASE-001", expected={"candidates": [{"kind": "fact"}]}, rubric=("one",))

    observation = await ShadowRuntimeHook().run(case)

    assert observation.output == {"candidates": []}
    assert observation.version_stamps["modelVersion"] == "m1"
    assert seen[0] == {
        "scenarioId": "CASE-001",
        "capability": "conversation",
        "input": {"statement": "A synthetic statement."},
    }


async def test_an_async_hook_is_awaited(monkeypatch: pytest.MonkeyPatch) -> None:
    async def run_scenario(request: dict[str, Any]) -> dict[str, Any]:
        return {
            "output": {"decision": "allow"},
            "versionStamps": {
                "runtimeVersion": "r1",
                "adkVersion": "2.15.1",
                "modelVersion": "m1",
            },
        }

    _install(monkeypatch, run_scenario)

    observation = await ShadowRuntimeHook().run(make_case())

    assert observation.output == {"decision": "allow"}


async def test_a_missing_hook_fails_with_an_actionable_error() -> None:
    hook = ShadowRuntimeHook("shadow_runtime.missing_evaluation")

    with pytest.raises(RuntimeHookUnavailable, match="not installed"):
        await hook.run(make_case())


async def test_incomplete_version_stamps_are_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    def run_scenario(request: dict[str, Any]) -> dict[str, Any]:
        return {"output": {}, "versionStamps": {"runtimeVersion": "r1"}}

    _install(monkeypatch, run_scenario)

    with pytest.raises(HarnessError, match="incomplete version stamps"):
        await ShadowRuntimeHook().run(make_case())


async def test_a_non_mapping_result_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    _install(monkeypatch, lambda request: "not a mapping")

    with pytest.raises(HarnessError, match="a mapping is required"):
        await ShadowRuntimeHook().run(make_case())
