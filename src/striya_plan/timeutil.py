"""Clock arithmetic for wall-clock schedule times.

AutoStriya stores times as "HH:MM" strings in local wall-clock time, and its
windows wrap past midnight (a job window can start at 22:00 and end at 17:00
the next day). Everything here works in minutes since midnight so wrap-around
is a single comparison rather than a special case.
"""

from __future__ import annotations

DAY_MINUTES = 24 * 60

__all__ = [
    "DAY_MINUTES",
    "format_duration",
    "hm_to_minutes",
    "in_window",
    "minutes_to_hm",
    "shift",
    "window_minutes",
]


def hm_to_minutes(value: object) -> int | None:
    """Parse "H:MM" or "HH:MM" into minutes since midnight, or None."""
    text = str(value or "").strip()
    if len(text) not in (4, 5) or text.count(":") != 1:
        return None
    hours, _, minutes = text.partition(":")
    if not (hours.isdigit() and minutes.isdigit()):
        return None
    hour, minute = int(hours), int(minutes)
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None
    return hour * 60 + minute


def minutes_to_hm(total: int) -> str:
    """Format minutes since midnight as HH:MM, wrapping across days."""
    value = int(total) % DAY_MINUTES
    return f"{value // 60:02d}:{value % 60:02d}"


def shift(hm: str, delta_minutes: int) -> str:
    """Move a wall-clock time by a number of minutes, wrapping at midnight."""
    base = hm_to_minutes(hm)
    if base is None:
        raise ValueError(f"not a valid HH:MM time: {hm!r}")
    return minutes_to_hm(base + int(delta_minutes))


def in_window(current: str, start: str, end: str) -> bool:
    """Whether a time falls inside a window that may wrap past midnight."""
    now, first, last = hm_to_minutes(current), hm_to_minutes(start), hm_to_minutes(end)
    if now is None or first is None or last is None:
        return False
    if first == last:
        return True
    if last < first:
        return now >= first or now <= last
    return first <= now <= last


def window_minutes(start: str, end: str) -> int:
    """Length of a window in minutes, counting a wrap past midnight."""
    first, last = hm_to_minutes(start), hm_to_minutes(end)
    if first is None or last is None:
        raise ValueError(f"not valid HH:MM times: {start!r}, {end!r}")
    return (last - first) % DAY_MINUTES or DAY_MINUTES


def format_duration(minutes: int) -> str:
    """Format a duration as 3h, 3h05m or 45m."""
    hours, rest = divmod(int(minutes), 60)
    if hours and rest:
        return f"{hours}h{rest:02d}m"
    if hours:
        return f"{hours}h"
    return f"{rest}m"
