"""striya-plan: offline schedule preview and config checks for AutoStriya."""

from __future__ import annotations

from .conditions import ConditionSpec, build_condition, day_id, styria_conditions
from .config import load_bundle
from .egypt import dst_active, dst_window, offset_hours
from .model import Bundle, CharacterConfig, JobSchedule, LampConfig
from .preview import Event, preview
from .profiles import ProfileFile, check_profiles, discover_profiles
from .render import render_issues, render_timeline
from .schedule import barsaver_windows, phases, register_time
from .validate import Issue, validate

__version__ = "0.2.0"

__all__ = [
    "Bundle",
    "ConditionSpec",
    "ProfileFile",
    "CharacterConfig",
    "Event",
    "Issue",
    "JobSchedule",
    "LampConfig",
    "__version__",
    "barsaver_windows",
    "build_condition",
    "check_profiles",
    "day_id",
    "discover_profiles",
    "dst_active",
    "dst_window",
    "load_bundle",
    "offset_hours",
    "phases",
    "preview",
    "register_time",
    "render_issues",
    "render_timeline",
    "styria_conditions",
    "validate",
]
