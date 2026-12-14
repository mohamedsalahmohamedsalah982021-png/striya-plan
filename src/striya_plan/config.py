"""Read a phBot config directory the way the plugin lays it out.

Nothing here writes, and nothing here needs the game. A missing file is not an
error: the plugin falls back to its own defaults, so the reader does too, and
records what it found in `Bundle.files`.
"""

from __future__ import annotations

import json
from pathlib import Path

from .model import (
    DEFAULTS,
    MODE_AUTO,
    MODE_SUMMER,
    MODE_WINTER,
    PLUGIN_DEFAULTS,
    WEEKDAYS,
    Bundle,
    CharacterConfig,
    JobSchedule,
    LampConfig,
)
from .timeutil import hm_to_minutes

__all__ = [
    "CHARACTER_DIR",
    "JOB_FILE",
    "LAMP_FILE",
    "MODE_FILE",
    "KNOWN_CHARACTER_KEYS",
    "load_bundle",
]

MODE_FILE = "AutoParty_ScheduleMode.txt"
JOB_FILE = "AutoStyria_JobSchedule.json"
LAMP_FILE = "AutoStyria_LampConfig.json"
CHARACTER_DIR = "AutoStyria"
CHARACTER_PREFIX = "AutoStyria_"

KNOWN_CHARACTER_KEYS = frozenset(
    {
        "DisablePlugin",
        "IgnoreJobItemEquipmen",
        "DisconectAfterStyria",
        "AllowAutoRegister",
        "AutoClaimRewards",
        "ReturnToJobAfterStyria",
        "RegisterAt",
        "styria days",
    }
)


def _read_mode(root: Path, files: dict[str, str], problems: list[str]) -> tuple[str, str]:
    path = root / MODE_FILE
    if not path.exists():
        files[MODE_FILE] = "missing"
        return "", DEFAULTS["mode"]
    files[MODE_FILE] = "found"
    try:
        raw = path.read_text(encoding="utf-8-sig").strip().lower()
    except OSError as error:
        problems.append(f"{MODE_FILE}: cannot read ({error})")
        return "", DEFAULTS["mode"]
    if "winter" in raw:
        return raw, MODE_WINTER
    if "summer" in raw:
        return raw, MODE_SUMMER
    if "auto" in raw:
        return raw, MODE_AUTO
    return raw, DEFAULTS["mode"]


def _read_json(path: Path, files: dict[str, str], problems: list[str]) -> dict | None:
    if not path.exists():
        files[path.name] = "missing"
        return None
    files[path.name] = "found"
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as error:
        files[path.name] = "invalid"
        problems.append(f"{path.name}: {error}")
        return None
    if not isinstance(data, dict):
        files[path.name] = "invalid"
        problems.append(f"{path.name}: expected a JSON object")
        return None
    return data


def _hm_or(value: object, default: str, name: str, problems: list[str]) -> str:
    if hm_to_minutes(value) is None:
        if value not in (None, ""):
            problems.append(f"{name}: {value!r} is not a valid HH:MM time, using {default}")
        return default
    return str(value).strip()


def _read_job(root: Path, files: dict[str, str], problems: list[str]) -> JobSchedule:
    data = _read_json(root / JOB_FILE, files, problems)
    if data is None:
        return JobSchedule()
    return JobSchedule(
        enabled=bool(data.get("enabled", False)),
        job_start_hm=_hm_or(
            data.get("job_start_hm"), PLUGIN_DEFAULTS["job_start_hm"], f"{JOB_FILE}: job_start_hm", problems
        ),
        return_n_hm=_hm_or(
            data.get("return_n_hm"), PLUGIN_DEFAULTS["return_n_hm"], f"{JOB_FILE}: return_n_hm", problems
        ),
    )


def _read_lamp(root: Path, files: dict[str, str], problems: list[str]) -> LampConfig:
    data = _read_json(root / LAMP_FILE, files, problems)
    if data is None:
        return LampConfig()
    return LampConfig(
        enabled=bool(data.get("enabled", True)),
        start_hm=_hm_or(data.get("start_hm"), PLUGIN_DEFAULTS["lamp_start_hm"], f"{LAMP_FILE}: start_hm", problems),
        end_hm=_hm_or(data.get("end_hm"), PLUGIN_DEFAULTS["lamp_end_hm"], f"{LAMP_FILE}: end_hm", problems),
        hard_cutoff_hm=_hm_or(
            data.get("hard_cutoff_hm"), PLUGIN_DEFAULTS["lamp_cutoff_hm"], f"{LAMP_FILE}: hard_cutoff_hm", problems
        ),
    )


def _read_character(path: Path, problems: list[str]) -> CharacterConfig | None:
    stem = path.name[len(CHARACTER_PREFIX) : -len(".json")]
    server, _, name = stem.partition("_")
    if not server or not name:
        problems.append(f"{path.name}: cannot read server and character from the file name")
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as error:
        problems.append(f"{path.name}: {error}")
        return None
    if not isinstance(data, dict):
        problems.append(f"{path.name}: expected a JSON object")
        return None
    days_raw = data.get("styria days")
    days = dict(DEFAULTS["days"])
    if isinstance(days_raw, dict):
        for day in WEEKDAYS:
            if day in days_raw:
                days[day] = bool(days_raw[day])
    else:
        problems.append(f"{path.name}: 'styria days' is missing, using the plugin defaults")
    return CharacterConfig(
        server=server,
        name=name,
        days=days,
        days_explicit=any(days.get(day) for day in WEEKDAYS),
        register_at=_hm_or(
            data.get("RegisterAt"), PLUGIN_DEFAULTS["register_at"], f"{path.name}: RegisterAt", problems
        ),
        plugin_disabled=bool(data.get("DisablePlugin", False)),
        allow_register=bool(data.get("AllowAutoRegister", True)),
        auto_claim_rewards=bool(data.get("AutoClaimRewards", True)),
        disconnect_after=bool(data.get("DisconectAfterStyria", False)),
        ignore_job_item=bool(data.get("IgnoreJobItemEquipmen", False)),
        return_to_job=bool(data.get("ReturnToJobAfterStyria", False)),
        extra_keys=tuple(sorted(set(data) - KNOWN_CHARACTER_KEYS)),
        source=path.name,
    )


def load_bundle(root: str | Path) -> Bundle:
    """Read a config directory into a bundle."""
    base = Path(root)
    files: dict[str, str] = {}
    problems: list[str] = []
    if not base.is_dir():
        raise NotADirectoryError(f"{base} is not a directory")

    mode_raw, mode = _read_mode(base, files, problems)
    job = _read_job(base, files, problems)
    lamp = _read_lamp(base, files, problems)

    characters: list[CharacterConfig] = []
    char_dir = base / CHARACTER_DIR
    if char_dir.is_dir():
        files[CHARACTER_DIR] = "found"
        for path in sorted(char_dir.glob(f"{CHARACTER_PREFIX}*.json")):
            parsed = _read_character(path, problems)
            if parsed is not None:
                characters.append(parsed)
    else:
        files[CHARACTER_DIR] = "missing"

    return Bundle(
        root=base,
        mode_raw=mode_raw,
        mode=mode,
        job=job,
        lamp=lamp,
        characters=tuple(characters),
        files=files,
        problems=tuple(problems),
    )
