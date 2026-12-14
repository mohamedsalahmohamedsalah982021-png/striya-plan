import json

import pytest
from conftest import character, make_config

from striya_plan.config import load_bundle
from striya_plan.model import MODE_AUTO, MODE_SUMMER, MODE_WINTER


def test_reads_a_full_config(config_dir):
    bundle = load_bundle(config_dir)
    assert bundle.mode == MODE_AUTO
    assert bundle.mode_raw == "auto_dst"
    assert bundle.job.enabled is True
    assert bundle.job.job_start_hm == "22:00"
    assert bundle.job.return_n_hm == "17:00"
    assert bundle.lamp.start_hm == "18:00"
    assert bundle.lamp.hard_cutoff_hm == "21:30"
    assert {c.name for c in bundle.characters} == {"SampleN", "SampleJob"}
    assert bundle.problems == ()


def test_missing_files_fall_back_to_plugin_defaults(tmp_path):
    root = make_config(tmp_path / "empty", mode=None)
    bundle = load_bundle(root)
    assert bundle.mode == MODE_WINTER
    assert bundle.job.enabled is False
    assert bundle.job.job_start_hm == "22:00"
    assert bundle.lamp.start_hm == "18:00"
    assert bundle.characters == ()
    assert bundle.files["AutoStyria_JobSchedule.json"] == "missing"


def test_mode_text_variants(tmp_path):
    for text, expected in [("winter", MODE_WINTER), ("SUMMER", MODE_SUMMER), ("auto_dst", MODE_AUTO)]:
        bundle = load_bundle(make_config(tmp_path / text, mode=text))
        assert bundle.mode == expected


def test_unrecognised_mode_falls_back_to_winter(tmp_path):
    bundle = load_bundle(make_config(tmp_path / "odd", mode="whatever"))
    assert bundle.mode == MODE_WINTER
    assert bundle.mode_raw == "whatever"


def test_invalid_json_is_recorded_not_fatal(tmp_path):
    root = make_config(tmp_path / "bad", mode="summer")
    (root / "AutoStyria_JobSchedule.json").write_text("{not json", encoding="utf-8")
    bundle = load_bundle(root)
    assert bundle.files["AutoStyria_JobSchedule.json"] == "invalid"
    assert any("AutoStyria_JobSchedule.json" in problem for problem in bundle.problems)
    assert bundle.job.job_start_hm == "22:00"


def test_invalid_time_is_replaced_with_a_problem(tmp_path):
    root = make_config(
        tmp_path / "badtime", mode="summer", job={"enabled": True, "job_start_hm": "25:99", "return_n_hm": "17:00"}
    )
    bundle = load_bundle(root)
    assert bundle.job.job_start_hm == "22:00"
    assert any("job_start_hm" in problem for problem in bundle.problems)


def test_character_days_default_to_friday_and_saturday(tmp_path):
    payload = character()
    payload.pop("styria days")
    root = make_config(tmp_path / "days", mode="summer", characters={"NoDays": payload})
    bundle = load_bundle(root)
    assert bundle.characters[0].active_days == ("Friday", "Saturday")
    assert any("styria days" in problem for problem in bundle.problems)


def test_character_name_keeps_underscores(tmp_path):
    root = make_config(tmp_path / "names", mode="summer", characters={"Two_Words": character()})
    bundle = load_bundle(root)
    assert bundle.characters[0].server == "TestServer"
    assert bundle.characters[0].name == "Two_Words"


def test_unknown_keys_are_kept_visible(tmp_path):
    payload = character()
    payload["SomethingNew"] = 1
    root = make_config(tmp_path / "extra", mode="summer", characters={"Extra": payload})
    bundle = load_bundle(root)
    assert bundle.characters[0].extra_keys == ("SomethingNew",)


def test_not_a_directory_raises(tmp_path):
    target = tmp_path / "file.txt"
    target.write_text("x", encoding="utf-8")
    with pytest.raises(NotADirectoryError):
        load_bundle(target)


def test_bundle_is_read_only(tmp_path):
    root = make_config(tmp_path / "ro", mode="summer", characters={"A": character()})
    before = (root / "AutoParty_ScheduleMode.txt").read_text(encoding="utf-8")
    load_bundle(root)
    assert (root / "AutoParty_ScheduleMode.txt").read_text(encoding="utf-8") == before
    assert json.loads((root / "AutoStyria" / "AutoStyria_TestServer_A.json").read_text())["RegisterAt"] == "00:00"
