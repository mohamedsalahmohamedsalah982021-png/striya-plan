"""Command line interface for striya_plan."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from . import __version__
from .config import load_bundle
from .preview import preview
from .profiles import discover_profiles
from .render import (
    issues_to_dict,
    render_issues,
    render_issues_markdown,
    render_timeline,
    render_timeline_markdown,
    timeline_to_dict,
)
from .validate import validate

__all__ = ["main"]

EXIT_OK = 0
EXIT_ERRORS_FOUND = 1


def _emit(text: str, out: str | None) -> None:
    if out:
        Path(out).write_text(text, encoding="utf-8")
        print(f"wrote {out}")
    else:
        print(text, end="")


def _validate(args: argparse.Namespace) -> int:
    bundle = load_bundle(args.config)
    bot_root = args.bot_root or str(Path(args.config).resolve().parent)
    issues = validate(bundle, config_dir=args.config, bot_root=bot_root)
    if args.format == "json":
        payload = {
            "config": str(bundle.root),
            "mode": bundle.mode,
            "files": bundle.files,
            "bot_root": bot_root,
            "characters": [
                {"server": character.server, "name": character.name, "days": character.active_days}
                for character in bundle.characters
            ],
            "issues": issues_to_dict(issues),
        }
        _emit(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", args.out)
    elif args.format == "md":
        _emit(render_issues_markdown(issues), args.out)
    else:
        _emit(render_issues(issues), args.out)
    return EXIT_ERRORS_FOUND if any(issue.severity == "error" for issue in issues) else EXIT_OK


def _profiles(args: argparse.Namespace) -> int:
    profiles = discover_profiles(args.config)
    if args.format == "json":
        payload = [
            {
                "file": profile.path.name,
                "kind": profile.kind,
                "server": profile.server,
                "character": profile.character,
                "valid": profile.valid,
                "problem": profile.problem,
                "scripts": list(profile.scripts),
            }
            for profile in profiles
        ]
        _emit(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", args.out)
        return EXIT_OK
    if not profiles:
        _emit(f"no profile files found in {args.config}\n", args.out)
        return EXIT_OK
    lines = [f"{'file':<44} {'kind':<10} {'status':<8} scripts"]
    for profile in profiles:
        status = "ok" if profile.valid else "invalid"
        scripts = ", ".join(profile.scripts) or "-"
        lines.append(f"{profile.path.name:<44} {profile.kind:<10} {status:<8} {scripts}")
    lines.append("")
    lines.append(f"{len(profiles)} profile file(s), {sum(1 for p in profiles if not p.valid)} invalid")
    _emit("\n".join(lines) + "\n", args.out)
    return EXIT_OK


def _preview(args: argparse.Namespace) -> int:
    bundle = load_bundle(args.config)
    start = date.fromisoformat(args.start) if args.start else date.today()
    events = preview(bundle, start=start, days=args.days)
    if args.format == "json":
        payload = {
            "config": str(bundle.root),
            "mode": bundle.mode,
            "start": start.isoformat(),
            "days": args.days,
            "events": timeline_to_dict(events),
        }
        _emit(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", args.out)
    elif args.format == "md":
        _emit(render_timeline_markdown(events), args.out)
    else:
        _emit(render_timeline(events), args.out)
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="striya-plan",
        description="Check and preview an AutoStriya schedule from its config files, offline.",
    )
    parser.add_argument("--version", action="version", version=f"striya-plan {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    checker = subparsers.add_parser("validate", help="check the config for errors and risky overlaps")
    checker.add_argument("--config", required=True, help="path to the phBot config directory")
    checker.add_argument(
        "--bot-root", help="phBot root folder, for profile and script checks (default: parent of --config)"
    )
    checker.add_argument("--format", choices=("text", "md", "json"), default="text")
    checker.add_argument("--out")
    checker.set_defaults(handler=_validate)

    lister = subparsers.add_parser("profiles", help="list the profile files and the scripts they reference")
    lister.add_argument("--config", required=True, help="path to the phBot config directory")
    lister.add_argument("--format", choices=("text", "json"), default="text")
    lister.add_argument("--out")
    lister.set_defaults(handler=_profiles)

    viewer = subparsers.add_parser("preview", help="print the timeline for the next days")
    viewer.add_argument("--config", required=True, help="path to the phBot config directory")
    viewer.add_argument("--days", type=int, default=7)
    viewer.add_argument("--from", dest="start", help="start date, YYYY-MM-DD (default: today)")
    viewer.add_argument("--format", choices=("text", "md", "json"), default="text")
    viewer.add_argument("--out")
    viewer.set_defaults(handler=_preview)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return a process exit code."""
    args = build_parser().parse_args(argv)
    try:
        return int(args.handler(args))
    except (OSError, ValueError) as error:
        print(f"striya-plan: {error}", file=sys.stderr)
        return EXIT_ERRORS_FOUND
