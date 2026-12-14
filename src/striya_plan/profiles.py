"""Read phBot profile files and the scripts they point at, read-only.

phBot keeps one JSON profile per character and mode: `<Server>_<Char>.N.json`,
`.Job.json`, `.J.json`, `.Lamp.json`, `.Exit.json`. Script references are plain
strings ending in `.txt` inside those files, and the script itself lives in the
bot root, its `Scripts` folder or `Town`.

Nothing here writes, loads phBot, or touches a game client.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .model import Bundle
from .validate import Issue

__all__ = ["ProfileFile", "discover_profiles", "script_references", "check_profiles", "resolve_script"]

SUFFIXES = {
    ".N.json": "N",
    ".Job.json": "Job",
    ".J.json": "Job",
    ".Lamp.json": "Lamp",
    ".Exit.json": "Exit",
    ".AutoStyria.json": "AutoStyria",
}


@dataclass(frozen=True, slots=True)
class ProfileFile:
    """One profile file on disk."""

    path: Path
    kind: str
    server: str
    character: str
    scripts: tuple[str, ...] = ()
    valid: bool = True
    problem: str = ""

    @property
    def label(self) -> str:
        return f"{self.server}/{self.character} ({self.kind})"


def _split_name(stem: str) -> tuple[str, str]:
    server, _, character = stem.partition("_")
    return server, character


def script_references(data: object) -> tuple[str, ...]:
    """Every string ending in .txt anywhere in a profile."""
    found: list[str] = []

    def walk(node: object) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if isinstance(key, str):
                    text = key.strip()
                    if text.lower().endswith(".txt") and text not in found:
                        found.append(text)
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)
        elif isinstance(node, str):
            text = node.strip()
            if text.lower().endswith(".txt") and text not in found:
                found.append(text)

    walk(data)
    return tuple(found)


def discover_profiles(config_dir: str | Path) -> list[ProfileFile]:
    """Find and read the profile files in a phBot config directory."""
    base = Path(config_dir)
    profiles: list[ProfileFile] = []
    if not base.is_dir():
        return profiles
    for path in sorted(base.glob("*.json")):
        name = path.name
        kind = next((value for suffix, value in SUFFIXES.items() if name.endswith(suffix)), "")
        if not kind:
            continue
        stem = name[: -len(f".{kind}.json")] if kind != "N" else name[: -len(".N.json")]
        if name.endswith(".J.json"):
            stem = name[: -len(".J.json")]
        server, character = _split_name(stem)
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError) as error:
            profiles.append(ProfileFile(path, kind, server, character, (), False, str(error)))
            continue
        if not isinstance(data, dict):
            profiles.append(ProfileFile(path, kind, server, character, (), False, "not a JSON object"))
            continue
        profiles.append(ProfileFile(path, kind, server, character, script_references(data)))
    return profiles


def resolve_script(bot_root: str | Path, name: str) -> Path | None:
    """Find a script by name in the places phBot uses."""
    root = Path(bot_root)
    cleaned = name.replace("\\", "/").strip().lstrip("/")
    candidates = [
        root / cleaned,
        root / "Scripts" / cleaned,
        root / "Town" / cleaned,
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    target = Path(cleaned).name.lower()
    for folder in (root, root / "Scripts", root / "Town"):
        if not folder.is_dir():
            continue
        for child in folder.iterdir():
            if child.is_file() and child.name.lower() == target:
                return child
    return None


def _town_scripts(bot_root: Path) -> tuple[Path, ...]:
    return (bot_root / "Jangan_N.txt", bot_root / "Jangan_Job.txt", bot_root / "Town" / "Jangan.txt")


def check_profiles(bundle: Bundle, config_dir: str | Path, bot_root: str | Path) -> list[Issue]:
    """Compare the schedule against what is actually on disk."""
    issues: list[Issue] = []
    base = Path(config_dir)
    root = Path(bot_root)
    profiles = discover_profiles(base)
    by_label = {(profile.server, profile.character, profile.kind): profile for profile in profiles}

    for profile in profiles:
        if not profile.valid:
            issues.append(Issue("PROF003", "error", profile.path.name, f"cannot read profile: {profile.problem}"))
            continue
        for script in profile.scripts:
            resolved = resolve_script(root, script)
            if resolved is None:
                issues.append(
                    Issue("PROF004", "warning", profile.path.name, f"script {script!r} is referenced but not found")
                )
            elif resolved.stat().st_size == 0:
                issues.append(Issue("PROF005", "warning", resolved.name, "script file is empty"))

    for character in bundle.characters:
        n_profile = by_label.get((character.server, character.name, "N"))
        if n_profile is None:
            issues.append(
                Issue(
                    "PROF001",
                    "warning",
                    character.source,
                    f"no {character.server}_{character.name}.N.json profile on disk, "
                    "the N side of the split has nothing to load",
                )
            )
        if bundle.job.enabled:
            job_profile = by_label.get((character.server, character.name, "Job"))
            if job_profile is None:
                issues.append(
                    Issue(
                        "PROF002",
                        "warning",
                        character.source,
                        f"the Job schedule is enabled but {character.server}_{character.name}.Job.json is missing",
                    )
                )

    for script in _town_scripts(root):
        if not script.is_file():
            issues.append(Issue("PROF006", "info", "town scripts", f"{script.name} not found under {root}"))

    if bundle.lamp.enabled:
        lamp_scripts = ["Script 126.txt", "111-1.txt", "111-2.txt", "111-3.txt", "111-4.txt"]
        for script in lamp_scripts:
            if resolve_script(root, script) is None:
                issues.append(
                    Issue(
                        "PROF007", "info", "lamp scripts", f"{script} is not on disk; a lamp session will not find it"
                    )
                )

    return issues
