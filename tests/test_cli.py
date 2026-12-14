import json

from conftest import character, make_config

from striya_plan.cli import main


def build(tmp_path, **kwargs):
    return make_config(
        tmp_path / "cfg",
        job=kwargs.pop("job", {"enabled": True, "job_start_hm": "22:00", "return_n_hm": "17:00"}),
        characters=kwargs.pop("characters", {"A": character()}),
        **kwargs,
    )


def test_validate_clean_config_exits_zero(tmp_path, capsys):
    root = build(tmp_path, mode="summer")
    assert main(["validate", "--config", str(root)]) == 0
    assert "0 error(s)" in capsys.readouterr().out


def test_validate_errors_exit_one(tmp_path, capsys):
    root = build(tmp_path, mode="summer", job={"enabled": True, "job_start_hm": "17:00", "return_n_hm": "17:00"})
    assert main(["validate", "--config", str(root)]) == 1
    assert "JOB002" in capsys.readouterr().out


def test_validate_json(tmp_path, capsys):
    root = build(tmp_path, mode="summer")
    assert main(["validate", "--config", str(root), "--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["mode"] == "summer"
    assert payload["characters"][0]["name"] == "A"


def test_validate_markdown(tmp_path, capsys):
    root = build(tmp_path, mode="summer")
    main(["validate", "--config", str(root), "--format", "md"])
    assert "| Severity |" in capsys.readouterr().out


def test_preview_text_and_json(tmp_path, capsys):
    root = build(tmp_path, mode="winter")
    assert main(["preview", "--config", str(root), "--from", "2026-12-18", "--days", "1"]) == 0
    text = capsys.readouterr().out
    assert "22:55" in text and "register (winter)" in text

    main(["preview", "--config", str(root), "--from", "2026-12-18", "--days", "1", "--format", "json"])
    payload = json.loads(capsys.readouterr().out)
    assert payload["mode"] == "winter"
    assert any(event["label"].startswith("register") for event in payload["events"])


def test_preview_markdown(tmp_path, capsys):
    root = build(tmp_path, mode="summer")
    main(["preview", "--config", str(root), "--from", "2026-07-03", "--format", "md"])
    assert "| Day | Time | Area | Event | Detail |" in capsys.readouterr().out


def test_missing_config_directory_is_reported(tmp_path, capsys):
    assert main(["validate", "--config", str(tmp_path / "absent")]) == 1
    assert "striya-plan:" in capsys.readouterr().err
