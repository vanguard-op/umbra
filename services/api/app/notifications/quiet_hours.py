"""Quiet-hours evaluation in the owner's IANA time zone (NotificationPreference; Screen 18).

``quietStart`` and ``quietEnd`` are local wall-clock times in 24-hour ``HH:MM`` or
``HH:MM:SS`` form. The window may wrap midnight (``22:00`` to ``07:00``), because a
quiet period is normally overnight.

``User.timeZone`` is the single source of local time (``docs/Umbra/schema.md``).
Evaluation converts a server instant into that zone, so the process clock's own
zone is never consulted. The start is inclusive and the end exclusive; equal
bounds mean no window.

A daylight-saving change follows the specification: a local boundary skipped by a
forward jump is read at the first valid minute after the gap, and a boundary
repeated by a backward jump is read at its first occurrence. Resolving boundaries
to instants keeps an overnight window from resuming during the repeated hour.
"""

from __future__ import annotations

import re
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

_CLOCK_PATTERN = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?$")

# No real zone skips more than a day; bound the search for the first valid minute.
_MAX_SKIP = timedelta(days=2)


def validate_quiet_window(start: str, end: str) -> None:
    """Reject a malformed quiet-hours window.

    Equal bounds are valid: the window is empty and no quiet period applies.

    Raises:
        ValueError: a boundary is not a local clock time.
    """
    if not _CLOCK_PATTERN.match(start) or not _CLOCK_PATTERN.match(end):
        raise ValueError("quiet hours must use HH:MM or HH:MM:SS")


def _seconds_of_day(value: str) -> int:
    parts = value.split(":")
    hours = int(parts[0])
    minutes = int(parts[1])
    seconds = int(parts[2]) if len(parts) == 3 else 0
    return hours * 3600 + minutes * 60 + seconds


def _zone(time_zone: str) -> ZoneInfo | None:
    """Resolve the owner's IANA zone; an unknown zone applies no quiet period."""
    try:
        return ZoneInfo(time_zone)
    except (ValueError, ZoneInfoNotFoundError):
        return None


def _is_valid_local(naive: datetime, zone: ZoneInfo) -> bool:
    """Whether ``naive`` exists in ``zone`` and resolves back to itself.

    ``fold=0`` selects the first occurrence of a repeated local time, which is
    also the occurrence the specification reads.
    """
    local = naive.replace(tzinfo=zone)
    return local.astimezone(UTC).astimezone(zone).replace(tzinfo=None) == naive


def _resolve_local(day: date, seconds_of_day: int, zone: ZoneInfo) -> datetime:
    """Resolve a local wall-clock boundary to an instant in UTC.

    A skipped clock time advances to the first valid minute after the gap; a
    repeated clock time stays at its first occurrence.
    """
    hours, remainder = divmod(seconds_of_day, 3600)
    minutes, seconds = divmod(remainder, 60)
    naive = datetime.combine(day, time(hours, minutes, seconds))
    while not _is_valid_local(naive, zone):
        naive += timedelta(minutes=1)
        if naive - datetime.combine(day, time()) > _MAX_SKIP:
            raise ValueError("no valid local time after the daylight-saving gap")
    return naive.replace(tzinfo=zone, fold=0).astimezone(UTC)


def _window(
    day: date, start_seconds: int, end_seconds: int, zone: ZoneInfo
) -> tuple[datetime, datetime] | None:
    """Return the window that starts on ``day`` as UTC instants."""
    if start_seconds == end_seconds:
        return None
    start = _resolve_local(day, start_seconds, zone)
    end_day = day + timedelta(days=1) if start_seconds > end_seconds else day
    end = _resolve_local(end_day, end_seconds, zone)
    return start, end


def is_quiet_hours(
    *,
    quiet_start: str | None,
    quiet_end: str | None,
    time_zone: str,
    now: datetime,
) -> bool:
    """Return whether the instant ``now`` falls inside the owner's quiet window.

    ``now`` is a server instant and ``time_zone`` is the owner's stored IANA
    identifier. A missing boundary, malformed stored value, unknown zone, or
    equal bounds means no quiet period, so corrupt data never silently suppresses
    every notification.
    """
    if not quiet_start or not quiet_end:
        return False
    try:
        start_seconds = _seconds_of_day(quiet_start)
        end_seconds = _seconds_of_day(quiet_end)
    except (IndexError, ValueError):
        return False
    if start_seconds == end_seconds:
        return False

    zone = _zone(time_zone)
    if zone is None:
        return False

    instant = now if now.tzinfo is not None else now.replace(tzinfo=UTC)
    local_day = instant.astimezone(zone).date()
    # An overnight window may have started on the previous local day.
    for day in (local_day, local_day - timedelta(days=1)):
        window = _window(day, start_seconds, end_seconds, zone)
        if window is not None and window[0] <= instant < window[1]:
            return True
    return False


__all__ = ["is_quiet_hours", "validate_quiet_window"]
