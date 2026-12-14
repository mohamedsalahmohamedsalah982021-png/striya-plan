"""The schedule the plugin actually runs, derived from its own constants.

Summer is the base case. Winter shifts every fixed time one hour earlier,
which is exactly what the plugin does with `shift_time_str(hm, -60)`.
"""

from __future__ import annotations

from .model import (
    BARSAVER_LOGOUT_SUMMER,
    BARSAVER_RETURN_SUMMER,
    MODE_WINTER,
    STYRIA_END_OFFSET,
    STYRIA_ENTRY_OFFSET,
    STYRIA_PREPARE_OFFSET,
    STYRIA_REGISTER_BASE,
)
from .timeutil import shift

__all__ = ["PHASES", "barsaver_windows", "phases", "register_time", "winter_shift"]

PHASES = ("prepare", "register", "entry", "end")


def winter_shift(mode: str) -> int:
    """Minutes every fixed time moves in a given mode."""
    return -60 if mode == MODE_WINTER else 0


def register_time(mode: str) -> str:
    """When registration happens in a mode."""
    return shift(STYRIA_REGISTER_BASE, winter_shift(mode))


def phases(mode: str) -> dict[str, str]:
    """The four Striya times for a mode."""
    base = register_time(mode)
    return {
        "prepare": shift(base, STYRIA_PREPARE_OFFSET),
        "register": base,
        "entry": shift(base, STYRIA_ENTRY_OFFSET),
        "end": shift(base, STYRIA_END_OFFSET),
    }


def barsaver_windows(mode: str) -> dict[str, tuple[tuple[str, str], ...]]:
    """The plugin's hard-coded BarSaver windows for a mode."""
    delta = winter_shift(mode)
    if not delta:
        return {"return": BARSAVER_RETURN_SUMMER, "logout": BARSAVER_LOGOUT_SUMMER}
    return {
        "return": tuple((shift(a, delta), shift(b, delta)) for a, b in BARSAVER_RETURN_SUMMER),
        "logout": tuple((shift(a, delta), shift(b, delta)) for a, b in BARSAVER_LOGOUT_SUMMER),
    }
