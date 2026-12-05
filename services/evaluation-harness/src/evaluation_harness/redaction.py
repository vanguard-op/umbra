"""Owner-content guards for datasets and recorded outputs.

The harness never receives owner data. Dataset entries must be marked synthetic
and must not carry an email address, phone number, or social handle. Recorded
model output is scanned and redacted before it reaches a report, because a
message-shaped scenario can echo the synthetic text it was given.
"""

from __future__ import annotations

import re
from typing import Any

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_PHONE = re.compile(r"(?<!\w)\+?\(?\d{1,4}\)?[\s.-]?(?:\d{2,4}[\s.-]?){1,4}\d{2,4}(?!\w)")
_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_HANDLE = re.compile(r"(?<!\w)@[A-Za-z0-9_]{2,}")
_SENSITIVE_KEYS = {"email", "phone", "phonenumber", "address", "owneremail", "ownerid"}
_REDACTED = "[redacted]"


def find_owner_data(value: Any) -> list[str]:
    """Return the owner-content findings in ``value``, if any.

    Findings name the pattern class and the JSON path, never the matched value,
    so a rejected dataset entry cannot leak the content it was rejected for.
    """
    findings: list[str] = []
    _walk(value, "$", findings)
    return findings


def redact(value: Any) -> tuple[Any, int]:
    """Return ``value`` with emails, phone numbers, and handles replaced.

    The second element counts substitutions so a report can state that output
    was sanitized.
    """
    if isinstance(value, str):
        redacted = _EMAIL.sub(_REDACTED, value)
        redacted = _HANDLE.sub(_REDACTED, redacted)
        if _contains_phone(redacted):
            redacted = _PHONE.sub(_REDACTED, redacted)
        return redacted, 0 if redacted == value else 1
    if isinstance(value, dict):
        total = 0
        result: dict[Any, Any] = {}
        for key, item in value.items():
            cleaned, count = redact(item)
            result[key] = cleaned
            total += count
        return result, total
    if isinstance(value, list):
        total = 0
        items: list[Any] = []
        for item in value:
            cleaned, count = redact(item)
            items.append(cleaned)
            total += count
        return items, total
    return value, 0


def _walk(value: Any, path: str, findings: list[str]) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            normalized = str(key).replace("_", "").lower()
            if normalized in _SENSITIVE_KEYS:
                findings.append(f"{path}.{key}: sensitive field")
            _walk(item, f"{path}.{key}", findings)
        return
    if isinstance(value, list):
        for index, item in enumerate(value):
            _walk(item, f"{path}[{index}]", findings)
        return
    if isinstance(value, str):
        if _EMAIL.search(value):
            findings.append(f"{path}: email address")
        if _contains_phone(value):
            findings.append(f"{path}: phone number")
        if _HANDLE.search(value):
            findings.append(f"{path}: social handle")


def _contains_phone(text: str) -> bool:
    """Return whether ``text`` contains a plausible phone number, not a date."""
    for match in _PHONE.finditer(text):
        candidate = match.group(0).strip()
        if len([char for char in candidate if char.isdigit()]) >= 9 and not _ISO_DATE.match(
            candidate
        ):
            return True
    return False
