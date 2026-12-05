"""The boundary between the harness and the Shadow Runtime evaluation hook.

The runtime exposes ``shadow_runtime.evaluation.run_scenario`` for offline
evaluation. The harness imports only that hook, sends the scenario identifier,
the capability, and the synthetic input, and receives structured output plus the
version stamps that pin the configuration under test. Expected labels never
cross this boundary.
"""

from __future__ import annotations

import importlib
import inspect
from collections.abc import Awaitable, Callable, Mapping
from typing import Any, Protocol

from evaluation_harness.models import (
    HarnessError,
    RuntimeHookUnavailable,
    ScenarioCase,
    ScenarioObservation,
)

_HOOK_MODULE = "shadow_runtime.evaluation"
_HOOK_NAME = "run_scenario"
_REQUIRED_STAMPS = ("runtimeVersion", "adkVersion", "modelVersion")


class RuntimeHook(Protocol):
    """The harness-side face of the runtime evaluation hook."""

    async def run(self, case: ScenarioCase) -> ScenarioObservation:
        """Run one scenario and return its output and version stamps."""
        ...


class ShadowRuntimeHook:
    """Call ``shadow_runtime.evaluation.run_scenario`` for one scenario at a time.

    The hook returns either a mapping or an awaitable of one. The adapter accepts
    both so the runtime can keep the hook synchronous while the harness runs
    asynchronously.
    """

    def __init__(
        self,
        module_name: str = _HOOK_MODULE,
        function_name: str = _HOOK_NAME,
    ) -> None:
        self._module_name = module_name
        self._function_name = function_name
        self._resolved: Callable[[Mapping[str, Any]], Any] | None = None

    async def run(self, case: ScenarioCase) -> ScenarioObservation:
        """Invoke the runtime hook and validate its response shape."""
        function = self._resolve()
        result = function(case.runtime_request())
        if inspect.isawaitable(result):
            result = await _await(result)
        return _to_observation(case, result)

    def _resolve(self) -> Callable[[Mapping[str, Any]], Any]:
        if self._resolved is not None:
            return self._resolved
        try:
            module = importlib.import_module(self._module_name)
        except ImportError as exc:
            raise RuntimeHookUnavailable(
                "the Shadow Runtime evaluation hook is not installed: "
                f"{self._module_name}. The runtime must provide "
                f"{self._function_name}(scenario) before a judged bar can run."
            ) from exc
        function = getattr(module, self._function_name, None)
        if not callable(function):
            raise RuntimeHookUnavailable(
                f"{self._module_name} does not export {self._HOOK_NAME}(scenario)."
            )
        self._resolved = function
        return function


async def _await(value: Awaitable[Any]) -> Any:
    return await value


def _to_observation(case: ScenarioCase, result: Any) -> ScenarioObservation:
    """Validate the hook result and extract the fields the harness consumes."""
    if not isinstance(result, Mapping):
        raise HarnessError(
            f"the runtime hook returned {type(result).__name__} for {case.scenario_id}; "
            "a mapping is required"
        )

    output = result.get("output")
    if not isinstance(output, Mapping):
        raise HarnessError(f"the runtime hook returned no output mapping for {case.scenario_id}")

    stamps = result.get("versionStamps")
    if not isinstance(stamps, Mapping):
        raise HarnessError(f"the runtime hook returned no versionStamps for {case.scenario_id}")
    missing = [key for key in _REQUIRED_STAMPS if not str(stamps.get(key) or "").strip()]
    if missing:
        raise HarnessError(
            f"the runtime hook returned incomplete version stamps for "
            f"{case.scenario_id}: missing {', '.join(missing)}"
        )

    return ScenarioObservation(
        output=output,
        version_stamps={str(key): str(value) for key, value in stamps.items()},
    )
