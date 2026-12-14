"""Rendering for the timeline and the findings."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date

from .preview import Event
from .validate import Issue

__all__ = [
    "issues_to_dict",
    "render_issues",
    "render_issues_markdown",
    "render_timeline",
    "render_timeline_markdown",
    "timeline_to_dict",
]


def render_timeline(events: Sequence[Event], *, title: str = "AutoStriya schedule preview") -> str:
    """Plain-text timeline, grouped by day."""
    lines = [title, "All times are Cairo wall-clock time.", ""]
    current: date | None = None
    for event in events:
        if event.when.date() != current:
            current = event.when.date()
            lines.append(current.strftime("%a %d %b %Y"))
        line = f"  {event.when:%H:%M}  {event.area:<9} {event.label}"
        if event.detail:
            line += f"  [{event.detail}]"
        lines.append(line)
    if not events:
        lines.append("  (nothing scheduled)")
    return "\n".join(lines) + "\n"


def render_timeline_markdown(events: Sequence[Event], *, title: str = "AutoStriya schedule preview") -> str:
    """Markdown table of the timeline."""
    lines = [
        f"# {title}",
        "",
        "All times are Cairo wall-clock time.",
        "",
        "| Day | Time | Area | Event | Detail |",
        "| --- | --- | --- | --- | --- |",
    ]
    for event in events:
        lines.append(f"| {event.when:%a %d %b} | {event.when:%H:%M} | {event.area} | {event.label} | {event.detail} |")
    if not events:
        lines.append("| - | - | - | nothing scheduled | - |")
    return "\n".join(lines) + "\n"


def timeline_to_dict(events: Sequence[Event]) -> list[dict[str, str]]:
    """JSON-friendly timeline."""
    return [
        {
            "at": event.when.isoformat(timespec="minutes"),
            "area": event.area,
            "label": event.label,
            "detail": event.detail,
        }
        for event in events
    ]


def render_issues(issues: Sequence[Issue]) -> str:
    """Plain-text findings, errors first."""
    order = {"error": 0, "warning": 1, "info": 2}
    lines = []
    for issue in sorted(issues, key=lambda item: (order[item.severity], item.code, item.where)):
        lines.append(f"{issue.severity:<7} {issue.code}  {issue.where}: {issue.message}")
    errors = sum(1 for issue in issues if issue.severity == "error")
    warnings = sum(1 for issue in issues if issue.severity == "warning")
    infos = sum(1 for issue in issues if issue.severity == "info")
    lines.append("")
    lines.append(f"{errors} error(s), {warnings} warning(s), {infos} note(s)")
    return "\n".join(lines) + "\n"


def render_issues_markdown(issues: Sequence[Issue]) -> str:
    """Markdown findings table."""
    lines = ["| Severity | Code | Where | Finding |", "| --- | --- | --- | --- |"]
    order = {"error": 0, "warning": 1, "info": 2}
    for issue in sorted(issues, key=lambda item: (order[item.severity], item.code, item.where)):
        lines.append(f"| {issue.severity} | {issue.code} | {issue.where} | {issue.message} |")
    return "\n".join(lines) + "\n"


def issues_to_dict(issues: Sequence[Issue]) -> list[dict[str, str]]:
    """JSON-friendly findings."""
    return [
        {"code": issue.code, "severity": issue.severity, "where": issue.where, "message": issue.message}
        for issue in issues
    ]
