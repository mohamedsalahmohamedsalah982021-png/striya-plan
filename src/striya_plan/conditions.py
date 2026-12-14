"""Build phBot condition blocks from a schedule spec.

phBot stores a condition as `{"Enabled": bool, "if": [...], "then": [...]}`.
Time comparisons use `if: 47` with `op: 1` (at or after) and `op: 4` (at or
before). Weekdays use `if: 75..81` with `op: 2`, Monday being 75 and Sunday 81.

Winter is the part that gets re-reasoned every season, so it lives here once:
the plugin anchors a winter session on the *previous* day (`75` wraps to `81`)
and shifts every time by `-60`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from .model import MODE_WINTER, WEEKDAYS
from .schedule import phases
from .timeutil import shift

__all__ = [
    "DAY_ID_BASE",
    "OP_DAY",
    "OP_TIME_FROM",
    "OP_TIME_TO",
    "TIME_CONDITION",
    "ConditionSpec",
    "build_condition",
    "day_condition",
    "day_id",
    "styria_conditions",
    "time_condition",
    "to_json",
]

DAY_ID_BASE = 75
TIME_CONDITION = 47
OP_TIME_FROM = 1
OP_DAY = 2
OP_TIME_TO = 4


def day_id(weekday_index: int, mode: str) -> int:
    """The phBot day id for a weekday (0 = Monday) in a given schedule mode.

    In winter the session starts the evening before, so the condition carries
    the previous day's id: Friday becomes Thursday, and Monday wraps to Sunday.
    """
    if not 0 <= weekday_index <= 6:
        raise ValueError("weekday_index must be 0..6")
    if mode == MODE_WINTER:
        return DAY_ID_BASE + ((weekday_index - 1) % 7)
    return DAY_ID_BASE + weekday_index


def time_condition(hm: str, op: int) -> dict[str, object]:
    """A time comparison condition entry."""
    return {"if": TIME_CONDITION, "op": op, "value_1": hm, "value_2": ""}


def day_condition(weekday_index: int, mode: str) -> dict[str, object]:
    """A weekday condition entry."""
    return {"if": day_id(weekday_index, mode), "op": OP_DAY, "value_1": "", "value_2": ""}


@dataclass(frozen=True, slots=True)
class ConditionSpec:
    """One condition block to build."""

    name: str
    mode: str
    start_hm: str
    end_hm: str
    weekdays: tuple[int, ...] = ()
    then: tuple[dict[str, object], ...] = field(default_factory=tuple)
    enabled: bool = True

    def build(self) -> dict[str, object]:
        conditions: list[dict[str, object]] = [day_condition(day, self.mode) for day in self.weekdays]
        conditions.append(time_condition(self.start_hm, OP_TIME_FROM))
        conditions.append(time_condition(self.end_hm, OP_TIME_TO))
        return {"Enabled": self.enabled, "if": conditions, "then": [dict(action) for action in self.then]}


def build_condition(spec: ConditionSpec) -> dict[str, object]:
    """Build one condition block."""
    return spec.build()


#: Window lengths the plugin uses for each phase, in minutes after its start.
PHASE_WINDOWS = {
    "prepare": 40,  # prepare time until register + 35
    "register": 40,
    "entry": 12,
    "end": 15,  # builder default, not a claim about the plugin
}


def styria_conditions(mode: str, weekdays: tuple[int, ...] = (4, 5)) -> list[dict[str, object]]:
    """The four Striya condition blocks for a mode and a set of weekdays."""
    times = phases(mode)
    windows = {
        "prepare": (times["prepare"], shift(times["register"], 35)),
        "register": (times["register"], shift(times["register"], 40)),
        "entry": (times["entry"], shift(times["entry"], 12)),
        "end": (times["end"], shift(times["end"], PHASE_WINDOWS["end"])),
    }
    return [
        build_condition(ConditionSpec(name=name, mode=mode, start_hm=start, end_hm=end, weekdays=weekdays))
        for name, (start, end) in windows.items()
    ]


def to_json(blocks: list[dict[str, object]]) -> str:
    """Stable JSON rendering, used for golden files."""
    return json.dumps(blocks, ensure_ascii=False, indent=2) + "\n"


def weekday_names(weekdays: tuple[int, ...]) -> tuple[str, ...]:
    """Names for a tuple of weekday indexes."""
    return tuple(WEEKDAYS[index] for index in weekdays)
