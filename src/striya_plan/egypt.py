"""Egypt wall-clock time and daylight saving.

Egypt runs DST from the last Friday of April until the last Thursday of
October. AutoStriya encodes the same rule to decide whether its winter
schedule (everything one hour earlier) is active, so this module mirrors the
plugin's rule and can cross-check it against the system timezone database.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta

try:  # pragma: no cover - depends on the host's tz database
    from zoneinfo import ZoneInfo

    CAIRO = ZoneInfo("Africa/Cairo")
except Exception:  # pragma: no cover
    CAIRO = None

__all__ = ["CAIRO", "DSTWindow", "dst_active", "dst_window", "offset_hours", "system_offset_hours"]

_MONTH_NAMES = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


@dataclass(frozen=True, slots=True)
class DSTWindow:
    """The DST period for one year, as Cairo wall-clock dates."""

    year: int
    start: date
    end: date

    def contains(self, day: date) -> bool:
        return self.start <= day < self.end

    def label(self) -> str:
        start = f"{self.start.day} {_MONTH_NAMES[self.start.month - 1]}"
        end = f"{self.end.day} {_MONTH_NAMES[self.end.month - 1]}"
        return f"{start} to {end}"


def _last_weekday(year: int, month: int, weekday: int) -> date:
    """Last given weekday (Monday=0) of a month."""
    last = date(year, 12, 31) if month == 12 else date(year, month + 1, 1) - timedelta(days=1)
    return last - timedelta(days=(last.weekday() - weekday) % 7)


def dst_window(year: int) -> DSTWindow:
    """Egypt's DST window for a year: last Friday of April to last Thursday of October."""
    start = _last_weekday(year, 4, 4)
    end = _last_weekday(year, 10, 3) + timedelta(days=1)
    return DSTWindow(year=year, start=start, end=end)


def dst_active(moment: date | datetime) -> bool:
    """Whether Egypt is on summer time on a given date."""
    day = moment.date() if isinstance(moment, datetime) else moment
    return dst_window(day.year).contains(day)


def offset_hours(moment: date | datetime) -> int:
    """Cairo's UTC offset by the rule: +3 in summer, +2 in winter."""
    return 3 if dst_active(moment) else 2


def system_offset_hours(moment: datetime) -> int | None:
    """Cairo's offset from the system tz database, or None if unavailable."""
    if CAIRO is None:  # pragma: no cover
        return None
    try:
        aware = moment.replace(tzinfo=CAIRO)
        delta = aware.utcoffset()
    except Exception:  # pragma: no cover
        return None
    return None if delta is None else int(delta.total_seconds() // 3600)
