"""The configuration model, mirroring the files AutoStriya writes.

Field names and defaults come from the plugin's own loaders: the per-character
JSON under `AutoStyria/`, `AutoStyria_JobSchedule.json`, `AutoStyria_LampConfig.json`
and the plain-text `AutoParty_ScheduleMode.txt` override.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

__all__ = [
    "BARSAVER_LOGOUT_SUMMER",
    "BARSAVER_RETURN_SUMMER",
    "DEFAULTS",
    "MODE_AUTO",
    "MODE_SUMMER",
    "MODE_WINTER",
    "MODES",
    "PLUGIN_DEFAULTS",
    "STYRIA_ENTRY_OFFSET",
    "STYRIA_END_OFFSET",
    "STYRIA_PREPARE_OFFSET",
    "STYRIA_REGISTER_BASE",
    "WEEKDAYS",
    "Bundle",
    "CharacterConfig",
    "JobSchedule",
    "LampConfig",
]

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
MODES = ("summer", "winter", "auto")
MODE_SUMMER = "summer"
MODE_WINTER = "winter"
MODE_AUTO = "auto"

# Times the plugin uses before the winter shift, and the offsets it derives.
STYRIA_REGISTER_BASE = "00:00"
STYRIA_PREPARE_OFFSET = -5
STYRIA_ENTRY_OFFSET = 46
STYRIA_END_OFFSET = 65

# Hard-coded BarSaver windows in the plugin (summer values; winter is -60 min).
BARSAVER_RETURN_SUMMER = (("01:48", "01:53"), ("08:58", "09:05"))
BARSAVER_LOGOUT_SUMMER = (("01:52", "01:59"), ("09:03", "09:15"))

PLUGIN_DEFAULTS = {
    "job_start_hm": "22:00",
    "return_n_hm": "17:00",
    "lamp_start_hm": "18:00",
    "lamp_end_hm": "19:00",
    "lamp_cutoff_hm": "21:30",
    "register_at": STYRIA_REGISTER_BASE,
}

#: Plugin default when no mode file exists: winter.
DEFAULTS = {"mode": MODE_WINTER, "days": {day: day in ("Friday", "Saturday") for day in WEEKDAYS}}


@dataclass(frozen=True, slots=True)
class CharacterConfig:
    """One character's Striya settings, from its own JSON file."""

    server: str
    name: str
    days: dict[str, bool] = field(default_factory=dict)
    days_explicit: bool = True
    register_at: str = STYRIA_REGISTER_BASE
    plugin_disabled: bool = False
    allow_register: bool = True
    auto_claim_rewards: bool = True
    disconnect_after: bool = False
    ignore_job_item: bool = False
    return_to_job: bool = False
    extra_keys: tuple[str, ...] = ()
    source: str = ""

    @property
    def active_days(self) -> tuple[str, ...]:
        return tuple(day for day in WEEKDAYS if self.days.get(day))

    def effective_days(self, mode: str) -> tuple[str, ...]:
        """Days this character actually registers on, given the schedule mode.

        When no day is checked the plugin does not skip the week: it falls back
        to Friday/Saturday in winter and Saturday/Sunday in summer, because the
        winter session starts late enough to cross midnight.
        """
        if self.days_explicit:
            return self.active_days
        return ("Friday", "Saturday") if mode == MODE_WINTER else ("Saturday", "Sunday")

    @property
    def label(self) -> str:
        return f"{self.server}/{self.name}"


@dataclass(frozen=True, slots=True)
class JobSchedule:
    """The N <-> Job daily split."""

    enabled: bool = False
    job_start_hm: str = PLUGIN_DEFAULTS["job_start_hm"]
    return_n_hm: str = PLUGIN_DEFAULTS["return_n_hm"]


@dataclass(frozen=True, slots=True)
class LampConfig:
    """Genie's Lamp daily window."""

    enabled: bool = True
    start_hm: str = PLUGIN_DEFAULTS["lamp_start_hm"]
    end_hm: str = PLUGIN_DEFAULTS["lamp_end_hm"]
    hard_cutoff_hm: str = PLUGIN_DEFAULTS["lamp_cutoff_hm"]


@dataclass(frozen=True, slots=True)
class Bundle:
    """Everything read from one phBot config directory."""

    root: Path
    mode_raw: str = ""
    mode: str = MODE_WINTER
    job: JobSchedule = field(default_factory=JobSchedule)
    lamp: LampConfig = field(default_factory=LampConfig)
    characters: tuple[CharacterConfig, ...] = ()
    files: dict[str, str] = field(default_factory=dict)
    problems: tuple[str, ...] = ()

    @property
    def mode_label(self) -> str:
        if self.mode == MODE_AUTO:
            return "auto (follows Egypt DST)"
        if self.mode == MODE_SUMMER:
            return "summer (base times)"
        return "winter (times shifted one hour earlier)"
