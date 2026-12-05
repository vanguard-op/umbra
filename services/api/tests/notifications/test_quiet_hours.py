"""Quiet-hours evaluation in the owner time zone (NotificationPreference; Screen 18)."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from app.notifications.quiet_hours import is_quiet_hours, validate_quiet_window


def _utc(
    year: int,
    month: int,
    day: int,
    hour: int = 0,
    minute: int = 0,
    second: int = 0,
) -> datetime:
    return datetime(year, month, day, hour, minute, second, tzinfo=UTC)


@pytest.mark.parametrize(
    ("start", "end"),
    [
        ("22:00", "07:00"),
        ("00:00", "23:59"),
        ("09:00", "17:30"),
        ("22:00:00", "07:00:00"),
        ("22:00", "22:00"),
    ],
)
def test_valid_windows_are_accepted(start: str, end: str) -> None:
    validate_quiet_window(start, end)


@pytest.mark.parametrize(
    ("start", "end"),
    [("24:00", "07:00"), ("7:00", "17:00"), ("22:60", "07:00")],
)
def test_invalid_windows_are_rejected(start: str, end: str) -> None:
    with pytest.raises(ValueError):
        validate_quiet_window(start, end)


def test_same_day_window_is_start_inclusive_and_end_exclusive() -> None:
    window = {
        "quiet_start": "09:00",
        "quiet_end": "17:30",
        "time_zone": "Europe/Berlin",
    }

    # Berlin is UTC+1 on 4 January.
    assert is_quiet_hours(**window, now=_utc(2027, 1, 4, 8, 0)) is True
    assert is_quiet_hours(**window, now=_utc(2027, 1, 4, 11, 0)) is True
    assert is_quiet_hours(**window, now=_utc(2027, 1, 4, 16, 29, 59)) is True
    assert is_quiet_hours(**window, now=_utc(2027, 1, 4, 16, 30)) is False
    assert is_quiet_hours(**window, now=_utc(2027, 1, 4, 7, 59, 59)) is False


def test_overnight_window_wraps_midnight() -> None:
    window = {
        "quiet_start": "22:00",
        "quiet_end": "07:00",
        "time_zone": "Europe/Berlin",
    }

    assert is_quiet_hours(**window, now=_utc(2027, 1, 4, 21, 0)) is True
    assert is_quiet_hours(**window, now=_utc(2027, 1, 4, 22, 30)) is True
    assert is_quiet_hours(**window, now=_utc(2027, 1, 4, 23, 0)) is True
    assert is_quiet_hours(**window, now=_utc(2027, 1, 5, 5, 59, 59)) is True
    assert is_quiet_hours(**window, now=_utc(2027, 1, 5, 6, 0)) is False
    assert is_quiet_hours(**window, now=_utc(2027, 1, 5, 11, 0)) is False


def test_the_owner_zone_selects_the_local_clock() -> None:
    window = {"quiet_start": "22:00", "quiet_end": "07:00"}
    moment = _utc(2027, 1, 4, 22, 30)

    # 23:30 in Berlin, 17:30 in New York.
    assert is_quiet_hours(**window, time_zone="Europe/Berlin", now=moment) is True
    assert is_quiet_hours(**window, time_zone="America/New_York", now=moment) is False


def test_equal_bounds_mean_no_window() -> None:
    window = {
        "quiet_start": "22:00",
        "quiet_end": "22:00",
        "time_zone": "Europe/Berlin",
    }

    assert is_quiet_hours(**window, now=_utc(2027, 1, 4, 21, 0)) is False
    assert is_quiet_hours(**window, now=_utc(2027, 1, 4, 23, 0)) is False


def test_spring_forward_gap_reads_the_first_valid_minute() -> None:
    # America/New_York, 14 March 2027: 02:00 EST jumps to 03:00 EDT.
    # 02:30 is skipped and reads as 03:00, so the window starts at 03:00 EDT.
    window = {
        "quiet_start": "02:30",
        "quiet_end": "04:00",
        "time_zone": "America/New_York",
    }

    assert is_quiet_hours(**window, now=_utc(2027, 3, 14, 6, 59, 59)) is False
    assert is_quiet_hours(**window, now=_utc(2027, 3, 14, 7, 0)) is True
    assert is_quiet_hours(**window, now=_utc(2027, 3, 14, 7, 15)) is True
    assert is_quiet_hours(**window, now=_utc(2027, 3, 14, 8, 0)) is False


def test_overnight_window_ends_at_the_first_valid_minute_after_a_gap() -> None:
    # 23:00 to 02:30; the skipped 02:30 end reads as 03:00 EDT.
    window = {
        "quiet_start": "23:00",
        "quiet_end": "02:30",
        "time_zone": "America/New_York",
    }

    assert is_quiet_hours(**window, now=_utc(2027, 3, 14, 4, 0)) is True
    assert is_quiet_hours(**window, now=_utc(2027, 3, 14, 6, 59, 59)) is True
    assert is_quiet_hours(**window, now=_utc(2027, 3, 14, 7, 0)) is False


def test_fall_back_repeated_end_reads_its_first_occurrence() -> None:
    # America/New_York, 7 November 2027: 02:00 EDT falls back to 01:00 EST.
    # The 01:30 end reads at the first 01:30 (EDT), so the window does not
    # resume during the repeated hour.
    window = {
        "quiet_start": "22:00",
        "quiet_end": "01:30",
        "time_zone": "America/New_York",
    }

    assert is_quiet_hours(**window, now=_utc(2027, 11, 7, 4, 0)) is True
    assert is_quiet_hours(**window, now=_utc(2027, 11, 7, 5, 29, 59)) is True
    assert is_quiet_hours(**window, now=_utc(2027, 11, 7, 5, 30)) is False
    # 06:00 UTC is the second 01:00, but the window ended an hour earlier.
    assert is_quiet_hours(**window, now=_utc(2027, 11, 7, 6, 0)) is False


def test_fall_back_repeated_start_reads_its_first_occurrence() -> None:
    # 01:00 to 01:30; both boundaries read at their first occurrence (EDT).
    window = {
        "quiet_start": "01:00",
        "quiet_end": "01:30",
        "time_zone": "America/New_York",
    }

    assert is_quiet_hours(**window, now=_utc(2027, 11, 7, 4, 59, 59)) is False
    assert is_quiet_hours(**window, now=_utc(2027, 11, 7, 5, 0)) is True
    assert is_quiet_hours(**window, now=_utc(2027, 11, 7, 5, 30)) is False
    assert is_quiet_hours(**window, now=_utc(2027, 11, 7, 6, 0)) is False


def test_missing_or_corrupt_window_never_holds() -> None:
    moment = _utc(2027, 1, 4, 23, 0)

    assert (
        is_quiet_hours(
            quiet_start=None,
            quiet_end=None,
            time_zone="Europe/Berlin",
            now=moment,
        )
        is False
    )
    assert (
        is_quiet_hours(
            quiet_start="22:00",
            quiet_end=None,
            time_zone="Europe/Berlin",
            now=moment,
        )
        is False
    )
    assert (
        is_quiet_hours(
            quiet_start="nope",
            quiet_end="07:00",
            time_zone="Europe/Berlin",
            now=moment,
        )
        is False
    )
    assert (
        is_quiet_hours(
            quiet_start="22:00",
            quiet_end="07:00",
            time_zone="Mars/Olympus",
            now=moment,
        )
        is False
    )
