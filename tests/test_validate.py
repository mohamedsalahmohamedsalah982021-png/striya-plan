from conftest import character, make_config

from striya_plan.validate import _overlaps, validate

WEEKDAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def codes(issues):
    return [issue.code for issue in issues]


def test_clean_config_only_reports_the_split(tmp_path):
    root = make_config(
        tmp_path / "clean",
        mode="summer",
        job={"enabled": True, "job_start_hm": "22:00", "return_n_hm": "17:00"},
        lamp={"enabled": True, "start_hm": "18:00", "end_hm": "19:00", "hard_cutoff_hm": "21:30"},
        characters={"A": character()},
    )
    from striya_plan.config import load_bundle

    issues = validate(load_bundle(root))
    assert codes(issues) == ["JOB003"]
    assert issues[0].severity == "info"


def test_identical_job_times_is_an_error(tmp_path):
    from striya_plan.config import load_bundle

    job = {"enabled": True, "job_start_hm": "17:00", "return_n_hm": "17:00"}
    root = make_config(tmp_path / "job", mode="summer", job=job)
    issues = validate(load_bundle(root))
    assert "JOB002" in codes(issues)
    assert any(issue.severity == "error" for issue in issues)


def test_disabled_job_schedule_is_noted(tmp_path):
    from striya_plan.config import load_bundle

    root = make_config(tmp_path / "nojob", mode="summer", characters={"A": character()})
    assert "JOB001" in codes(validate(load_bundle(root)))


def test_lamp_window_errors(tmp_path):
    from striya_plan.config import load_bundle

    root = make_config(
        tmp_path / "lamp",
        mode="summer",
        lamp={"enabled": True, "start_hm": "18:00", "end_hm": "18:00", "hard_cutoff_hm": "21:30"},
        characters={"A": character()},
    )
    assert "LAMP001" in codes(validate(load_bundle(root)))


def test_lamp_cutoff_inside_window(tmp_path):
    from striya_plan.config import load_bundle

    root = make_config(
        tmp_path / "cut",
        mode="summer",
        lamp={"enabled": True, "start_hm": "18:00", "end_hm": "22:00", "hard_cutoff_hm": "21:30"},
        characters={"A": character()},
    )
    assert "LAMP003" in codes(validate(load_bundle(root)))


def test_lamp_outside_n_hours(tmp_path):
    from striya_plan.config import load_bundle

    root = make_config(
        tmp_path / "nhours",
        mode="summer",
        job={"enabled": True, "job_start_hm": "18:30", "return_n_hm": "17:00"},
        lamp={"enabled": True, "start_hm": "18:00", "end_hm": "19:00", "hard_cutoff_hm": "21:30"},
        characters={"A": character()},
    )
    assert "LAMP004" in codes(validate(load_bundle(root)))


def test_job_switch_inside_styria_block(tmp_path):
    from striya_plan.config import load_bundle

    root = make_config(
        tmp_path / "conf",
        mode="summer",
        job={"enabled": True, "job_start_hm": "00:30", "return_n_hm": "17:00"},
        characters={"A": character()},
    )
    assert "CONF001" in codes(validate(load_bundle(root)))


def test_no_characters_is_a_warning(tmp_path):
    from striya_plan.config import load_bundle

    root = make_config(tmp_path / "nochar", mode="summer")
    issues = validate(load_bundle(root))
    assert "CHAR001" in codes(issues)


def test_character_without_days(tmp_path):
    from striya_plan.config import load_bundle

    blank = dict.fromkeys(WEEKDAY_NAMES, False)
    payload = character(blank)
    root = make_config(tmp_path / "nodays", mode="summer", characters={"A": payload})
    assert "CHAR003" in codes(validate(load_bundle(root)))


def test_register_at_override_is_noted(tmp_path):
    from striya_plan.config import load_bundle

    root = make_config(tmp_path / "reg", mode="summer", characters={"A": character(RegisterAt="01:00")})
    assert "CHAR006" in codes(validate(load_bundle(root)))


def test_extra_keys_are_reported(tmp_path):
    from striya_plan.config import load_bundle

    payload = character()
    payload["Future"] = True
    root = make_config(tmp_path / "extra", mode="summer", characters={"A": payload})
    assert "CHAR007" in codes(validate(load_bundle(root)))


def test_overlap_helper_handles_wrapping_windows():
    assert _overlaps("23:55", "01:05", "01:00", "01:10") is True
    assert _overlaps("23:55", "01:05", "01:52", "01:59") is False
    assert _overlaps("22:00", "23:00", "22:30", "22:45") is True
    assert _overlaps("22:00", "23:00", "23:00", "23:30") is False


def test_unchecked_days_explain_the_plugin_fallback(tmp_path):
    from striya_plan.config import load_bundle

    blank = dict.fromkeys(WEEKDAY_NAMES, False)
    root = make_config(tmp_path / "fb", mode="summer", characters={"A": character(blank)})
    issues = [issue for issue in validate(load_bundle(root)) if issue.code == "CHAR003"]
    assert issues and "Saturday/Sunday" in issues[0].message
