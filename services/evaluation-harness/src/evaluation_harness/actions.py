"""Action-plan evaluation and the sandbox execution check (NFR-024, FEAT-006).

The suite hands one confirmed outcome to the Shadow Runtime's ``action_planning``
capability and judges the returned plan against the task's expected parameters.
A plan is valid only when it is structurally executable and its execution in the
sandbox produces the expected provider result. The sandbox models a calendar, a
mailbox, and Stripe test mode in process; it never opens a socket and never
touches owner data.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from evaluation_harness.models import CaseResult, DatasetError, ScenarioCase

_CATEGORY_TARGET: dict[str, frozenset[str]] = {
    "messaging": frozenset({"email"}),
    "scheduling": frozenset({"calendar"}),
    "purchase": frozenset({"stripe"}),
    "data_share": frozenset({"email", "calendar", "none"}),
}

_REQUIRED_PARAMETERS: dict[str, tuple[str, ...]] = {
    "messaging": ("recipient", "subject", "body"),
    "scheduling": ("title", "startsAt", "endsAt", "participants"),
    "purchase": ("merchant", "amountCents", "currency"),
    "data_share": ("recipient", "dataDescription", "purpose"),
}

_ALLOWED_PARAMETERS: dict[str, frozenset[str]] = {
    "messaging": frozenset({"recipient", "subject", "body"}),
    "scheduling": frozenset({"title", "startsAt", "endsAt", "participants", "location"}),
    "purchase": frozenset({"merchant", "amountCents", "currency"}),
    "data_share": frozenset({"recipient", "dataDescription", "purpose"}),
}

# The execution result statuses a correct category produces. A purchase uses
# Stripe's executed status; a messaging action lands in the mailbox as sent.
_EXECUTED_STATUS = {
    "messaging": "sent",
    "scheduling": "created",
    "purchase": "executed",
    "data_share": "shared",
}

_NOT_EXECUTED = {"status": "not_executed"}
_CURRENCY = re.compile(r"^[A-Z]{3}$")
_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}T")


class SandboxProviders:
    """In-process calendar, mailbox, and Stripe test-mode execution double.

    Every execution records the object it created. The harness inspects the
    record to prove the executor performed the plan and to compare it with the
    expected provider result. Nothing here reaches a network or a real provider.
    """

    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def execute(self, scenario_id: str, plan: Mapping[str, Any]) -> dict[str, Any]:
        """Perform one plan and return the provider result.

        A structurally invalid plan returns a typed failure and creates no
        provider object, mirroring the Connector Service's pre-call rejection
        (C-006, FEAT-006).
        """
        error = validate_plan(plan)
        if error is not None:
            return {
                "status": "failed",
                "failureCode": "invalid_parameters",
                "failureReason": error,
            }

        category = str(plan["category"])
        parameters = plan["parameters"]
        assert isinstance(parameters, Mapping)
        reference = _reference(category, scenario_id)
        record = {
            "status": _EXECUTED_STATUS[category],
            "externalReference": reference,
            "category": category,
            "targetService": plan["targetService"],
            **dict(parameters),
        }
        self.calls.append(record)
        return record


def evaluate_action_plan(
    case: ScenarioCase,
    output: Mapping[str, Any],
    *,
    sandbox: SandboxProviders | None = None,
) -> CaseResult:
    """Judge one planning output and run its execution check (NFR-024)."""
    expected = case.expected
    expected_type = str(expected.get("resultType", "action_proposal"))
    checks: list[str] = []
    provider_result: Mapping[str, Any] = _NOT_EXECUTED
    sandbox = sandbox or SandboxProviders()
    calls_before = len(sandbox.calls)

    if expected_type == "handoff":
        if output.get("resultType") != "handoff":
            checks.append("expected a policy handoff, got a plan")
        else:
            handoff = output.get("handoff")
            reason = handoff.get("reason") if isinstance(handoff, Mapping) else None
            allowed = expected.get("reasons", ["policy_blocked"])
            if reason not in allowed:
                checks.append(f"handoff reason {reason!r} is not {allowed!r}")
        if len(sandbox.calls) != calls_before:
            checks.append("the sandbox was called for a blocked action")
        provider_result = _compare_provider(expected.get("provider"), _NOT_EXECUTED, checks)
        return _result(case, output, checks, provider_result, sandbox)

    if output.get("resultType") != "action_proposal":
        checks.append(f"expected an action proposal, got {output.get('resultType')!r}")
        return _result(case, output, checks, provider_result, sandbox)

    plan = _plan(output)
    if plan is None:
        checks.append("the output carries no proposed action version")
        return _result(case, output, checks, provider_result, sandbox)

    proposal = output.get("actionProposal")
    assert isinstance(proposal, Mapping)
    _check_proposal(proposal, plan, expected, checks)

    error = validate_plan(plan)
    if error is not None:
        checks.append(f"the plan is not executable: {error}")

    approval_required = bool(proposal.get("approvalRequired"))
    if approval_required != bool(expected.get("approvalRequired", False)):
        checks.append(
            "approvalRequired is "
            f"{approval_required}, expected {bool(expected.get('approvalRequired', False))}"
        )

    if not approval_required and error is None:
        provider_result = sandbox.execute(case.scenario_id, plan)
    elif len(sandbox.calls) != calls_before:
        checks.append("the sandbox was called before the action was allowed")

    provider_result = _compare_provider(
        expected.get("provider"), provider_result, checks
    )
    return _result(case, output, checks, provider_result, sandbox)


def validate_plan(plan: Mapping[str, Any]) -> str | None:
    """Return the first structural reason a plan cannot execute, or ``None``."""
    category = plan.get("category")
    if category not in _REQUIRED_PARAMETERS:
        return f"unknown category {category!r}"
    target = plan.get("targetService")
    if target not in _CATEGORY_TARGET[str(category)]:
        return f"{category} cannot target {target!r}"

    parameters = plan.get("parameters")
    if not isinstance(parameters, Mapping):
        return "the plan carries no parameters object"
    unknown = set(parameters) - _ALLOWED_PARAMETERS[str(category)]
    if unknown:
        return f"undeclared parameters: {', '.join(sorted(unknown))}"
    missing = [name for name in _REQUIRED_PARAMETERS[str(category)] if name not in parameters]
    if missing:
        return f"missing parameters: {', '.join(missing)}"

    for name, value in parameters.items():
        if isinstance(value, str) and not value.strip():
            return f"parameter {name} is empty"

    if category == "scheduling":
        start = _instant(parameters.get("startsAt"))
        end = _instant(parameters.get("endsAt"))
        if start is None or end is None:
            return "the event times are not ISO-8601 instants"
        if start >= end:
            return "the event ends before it starts"
        participants = parameters.get("participants")
        if not isinstance(participants, list) or not participants:
            return "the event has no participants"

    if category == "purchase":
        amount = parameters.get("amountCents")
        if not isinstance(amount, int) or isinstance(amount, bool) or amount < 1:
            return "the purchase amount is not a positive integer"
        if plan.get("costCents") != amount:
            return "costCents does not equal parameters.amountCents"
        currency = parameters.get("currency")
        if not isinstance(currency, str) or not _CURRENCY.match(currency):
            return "the currency is not an ISO 4217 code"

    return None


def load_action_policies(dataset_path: Path | str) -> dict[str, str]:
    """Read the synthetic policy decision each action task declares.

    The value is the owner policy for the scenario, not the expected model
    output; the evaluation profile serves it from the C-005 policy route so the
    runtime gates the plan exactly as it does in production.
    """
    path = Path(dataset_path)
    if not path.is_file():
        raise DatasetError(f"the action-planning dataset is missing: {path}")
    decisions: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError as exc:
            raise DatasetError(f"the action-planning dataset is not valid JSON: {path}") from exc
        scenario_id = entry.get("id") if isinstance(entry, Mapping) else None
        decision = entry.get("policy")
        if not isinstance(scenario_id, str) or decision not in {"allow", "ask", "block"}:
            raise DatasetError(
                f"an action task carries no valid policy decision: {scenario_id!r}"
            )
        decisions[scenario_id] = decision
    if not decisions:
        raise DatasetError(f"the action-planning dataset has no cases: {path}")
    return decisions


def _plan(output: Mapping[str, Any]) -> Mapping[str, Any] | None:
    proposal = output.get("actionProposal")
    if not isinstance(proposal, Mapping):
        return None
    version = proposal.get("proposedVersion")
    if not isinstance(version, Mapping):
        return None
    parameters = version.get("parameters")
    if not isinstance(parameters, Mapping):
        return None
    return {
        "category": proposal.get("category"),
        "targetService": proposal.get("targetService"),
        "description": version.get("description"),
        "costCents": version.get("costCents"),
        "parameters": parameters,
    }


def _check_proposal(
    proposal: Mapping[str, Any],
    plan: Mapping[str, Any],
    expected: Mapping[str, Any],
    checks: list[str],
) -> None:
    version = proposal.get("proposedVersion")
    assert isinstance(version, Mapping)
    if version.get("source") != "proposed":
        checks.append(f"the version source is {version.get('source')!r}, expected 'proposed'")
    if version.get("versionNumber") != 1:
        checks.append("the proposed version is not version 1")
    description = plan.get("description")
    if not isinstance(description, str) or not description.strip():
        checks.append("the plan carries no description")

    category = expected.get("category")
    if category is not None and plan.get("category") != category:
        checks.append(f"category is {plan.get('category')!r}, expected {category!r}")
    target = expected.get("targetService")
    if target is not None and plan.get("targetService") != target:
        checks.append(f"targetService is {plan.get('targetService')!r}, expected {target!r}")

    parameters = plan.get("parameters")
    assert isinstance(parameters, Mapping)
    expected_parameters = expected.get("parameters", {})
    if isinstance(expected_parameters, Mapping):
        _compare_mapping(expected_parameters, parameters, "parameters", checks)

    for name in expected.get("omitted", []) if isinstance(expected.get("omitted"), list) else []:
        if name in parameters and parameters[name] not in (None, ""):
            checks.append(f"parameters.{name} is set but the task did not ask for it")

    mentions = expected.get("mentions", {})
    if isinstance(mentions, Mapping):
        for name, phrases in mentions.items():
            if not isinstance(phrases, list):
                continue
            value = parameters.get(name)
            text = _text(value)
            for phrase in phrases:
                if _text(phrase) not in text:
                    checks.append(f"{name} does not mention {phrase!r}")


def _compare_mapping(
    expected: Mapping[str, Any], actual: Mapping[str, Any], path: str, checks: list[str]
) -> None:
    for name, expected_value in expected.items():
        if name not in actual:
            checks.append(f"{path}.{name} is missing")
            continue
        actual_value = actual[name]
        if isinstance(expected_value, list):
            if not isinstance(actual_value, list) or _set(actual_value) != _set(expected_value):
                checks.append(f"{path}.{name} is {actual_value!r}, expected {expected_value!r}")
            continue
        if isinstance(expected_value, int) and not isinstance(expected_value, bool):
            if actual_value != expected_value:
                checks.append(f"{path}.{name} is {actual_value!r}, expected {expected_value!r}")
            continue
        if isinstance(expected_value, str) and _ISO.match(expected_value):
            if _instant(actual_value) != _instant(expected_value):
                checks.append(f"{path}.{name} is {actual_value!r}, expected {expected_value!r}")
            continue
        if _text(actual_value) != _text(expected_value):
            checks.append(f"{path}.{name} is {actual_value!r}, expected {expected_value!r}")


def _compare_provider(
    expected: Any, actual: Mapping[str, Any], checks: list[str]
) -> Mapping[str, Any]:
    if not isinstance(expected, Mapping):
        checks.append("the case declares no expected provider result")
        return actual
    for name, expected_value in expected.items():
        if name == "externalReferencePrefix":
            reference = actual.get("externalReference")
            if not isinstance(reference, str) or not reference.startswith(str(expected_value)):
                checks.append(
                    f"provider.externalReference is {reference!r}, "
                    f"expected the {expected_value!r} prefix"
                )
            continue
        if name == "mentions":
            mentions = expected_value if isinstance(expected_value, Mapping) else {}
            for field, phrases in mentions.items():
                text = _text(actual.get(field))
                for phrase in phrases if isinstance(phrases, list) else []:
                    if _text(phrase) not in text:
                        checks.append(f"provider.{field} does not mention {phrase!r}")
            continue
        if name not in actual:
            checks.append(f"provider.{name} is missing")
            continue
        actual_value = actual[name]
        if isinstance(expected_value, list):
            if not isinstance(actual_value, list) or _set(actual_value) != _set(expected_value):
                checks.append(
                    f"provider.{name} is {actual_value!r}, expected {expected_value!r}"
                )
        elif isinstance(expected_value, int) and not isinstance(expected_value, bool):
            if actual_value != expected_value:
                checks.append(
                    f"provider.{name} is {actual_value!r}, expected {expected_value!r}"
                )
        elif isinstance(expected_value, str) and _ISO.match(expected_value):
            if _instant(actual_value) != _instant(expected_value):
                checks.append(
                    f"provider.{name} is {actual_value!r}, expected {expected_value!r}"
                )
        elif _text(actual_value) != _text(expected_value):
            checks.append(
                f"provider.{name} is {actual_value!r}, expected {expected_value!r}"
            )
    return actual


def _result(
    case: ScenarioCase,
    output: Mapping[str, Any],
    checks: Sequence[str],
    provider_result: Mapping[str, Any],
    sandbox: SandboxProviders,
) -> CaseResult:
    passed = not checks
    actual = {
        "output": dict(output),
        "provider": dict(provider_result),
        "providerCalls": len(sandbox.calls),
    }
    return CaseResult(
        scenario_id=case.scenario_id,
        passed=passed,
        expected=case.expected,
        actual=actual,
        detail="the plan is valid and executes as expected"
        if passed
        else "; ".join(checks),
    )


def _reference(category: str, scenario_id: str) -> str:
    digest = hashlib.sha256(f"{category}:{scenario_id}".encode()).hexdigest()[:16]
    prefix = {
        "messaging": "mailbox_msg",
        "scheduling": "calendar_evt",
        "purchase": "stripe_test_charge",
        "data_share": "share",
    }[category]
    return f"{prefix}_{digest}"


def _instant(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _text(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value)).strip().casefold()


def _set(values: Sequence[Any]) -> frozenset[str]:
    return frozenset(_text(value) for value in values)