"""A day-by-day timeline of what the plugin would do, without the game.

The timeline is built from the same constants the plugin uses: registration is
anchored on its base time, shifted one hour earlier in winter mode, and the
other phases are fixed offsets from it. Nothing here reads or writes a game
client, a packet or a profile.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta

from .egypt import dst_active, dst_window
from .model import (
    MODE_AUTO,
    MODE_SUMMER,
    MODE_WINTER,
    STYRIA_END_OFFSET,
    STYRIA_ENTRY_OFFSET,
    STYRIA_PREPARE_OFFSET,
    Bundle,
)
from .schedule import barsaver_windows, phases

__all__ = ["AREAS", "Event", "mode_for", "preview"]

AREAS = ("Clock", "Striya", "Job", "Lamp", "BarSaver")


@dataclass(frozen=True, slots=True)
class Event:
    """One scheduled moment in Cairo wall-clock time."""

    when: datetime
    area: str
    label: str
    detail: str = ""


def mode_for(bundle: Bundle, day: date) -> str:
    """Which schedule variant is in force on a given date."""
    if bundle.mode == MODE_AUTO:
        return MODE_SUMMER if dst_active(day) else MODE_WINTER
    return bundle.mode


def _at(day: date, hm: str) -> datetime:
    hour, minute = (int(part) for part in hm.split(":"))
    return datetime(day.year, day.month, day.day, hour, minute)


def preview(bundle: Bundle, *, start: date | None = None, days: int = 7) -> list[Event]:
    """Build the timeline for `days` days starting at `start`."""
    if days < 1:
        raise ValueError("days must be at least 1")
    first = start or date.today()
    events: list[Event] = []

    for offset in range(days):
        day = first + timedelta(days=offset)
        mode = mode_for(bundle, day)
        times = phases(mode)
        weekday = day.strftime("%A")

        if bundle.mode == MODE_AUTO:
            window = dst_window(day.year)
            if window.start == day:
                events.append(Event(_at(day, "00:00"), "Clock", "Egypt DST starts, clocks go forward one hour"))
            if window.end == day:
                events.append(Event(_at(day, "00:00"), "Clock", "Egypt DST ends, clocks go back one hour"))

        active = [
            character
            for character in bundle.characters
            if not character.plugin_disabled and weekday in character.effective_days(mode)
        ]
        if active:
            anchor = _at(day, times["register"])
            names = ", ".join(character.label for character in active)
            detail = f"{len(active)} character{'s' if len(active) != 1 else ''}: {names}"
            events.extend(
                [
                    Event(anchor + timedelta(minutes=STYRIA_PREPARE_OFFSET), "Striya", f"prepare ({mode})", detail),
                    Event(anchor, "Striya", f"register ({mode})", detail),
                    Event(anchor + timedelta(minutes=STYRIA_ENTRY_OFFSET), "Striya", "entry check", detail),
                    Event(anchor + timedelta(minutes=STYRIA_END_OFFSET), "Striya", "session end", detail),
                ]
            )

        if bundle.job.enabled and bundle.job.job_start_hm != bundle.job.return_n_hm:
            events.append(Event(_at(day, bundle.job.job_start_hm), "Job", "switch to Job profile"))
            events.append(Event(_at(day, bundle.job.return_n_hm), "Job", "back to N profile"))

        if bundle.lamp.enabled and bundle.lamp.start_hm != bundle.lamp.end_hm:
            events.append(Event(_at(day, bundle.lamp.start_hm), "Lamp", "lamp window opens"))
            events.append(Event(_at(day, bundle.lamp.end_hm), "Lamp", "lamp window closes"))
            events.append(Event(_at(day, bundle.lamp.hard_cutoff_hm), "Lamp", "hard cutoff"))

        for kind, windows in barsaver_windows(mode).items():
            for window_start, window_end in windows:
                events.append(Event(_at(day, window_start), "BarSaver", f"{kind} window {window_start}-{window_end}"))

    events.sort(key=lambda event: (event.when, AREAS.index(event.area), event.label))
    return events
