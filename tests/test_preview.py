from datetime import date

import pytest
from conftest import character, make_config

from striya_plan.config import load_bundle
from striya_plan.preview import mode_for, preview


def build(tmp_path, **kwargs):
    root = make_config(
        tmp_path / "cfg",
        job=kwargs.pop("job", {"enabled": True, "job_start_hm": "22:00", "return_n_hm": "17:00"}),
        lamp=kwargs.pop("lamp", {"enabled": True, "start_hm": "18:00", "end_hm": "19:00", "hard_cutoff_hm": "21:30"}),
        characters=kwargs.pop("characters", {"A": character()}),
        **kwargs,
    )
    return load_bundle(root)


def styria_events(events):
    return [(event.when.strftime("%d %H:%M"), event.label) for event in events if event.area == "Striya"]


def test_winter_phases_are_one_hour_earlier(tmp_path):
    bundle = build(tmp_path, mode="winter")
    events = preview(bundle, start=date(2026, 12, 18), days=1)
    assert styria_events(events) == [
        ("18 22:55", "prepare (winter)"),
        ("18 23:00", "register (winter)"),
        ("18 23:46", "entry check"),
        ("19 00:05", "session end"),
    ]


def test_summer_times_on_a_friday(tmp_path):
    bundle = build(tmp_path, mode="summer")
    events = preview(bundle, start=date(2026, 7, 3), days=1)
    times = {label: when for when, label in styria_events(events)}
    assert times["register (summer)"] == "03 00:00"
    assert times["entry check"] == "03 00:46"
    assert times["session end"] == "03 01:05"


def test_only_enabled_weekdays_get_a_session(tmp_path):
    bundle = build(tmp_path, mode="summer")
    events = preview(bundle, start=date(2026, 12, 14), days=3)  # Mon-Wed, all disabled
    assert styria_events(events) == []


def test_disabled_plugin_is_skipped(tmp_path):
    bundle = build(tmp_path, mode="summer", characters={"A": character(DisablePlugin=True)})
    assert styria_events(preview(bundle, start=date(2026, 12, 18), days=1)) == []


def test_auto_mode_follows_dst_and_marks_the_change(tmp_path):
    bundle = build(tmp_path, mode="auto_dst")
    assert mode_for(bundle, date(2026, 4, 23)) == "winter"
    assert mode_for(bundle, date(2026, 4, 24)) == "summer"
    events = preview(bundle, start=date(2026, 4, 24), days=1)
    clock = [event for event in events if event.area == "Clock"]
    assert clock and "DST starts" in clock[0].label
    times = {label: when for when, label in styria_events(events)}
    assert times["register (summer)"] == "24 00:00"


def test_events_are_sorted(tmp_path):
    bundle = build(tmp_path, mode="summer")
    events = preview(bundle, start=date(2026, 12, 18), days=3)
    assert [event.when for event in events] == sorted(event.when for event in events)


def test_job_and_lamp_events_present(tmp_path):
    bundle = build(tmp_path, mode="summer")
    labels = {event.label for event in preview(bundle, start=date(2026, 12, 18), days=1)}
    assert "switch to Job profile" in labels
    assert "back to N profile" in labels
    assert "lamp window opens" in labels
    assert "hard cutoff" in labels


def test_barsaver_windows_shift_in_winter(tmp_path):
    bundle = build(tmp_path, mode="winter")
    labels = [event.label for event in preview(bundle, start=date(2026, 12, 18), days=1) if event.area == "BarSaver"]
    assert "return window 00:48-00:53" in labels
    assert "logout window 00:52-00:59" in labels


def test_disabled_job_and_lamp_produce_no_events(tmp_path):
    bundle = build(
        tmp_path,
        mode="summer",
        job={"enabled": False, "job_start_hm": "22:00", "return_n_hm": "17:00"},
        lamp={"enabled": False, "start_hm": "18:00", "end_hm": "19:00", "hard_cutoff_hm": "21:30"},
    )
    areas = {event.area for event in preview(bundle, start=date(2026, 12, 18), days=1)}
    assert "Job" not in areas and "Lamp" not in areas


def test_days_must_be_positive(tmp_path):
    bundle = build(tmp_path, mode="summer")
    with pytest.raises(ValueError):
        preview(bundle, start=date(2026, 12, 18), days=0)


def test_unchecked_days_fall_back_by_mode(tmp_path):
    blank = dict.fromkeys(("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"), False)
    winter = build(tmp_path / "w", mode="winter", characters={"A": character(blank)})
    summer = build(tmp_path / "s", mode="summer", characters={"A": character(blank)})
    assert winter.characters[0].effective_days("winter") == ("Friday", "Saturday")
    assert summer.characters[0].effective_days("summer") == ("Saturday", "Sunday")
    assert styria_events(preview(winter, start=date(2026, 12, 18), days=1))  # Friday
    assert styria_events(preview(summer, start=date(2026, 12, 20), days=1))  # Sunday
    assert styria_events(preview(summer, start=date(2026, 12, 18), days=1)) == []  # Friday in summer
