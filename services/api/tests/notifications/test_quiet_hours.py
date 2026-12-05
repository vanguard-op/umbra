"""Quiet-hours evaluation (NotificationPreference; Screen 18)."""

from __future__ import annotations

from datetime import datetime

import pytest

from app.notifications.quiet_hours import is_quiet_hours, validate_quiet_window


def _at(hour: int, minute: int = 0, second: int = 0) -> datetime:
    return datetime(2027, 1, 4, hour, minute, second)


@pytest.mark.parametrize(
    ("start", "end"),
    [("22:00", "07:00"), ("00:00", "23:59"), ("09:00", "17:30"), ("22:00:00", "07:00:00")],
)
def test_valid_windows_are_accepted(start: str, end: str) -> None:
    validate_quiet_window(start, end)


@pytest.mark.parametrize(
    ("start", "end"),
    [("22:00", "22:00"), ("24:00", "07:00"), ("7:00", "17:00"), ("22:60", "07:00")],
)
def test_invalid_windows_are_rejected(start: str, end: str) -> None:
    with pytest.raises(ValueError):
        validate_quiet_window(start, end)


def test_same_day_window_is_start_inclusive_and_end_exclusive() -> None:
    window = {"quiet_start": "09:00", "quiet_end": "17:30"}

    assert is_quiet_hours(**window, local_now=_at(9, 0)) is True
    assert is_quiet_hours(**window, local_now=_at(12, 0)) is True
    assert is_quiet_hours(**window, local_now=_at(17, 29, 59)) is True
    assert is_quiet_hours(**window, local_now=_at(17, 30)) is False
    assert is_quiet_hours(**window, local_now=_at(8, 59, 59)) is False


def test_overnight_window_wraps_midnight() -> None:
    window = {"quiet_start": "22:00", "quiet_end": "07:00"}

    assert is_quiet_hours(**window, local_now=_at(22, 0)) is True
    assert is_quiet_hours(**window, local_now=_at(23, 30)) is True
    assert is_quiet_hours(**window, local_now=_at(0, 0)) is True
    assert is_quiet_hours(**window, local_now=_at(6, 59, 59)) is True
    assert is_quiet_hours(**window, local_now=_at(7, 0)) is False
    assert is_quiet_hours(**window, local_now=_at(12, 0)) is False


def test_missing_or_corrupt_window_never_holds() -> None:
    assert (
        is_quiet_hours(quiet_start=None, quiet_end=None, local_now=_at(23, 0)) is False
    )
    assert (
        is_quiet_hours(quiet_start="22:00", quiet_end=None, local_now=_at(23, 0)) is False
    )
    assert (
        is_quiet_hours(quiet_start="nope", quiet_end="07:00", local_now=_at(23, 0))
        is False
    )
