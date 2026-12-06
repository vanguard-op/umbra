"""The evaluation profile serves the C-005 policy decisions the tasks declare."""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

from evaluation_harness.actions import load_action_policies
from evaluation_harness.profile import _start_policy_route

_DATASETS = Path(__file__).resolve().parents[1] / "datasets"


def test_the_policy_route_answers_with_the_task_declared_decision() -> None:
    decisions = load_action_policies(_DATASETS / "action_planning" / "phase1.jsonl")
    scenario_id = next(
        key for key, value in decisions.items() if value == "ask"
    )
    server, url = _start_policy_route(_DATASETS)
    try:
        request = urllib.request.Request(
            url + "/internal/v1/policy-decisions",
            data=json.dumps(
                {
                    "ownerUserId": "eval-owner",
                    "actorShadowId": "eval-shadow",
                    "threadId": f"eval-{scenario_id}",
                    "proposedAction": {
                        "category": "purchase",
                        "targetService": "stripe",
                        "description": "A synthetic purchase.",
                        "riskLevel": "low",
                        "costCents": 100,
                    },
                }
            ).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=10) as response:
            payload = json.loads(response.read())
    finally:
        server.close()

    assert payload["decision"] == "ask"
    assert payload["decisionId"] == f"eval-policy-{scenario_id}"
    assert payload["approvalWindowMinutes"] == 1440