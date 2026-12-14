"""Checks over a loaded configuration.

The checker does not decide what the user should run. It reports what is
inconsistent or risky, and separates errors (the plugin would misbehave) from
observations (this is legal but worth knowing).
"""

from __future__ import annotations

from dataclasses import dataclass

from .model import MODE_AUTO, MODE_SUMMER, MODE_WINTER, WEEKDAYS, Bundle
from .schedule import barsaver_windows, phases
from .timeutil import DAY_MINUTES, format_duration, hm_to_minutes, in_window, window_minutes

__all__ = ["Issue", "validate", "styria_span"]

SEVERITIES = ("error", "warning", "info")


@dataclass(frozen=True, slots=True)
class Issue:
    """One finding."""

    code: str
    severity: str
    where: str
    message: str


def styria_span(mode: str) -> tuple[str, str]:
    """The full Striya block, from prepare to end."""
    times = phases(mode)
    return times["prepare"], times["end"]


def _segments(start: str, end: str) -> list[tuple[int, int]]:
    """Split a possibly-wrapping window into plain minute intervals."""
    first, last = hm_to_minutes(start), hm_to_minutes(end)
    if first is None or last is None:
        return []
    if first == last:
        return [(0, DAY_MINUTES)]
    if last > first:
        return [(first, last)]
    return [(first, DAY_MINUTES), (0, last)]


def _overlaps(a_start: str, a_end: str, b_start: str, b_end: str) -> bool:
    """Whether two possibly-wrapping windows share any minute."""
    return any(
        max(a_from, b_from) < min(a_to, b_to)
        for a_from, a_to in _segments(a_start, a_end)
        for b_from, b_to in _segments(b_start, b_end)
    )


def validate(bundle: Bundle, *, config_dir: str | None = None, bot_root: str | None = None) -> list[Issue]:
    """Check one bundle and return every finding.

    When `config_dir` and `bot_root` are given, the profile files on disk and the
    scripts they reference are checked as well.
    """
    issues: list[Issue] = []

    for problem in bundle.problems:
        issues.append(Issue("CFG001", "error", problem.split(":")[0], problem))

    if bundle.files.get("AutoParty_ScheduleMode.txt") == "missing":
        issues.append(
            Issue(
                "MODE001",
                "info",
                "schedule mode",
                "no mode override file, so the plugin runs its default: winter (one hour earlier)",
            )
        )
    elif bundle.mode_raw and bundle.mode_raw not in ("summer", "winter", "auto", "auto_dst"):
        issues.append(
            Issue("MODE002", "warning", "schedule mode", f"unrecognised mode text {bundle.mode_raw!r}, winter is used")
        )

    if not bundle.characters:
        issues.append(
            Issue(
                "CHAR001", "warning", "AutoStyria/", "no per-character configs found, so no Striya session is scheduled"
            )
        )

    job = bundle.job
    if not job.enabled:
        issues.append(Issue("JOB001", "info", "job schedule", "the N/Job schedule is disabled"))
    elif job.job_start_hm == job.return_n_hm:
        issues.append(
            Issue(
                "JOB002", "error", "job schedule", "job start and return times are identical, the plugin rejects this"
            )
        )
    else:
        n_minutes = window_minutes(job.return_n_hm, job.job_start_hm)
        job_minutes = window_minutes(job.job_start_hm, job.return_n_hm)
        issues.append(
            Issue(
                "JOB003",
                "info",
                "job schedule",
                f"N runs {job.return_n_hm}-{job.job_start_hm} ({format_duration(n_minutes)}), "
                f"Job runs {job.job_start_hm}-{job.return_n_hm} ({format_duration(job_minutes)})",
            )
        )

    lamp = bundle.lamp
    if lamp.enabled:
        if lamp.start_hm == lamp.end_hm:
            issues.append(Issue("LAMP001", "error", "lamp", "lamp window start equals its end"))
        else:
            length = window_minutes(lamp.start_hm, lamp.end_hm)
            if length > 180:
                issues.append(
                    Issue("LAMP002", "warning", "lamp", f"lamp window is {format_duration(length)}, unusually long")
                )
            if in_window(lamp.hard_cutoff_hm, lamp.start_hm, lamp.end_hm):
                issues.append(
                    Issue(
                        "LAMP003",
                        "warning",
                        "lamp",
                        "the hard cutoff falls inside the lamp window, so the window never closes",
                    )
                )
            if (
                job.enabled
                and job.job_start_hm != job.return_n_hm
                and not in_window(lamp.end_hm, job.return_n_hm, job.job_start_hm)
            ):
                issues.append(
                    Issue(
                        "LAMP004",
                        "warning",
                        "lamp",
                        f"lamp window ends {lamp.end_hm}, outside N hours "
                        f"({job.return_n_hm}-{job.job_start_hm}); the party would be switched to Job mid-lamp",
                    )
                )

    modes = [MODE_SUMMER, MODE_WINTER] if bundle.mode == MODE_AUTO else [bundle.mode]
    for mode in modes:
        start, end = styria_span(mode)
        if job.enabled and job.job_start_hm != job.return_n_hm and in_window(job.job_start_hm, start, end):
            issues.append(
                Issue(
                    "CONF001",
                    "warning",
                    f"styria ({mode})",
                    f"the Job switch at {job.job_start_hm} falls inside the Striya block {start}-{end}",
                )
            )
        for window_start, window_end in barsaver_windows(mode)["logout"]:
            if _overlaps(start, end, window_start, window_end):
                issues.append(
                    Issue(
                        "CONF002",
                        "warning",
                        f"styria ({mode})",
                        f"the Striya block {start}-{end} overlaps the BarSaver logout "
                        f"window {window_start}-{window_end}",
                    )
                )

    seen: dict[str, str] = {}
    for character in bundle.characters:
        where = character.source
        if character.plugin_disabled:
            issues.append(Issue("CHAR002", "info", where, "the plugin is disabled for this character"))
        if not character.active_days:
            issues.append(
                Issue(
                    "CHAR003",
                    "warning",
                    where,
                    "no day is checked, so the plugin falls back to Friday/Saturday in winter and "
                    "Saturday/Sunday in summer",
                )
            )
        elif set(character.active_days) == set(WEEKDAYS):
            issues.append(Issue("CHAR004", "info", where, "every day is enabled"))
        if not character.allow_register:
            issues.append(Issue("CHAR005", "info", where, "automatic registration is off, registration is manual"))
        if hm_to_minutes(character.register_at) != hm_to_minutes("00:00"):
            issues.append(
                Issue(
                    "CHAR006",
                    "info",
                    where,
                    f"RegisterAt is {character.register_at}; the plugin rewrites this field to 00:00 when it saves",
                )
            )
        if character.extra_keys:
            issues.append(
                Issue("CHAR007", "info", where, f"unknown keys kept as-is: {', '.join(character.extra_keys)}")
            )
        if character.label in seen:
            issues.append(
                Issue(
                    "CHAR008",
                    "warning",
                    where,
                    f"duplicate config for {character.label}, also in {seen[character.label]}",
                )
            )
        else:
            seen[character.label] = where

    if config_dir is not None and bot_root is not None:
        from .profiles import check_profiles

        issues.extend(check_profiles(bundle, config_dir, bot_root))

    return issues
