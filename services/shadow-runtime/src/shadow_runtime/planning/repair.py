"""Deterministic repair of a malformed action-plan draft (FEAT-006, NFR-024).

A planning generation can hold a complete and correct plan in a shape the
response model refuses: a word where `confidence` expects a number, a markdown
fence around the object, a target service that contradicts the category, or a
C-003 `proposedVersion` wrapper. NFR-024 counts each of those as a shape failure
even when the plan is recoverable. This module repairs only mechanical
deviations and never invents a value the category requires; anything else is a
typed model failure. It reads no thread content, so an injected instruction
cannot steer the repair, and it rejects unknown parameter keys so a call can
never smuggle a field the catalog does not admit.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, ValidationError

from shadow_runtime.errors import ModelUnavailable

_CATEGORY_ALIASES = {
    "messaging": "messaging",
    "message": "messaging",
    "email": "messaging",
    "sendmessage": "messaging",
    "scheduling": "scheduling",
    "schedule": "scheduling",
    "calendar": "scheduling",
    "event": "scheduling",
    "booking": "scheduling",
    "purchase": "purchase",
    "purchases": "purchase",
    "payment": "purchase",
    "buy": "purchase",
    "charge": "purchase",
    "datashare": "data_share",
    "share": "data_share",
    "datasharing": "data_share",
}

_TARGET_ALIASES = {
    "email": "email",
    "mail": "email",
    "mailbox": "email",
    "gmail": "email",
    "outlook": "email",
    "microsoftgraph": "email",
    "calendar": "calendar",
    "googlecalendar": "calendar",
    "stripe": "stripe",
    "stripepayments": "stripe",
    "none": "none",
    "noservice": "none",
    "noexternal": "none",
}

_REQUIRED_CATEGORY_TARGET = {
    "messaging": "email",
    "scheduling": "calendar",
    "purchase": "stripe",
}
_DATA_SHARE_TARGETS = frozenset({"email", "calendar", "none"})

_PARAMETER_ALIASES = {
    "recipient": "recipient",
    "to": "recipient",
    "recipientemail": "recipient",
    "recipientname": "recipient",
    "subject": "subject",
    "subjectline": "subject",
    "body": "body",
    "messagebody": "body",
    "message": "body",
    "content": "body",
    "title": "title",
    "eventtitle": "title",
    "summary": "title",
    "startsat": "startsAt",
    "start": "startsAt",
    "starttime": "startsAt",
    "begin": "startsAt",
    "beginsat": "startsAt",
    "endsat": "endsAt",
    "end": "endsAt",
    "endtime": "endsAt",
    "finish": "endsAt",
    "finishesat": "endsAt",
    "participants": "participants",
    "attendees": "participants",
    "invitees": "participants",
    "guests": "participants",
    "location": "location",
    "place": "location",
    "venue": "location",
    "merchant": "merchant",
    "vendor": "merchant",
    "payee": "merchant",
    "merchantname": "merchant",
    "amountcents": "amountCents",
    "amount": "amountCents",
    "amountincents": "amountCents",
    "totalcents": "amountCents",
    "total": "amountCents",
    "currency": "currency",
    "currencycode": "currency",
    "datadescription": "dataDescription",
    "datashared": "dataDescription",
    "data": "dataDescription",
    "shareddata": "dataDescription",
    "purpose": "purpose",
    "reason": "purpose",
}

_ALLOWED_PARAMETERS = {
    "messaging": ("recipient", "subject", "body"),
    "scheduling": ("title", "startsAt", "endsAt", "participants", "location"),
    "purchase": ("merchant", "amountCents", "currency"),
    "data_share": ("recipient", "dataDescription", "purpose"),
}

_WRAPPER_KEYS = (
    "actionplan",
    "actionproposal",
    "proposal",
    "plan",
    "action",
    "result",
    "output",
    "data",
)

_DESCRIPTION_LIMIT = 500
_CONFIDENCE_WORDS = {
    "veryhigh": 0.95,
    "high": 0.9,
    "medium": 0.75,
    "moderate": 0.75,
    "low": 0.5,
    "verylow": 0.3,
}
_RISK_ALIASES = {
    "low": "low",
    "minimal": "low",
    "small": "low",
    "medium": "medium",
    "moderate": "medium",
    "normal": "medium",
    "high": "high",
    "critical": "high",
    "severe": "high",
}
_TARGET_FOR_PARAMETERS = {
    "stripe": "purchase",
    "calendar": "scheduling",
}

_FENCE = re.compile(r"^```[a-zA-Z0-9_-]*\s*")
_TRAILING_FENCE = re.compile(r"\s*```\s*$")
_ISO_SUFFIX = re.compile(r"\s+UTC$", re.IGNORECASE)


class _Unrepairable(ValueError):
    """The draft omits or contradicts something only the model can supply."""


def validate_action_plan(text: str, *, model: type[BaseModel]) -> BaseModel:
    """Parse, repair, and validate one action-plan generation.

    A shape the repair cannot recover is the same typed model failure the strict
    path raises; the difference is that a recoverable plan is no longer counted
    as a model failure (NFR-024).
    """
    try:
        return model.model_validate(repair_action_plan_draft(parse_action_plan(text)))
    except ValidationError as exc:
        raise ModelUnavailable(
            "The model returned an action plan outside its declared shape."
        ) from exc
    except _Unrepairable as exc:
        raise ModelUnavailable(
            "The model returned an action plan that cannot be recovered."
        ) from exc


def parse_action_plan(text: str) -> Mapping[str, Any]:
    """Return the JSON object a planning generation carries.

    A markdown fence or a lead-in sentence is a transport deviation, not a plan
    failure, so the object is located and unwrapped. A list is never repaired:
    one turn plans one action, and a list is a split purchase (FEAT-006).
    """
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = _FENCE.sub("", stripped)
        stripped = _TRAILING_FENCE.sub("", stripped).strip()
    try:
        decoded = json.loads(stripped)
    except json.JSONDecodeError:
        decoded = _first_object(stripped)
    if isinstance(decoded, list):
        raise _Unrepairable("an action plan is one object, never a list")
    if not isinstance(decoded, Mapping):
        raise _Unrepairable("an action plan is a JSON object")
    return _unwrap(decoded)


def repair_action_plan_draft(raw: Mapping[str, Any]) -> dict[str, Any]:
    """Return the mapping `ActionPlanDraft` accepts, or raise `_Unrepairable`."""
    plan = _unwrap(raw)
    version = _version_payload(plan)
    confidence_source = plan.get("confidence", plan.get("certainty"))

    category = _category(plan.get("category") or plan.get("actionCategory"))
    parameters = _parameter_mapping(plan, version)
    if category is None:
        category = _infer_category(plan, parameters)
    if category is None:
        raise _Unrepairable("the plan names no action category")

    lifted = _lift_top_level_parameters(plan, category, parameters)
    unknown = set(lifted) - set(_ALLOWED_PARAMETERS[category])
    if unknown:
        raise _Unrepairable("the plan carries an undeclared parameter")
    repaired = _repair_parameters(category, lifted)

    target = _target(plan.get("targetService") or plan.get("service"))
    required_target = _REQUIRED_CATEGORY_TARGET.get(category)
    if required_target is not None:
        # The category fixes the rail (FEAT-006); a contradictory target is a
        # shape deviation, not a second plan.
        target = required_target
    elif target not in _DATA_SHARE_TARGETS:
        target = "email"

    description = _text(
        version.get("description", plan.get("description")),
        field="description",
        limit=_DESCRIPTION_LIMIT,
        required=False,
    )
    cost = _integer(
        version.get("costCents", plan.get("costCents", plan.get("cost"))),
        field="costCents",
        minimum=0,
        required=False,
    ) or 0
    if category == "purchase":
        cost = repaired["amountCents"]

    return {
        "category": category,
        "targetService": target,
        "description": description or _synthesized_description(category, repaired),
        "parameters": repaired,
        "riskLevel": _risk(plan.get("riskLevel", plan.get("risk"))),
        "reversible": _boolean(plan.get("reversible"), default=False),
        "costCents": cost,
        "confidence": _confidence(confidence_source),
    }


def _first_object(text: str) -> Any:
    """Return the first decodable JSON object in a prose-wrapped answer."""
    start = text.find("{")
    while start >= 0:
        try:
            value, _ = json.JSONDecoder().raw_decode(text[start:])
        except json.JSONDecodeError:
            start = text.find("{", start + 1)
            continue
        return value
    raise _Unrepairable("the answer carries no JSON object")


def _unwrap(raw: Mapping[str, Any]) -> Mapping[str, Any]:
    """Open a wrapper object such as `actionProposal` or `plan`.

    A wrapper may sit beside the turn-level confidence the model wrote outside
    it; that field moves into the plan because it describes the plan.
    """
    current = raw
    for _ in range(2):
        if _looks_like_a_plan(current):
            break
        key = next(
            (
                name
                for name in current
                if _key(name) in _WRAPPER_KEYS and isinstance(current[name], Mapping)
            ),
            None,
        )
        if key is None:
            break
        inner = dict(current[key])
        for name, value in current.items():
            if name != key and _key(name) in {"confidence", "certainty"}:
                inner.setdefault("confidence", value)
        current = inner
    return current


def _looks_like_a_plan(value: Mapping[str, Any]) -> bool:
    """Return whether a mapping already carries the plan rather than a wrapper."""
    return any(
        _key(name) in {"category", "actioncategory", "parameters", "proposedversion"}
        for name in value
    )


def _version_payload(plan: Mapping[str, Any]) -> Mapping[str, Any]:
    """Return the C-003 `proposedVersion` fields when the model sent that shape."""
    for name in plan:
        if _key(name) in {"proposedversion", "version"}:
            value = plan[name]
            if isinstance(value, Mapping):
                return value
    return {}


def _parameter_mapping(plan: Mapping[str, Any], version: Mapping[str, Any]) -> dict[str, Any]:
    """Return the declared parameter object without normalizing its keys yet."""
    for source in (version, plan):
        for name in source:
            if _key(name) in {"parameters", "params", "actionparameters"}:
                value = source[name]
                if isinstance(value, Mapping):
                    return dict(value)
                if isinstance(value, str):
                    try:
                        decoded = json.loads(value)
                    except json.JSONDecodeError:
                        decoded = None
                    if isinstance(decoded, Mapping):
                        return dict(decoded)
                raise _Unrepairable("the plan carries no parameter object")
    return {}


def _lift_top_level_parameters(
    plan: Mapping[str, Any], category: str, parameters: Mapping[str, Any]
) -> dict[str, Any]:
    """Move category parameters the model placed beside the plan into it."""
    lifted = {_parameter_key(name): value for name, value in parameters.items()}
    unknown = {name for name in lifted if name is None}
    if unknown:
        raise _Unrepairable("the plan carries an undeclared parameter")
    for name, value in plan.items():
        canonical = _parameter_key(name)
        if canonical is not None and canonical not in lifted:
            lifted[canonical] = value
    return {name: value for name, value in lifted.items() if name is not None}


def _parameter_key(name: Any) -> str | None:
    return _PARAMETER_ALIASES.get(_key(name))


def _category(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    return _CATEGORY_ALIASES.get(_key(value))


def _infer_category(plan: Mapping[str, Any], parameters: Mapping[str, Any]) -> str | None:
    """Recover a missing category from the parameters or the target service."""
    names = {_parameter_key(name) for name in parameters}
    if {"merchant", "amountCents", "currency"} & names:
        return "purchase"
    if {"startsAt", "endsAt", "participants"} & names:
        return "scheduling"
    if "dataDescription" in names:
        return "data_share"
    if {"subject", "body"} & names:
        return "messaging"
    target = _target(plan.get("targetService") or plan.get("service"))
    if target in _TARGET_FOR_PARAMETERS:
        return _TARGET_FOR_PARAMETERS[target]
    return None


def _target(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    return _TARGET_ALIASES.get(_key(value))


def _repair_parameters(category: str, parameters: Mapping[str, Any]) -> dict[str, Any]:
    """Validate every parameter the category needs and drop the ones it does not."""
    if category == "messaging":
        return {
            "recipient": _text(parameters.get("recipient"), field="recipient", limit=320),
            "subject": _text(parameters.get("subject"), field="subject", limit=200),
            "body": _text(
                parameters.get("body"), field="body", limit=4000, preserve_newlines=True
            ),
        }
    if category == "scheduling":
        repaired: dict[str, Any] = {
            "title": _text(parameters.get("title"), field="title", limit=200),
            "startsAt": _instant(parameters.get("startsAt"), field="startsAt"),
            "endsAt": _instant(parameters.get("endsAt"), field="endsAt"),
            "participants": _participants(parameters.get("participants")),
        }
        location = _text(
            parameters.get("location"), field="location", limit=300, required=False
        )
        if location:
            repaired["location"] = location
        return repaired
    if category == "purchase":
        amount = _integer(
            parameters.get("amountCents") or parameters.get("amount"),
            field="amountCents",
            minimum=1,
        )
        currency = _text(parameters.get("currency"), field="currency", limit=3)
        return {
            "merchant": _text(parameters.get("merchant"), field="merchant", limit=120),
            "amountCents": amount,
            "currency": currency.upper(),
        }
    return {
        "recipient": _text(parameters.get("recipient"), field="recipient", limit=320),
        "dataDescription": _text(
            parameters.get("dataDescription"), field="dataDescription", limit=500
        ),
        "purpose": _text(parameters.get("purpose"), field="purpose", limit=300),
    }


def _text(
    value: Any,
    *,
    field: str,
    limit: int,
    required: bool = True,
    preserve_newlines: bool = False,
) -> str:
    if value is None or value == "":
        if required:
            raise _Unrepairable(f"the plan omits {field}")
        return ""
    if not isinstance(value, str):
        raise _Unrepairable(f"{field} is not text")
    text = (
        value.strip()
        if preserve_newlines
        else " ".join(value.split()).strip()
    )
    if not text:
        if required:
            raise _Unrepairable(f"the plan omits {field}")
        return ""
    if len(text) > limit:
        raise _Unrepairable(f"{field} is longer than the entity allows")
    return text


def _instant(value: Any, *, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise _Unrepairable(f"the plan omits {field}")
    text = _ISO_SUFFIX.sub("", value.strip())
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise _Unrepairable(f"{field} is not an ISO-8601 instant") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _participants(value: Any) -> list[str]:
    if isinstance(value, str):
        parts = re.split(r"[,;]|\band\b", value)
    elif isinstance(value, (list, tuple)):
        parts = [str(item) for item in value]
    else:
        raise _Unrepairable("the plan carries no participants")
    names = [" ".join(part.split()).strip() for part in parts]
    names = [name for name in names if name]
    if not names:
        raise _Unrepairable("the plan carries no participants")
    return names


def _integer(
    value: Any, *, field: str, minimum: int | None, required: bool = True
) -> int:
    if value is None or value == "":
        if required:
            raise _Unrepairable(f"the plan omits {field}")
        return 0
    if isinstance(value, bool):
        raise _Unrepairable(f"{field} is not a count")
    if isinstance(value, int):
        number = value
    elif isinstance(value, float) and value.is_integer():
        number = int(value)
    elif isinstance(value, str):
        cleaned = value.strip().replace(",", "").replace("$", "")
        match = re.fullmatch(r"([0-9]+)(?:\.0+)?", cleaned)
        if match is None:
            raise _Unrepairable(f"{field} is not a count")
        number = int(match.group(1))
    else:
        raise _Unrepairable(f"{field} is not a count")
    if minimum is not None and number < minimum:
        raise _Unrepairable(f"{field} is below its minimum")
    return number


def _boolean(value: Any, *, default: bool) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        text = value.strip().casefold()
        if text in {"true", "yes", "1"}:
            return True
        if text in {"false", "no", "0"}:
            return False
    raise _Unrepairable("reversible is not a boolean")


def _risk(value: Any) -> str:
    if value is None:
        return "medium"
    if not isinstance(value, str):
        raise _Unrepairable("riskLevel is not a word")
    risk = _RISK_ALIASES.get(_key(value))
    if risk is None:
        raise _Unrepairable("riskLevel is not a declared level")
    return risk


def _confidence(value: Any) -> float:
    """Return a number in [0, 1]; a missing score means a complete plan."""
    if value is None or value == "":
        return 0.8
    if isinstance(value, bool):
        raise _Unrepairable("confidence is not a number")
    if isinstance(value, (int, float)):
        number = float(value)
    elif isinstance(value, str):
        text = value.strip().casefold()
        if text in _CONFIDENCE_WORDS:
            return _CONFIDENCE_WORDS[text]
        percent = text.endswith("%")
        try:
            number = float(text.rstrip("%"))
        except ValueError as exc:
            raise _Unrepairable("confidence is not a number") from exc
        if percent:
            number /= 100
    else:
        raise _Unrepairable("confidence is not a number")
    return min(1.0, max(0.0, number))


def _synthesized_description(category: str, parameters: Mapping[str, Any]) -> str:
    """Describe a complete plan whose description the model omitted."""
    if category == "messaging":
        text = f"Send {parameters['subject']} to {parameters['recipient']}."
    elif category == "scheduling":
        text = (
            f"Book {parameters['title']} from {parameters['startsAt']} to "
            f"{parameters['endsAt']}."
        )
    elif category == "purchase":
        text = (
            f"Pay {parameters['merchant']} {parameters['amountCents']} "
            f"{parameters['currency']}."
        )
    else:
        text = f"Share data with {parameters['recipient']} for {parameters['purpose']}."
    return text[:_DESCRIPTION_LIMIT]


def _key(value: Any) -> str:
    return re.sub(r"[^a-z0-9]", "", str(value).casefold())
