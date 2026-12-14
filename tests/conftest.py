import json
from pathlib import Path

import pytest

DEFAULT_DAYS = {
    "Monday": False,
    "Tuesday": False,
    "Wednesday": False,
    "Thursday": False,
    "Friday": True,
    "Saturday": True,
    "Sunday": False,
}


def make_config(
    root: Path,
    *,
    mode: str | None = "auto_dst",
    job: dict | None = None,
    lamp: dict | None = None,
    characters: dict[str, dict] | None = None,
) -> Path:
    """Build a synthetic phBot config directory."""
    root.mkdir(parents=True, exist_ok=True)
    if mode is not None:
        (root / "AutoParty_ScheduleMode.txt").write_text(mode + "\n", encoding="utf-8")
    if job is not None:
        (root / "AutoStyria_JobSchedule.json").write_text(json.dumps(job), encoding="utf-8")
    if lamp is not None:
        (root / "AutoStyria_LampConfig.json").write_text(json.dumps(lamp), encoding="utf-8")
    if characters:
        folder = root / "AutoStyria"
        folder.mkdir(exist_ok=True)
        for name, payload in characters.items():
            (folder / f"AutoStyria_TestServer_{name}.json").write_text(json.dumps(payload), encoding="utf-8")
    return root


def character(days: dict | None = None, **overrides) -> dict:
    payload = {
        "DisablePlugin": False,
        "IgnoreJobItemEquipmen": False,
        "DisconectAfterStyria": False,
        "AllowAutoRegister": True,
        "AutoClaimRewards": True,
        "ReturnToJobAfterStyria": False,
        "RegisterAt": "00:00",
        "styria days": dict(days or DEFAULT_DAYS),
    }
    payload.update(overrides)
    return payload


@pytest.fixture()
def config_dir(tmp_path: Path) -> Path:
    return make_config(
        tmp_path / "config",
        job={"enabled": True, "job_start_hm": "22:00", "return_n_hm": "17:00"},
        lamp={"enabled": True, "start_hm": "18:00", "end_hm": "19:00", "hard_cutoff_hm": "21:30"},
        characters={"SampleN": character(), "SampleJob": character(DisconectAfterStyria=True)},
    )
