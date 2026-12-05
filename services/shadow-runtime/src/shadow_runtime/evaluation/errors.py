"""Typed failures for the Evaluation Harness hook (NFR-022 to NFR-025).

A scenario that cannot run fails with one of these errors instead of inventing
output. The message names the scenario and the capability, and the detail names
the missing prerequisite so an operator can fix it. Expected labels never appear
in a failure.
"""

from __future__ import annotations


class EvaluationError(Exception):
    """A scenario could not be evaluated by the runtime hook."""

    def __init__(self, *, scenario_id: str, capability: str, detail: str) -> None:
        self.scenario_id = scenario_id
        self.capability = capability
        self.detail = detail
        super().__init__(
            f"scenario {scenario_id!r} cannot run the {capability!r} capability: {detail}"
        )


class ScenarioInputError(EvaluationError):
    """The scenario request is not the shape the hook accepts."""


class UnsupportedCapability(EvaluationError):
    """The requested capability is not one the runtime can execute."""
