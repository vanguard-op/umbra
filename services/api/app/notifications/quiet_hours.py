"""Local quiet-hours evaluation (NotificationPreference; Screen 18).

``quietStart`` and ``quietEnd`` are local clock times in 24-hour ``HH:MM`` or
``HH:MM:SS`` form. The window may wrap midnight (``22:00`` to ``07:00``), because a
quiet period is normally overnight.

The owner's local clock is supplied by the caller. ``docs/Umbra/schema.md``
declares no timezone column, so this module never guesses one or reads the
process clock for local time; a caller that cannot resolve a timezone passes UTC
explicitly. Evaluation is a pure function of the stored window and that clock.
"""

from __future__ import annotations

import re
from datetime import datetime

_CLOCK_PATTERN = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?$")


def validate_quiet_window(start: str, end: str) -> None:
    """Reject a malformed or empty quiet-hours window.

    Raises:
        ValueError: a boundary is not a local clock time, or both boundaries name
            the same instant.
    """
    if not _CLOCK_PATTERN.match(start) or not _CLOCK_PATTERN.match(end):
        raise ValueError("quiet hours must use HH:MM or HH:MM:SS")
    if start == end:
        raise ValueError("quiet hours must name a window")


def _seconds_of_day(value: str) -> int:
    parts = value.split(":")
    hours = int(parts[0])
    minutes = int(parts[1])
    seconds = int(parts[2]) if len(parts) == 3 else 0
    return hours * 3600 + minutes * 60 + seconds


def is_quiet_hours(
    *,
    quiet_start: str | None,
    quiet_end: str | None,
    local_now: datetime,
) -> bool:
    """Return whether ``local_now`` falls inside the owner's quiet window.

    The start is inclusive and the end exclusive. A missing boundary or a
    malformed stored value means no quiet period, so corrupt data never silently
    suppresses every notification.
    """
    if not quiet_start or not quiet_end:
        return False
    try:
        start = _seconds_of_day(quiet_start)
        end = _seconds_of_day(quiet_end)
    except (IndexError, ValueError):
        return False
    if start == end:
        return False

    moment = local_now.hour * 3600 + local_now.minute * 60 + local_now.second
    if start < end:
        return start <= moment < end
    # The window wraps midnight: it runs from start to the end of the day and
    # again from midnight to end.
    return moment >= start or moment < end


__all__ = ["is_quiet_hours", "validate_quiet_window"]
