"""Collect the Stripe test-mode run report (issue #310).

Each scenario records the published test payment method it exercised, the
observable Stripe result, and whether the connector and executor agreed with
it. The report is written outside the repository so a run leaves evidence
without committing an artifact (tests/AGENTS.md, "Keep the failure evidence").
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

DEFAULT_PATH = Path("/tmp/opencode/umbra-stripe-acceptance/report.json")


@dataclass
class CaseResult:
    """One scenario's card, expected outcome, and observed result."""

    scenario: str
    card: str
    expected: str
    observed: str
    passed: bool
    detail: dict[str, Any] = field(default_factory=dict)


class StripeRunReport:
    """A run's scenario results, printed at the end and written as JSON."""

    def __init__(self) -> None:
        self.cases: list[CaseResult] = []

    def record(
        self,
        *,
        scenario: str,
        card: str,
        expected: str,
        observed: str,
        passed: bool,
        detail: dict[str, Any] | None = None,
    ) -> None:
        self.cases.append(
            CaseResult(
                scenario=scenario,
                card=card,
                expected=expected,
                observed=observed,
                passed=passed,
                detail=detail or {},
            )
        )

    @property
    def failures(self) -> list[CaseResult]:
        return [case for case in self.cases if not case.passed]

    def write(self, path: Path | None = None) -> Path:
        target = path or Path(os.environ.get("UMBRA_STRIPE_REPORT_PATH", DEFAULT_PATH))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            json.dumps([asdict(case) for case in self.cases], indent=2),
            encoding="utf-8",
        )
        return target

    def lines(self) -> list[str]:
        """Render the run table the agent reports back to the coordinator."""
        rows = ["scenario | card | expected | observed | result"]
        for case in self.cases:
            rows.append(
                f"{case.scenario} | {case.card} | {case.expected} | "
                f"{case.observed} | {'pass' if case.passed else 'FAIL'}"
            )
        return rows


__all__ = ["DEFAULT_PATH", "CaseResult", "StripeRunReport"]
