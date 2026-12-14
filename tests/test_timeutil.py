import pytest

from striya_plan.timeutil import format_duration, hm_to_minutes, in_window, minutes_to_hm, shift, window_minutes


@pytest.mark.parametrize("value,expected", [("00:00", 0), ("23:59", 1439), ("9:05", 545), ("7:05", 425)])
def test_parses_valid_times(value, expected):
    assert hm_to_minutes(value) == expected


@pytest.mark.parametrize("value", ["", "24:00", "12:60", "12", "aa:bb", "12:345", None])
def test_rejects_invalid_times(value):
    assert hm_to_minutes(value) is None


def test_single_digit_minutes_are_accepted_like_the_plugin():
    # The plugin's own parser int()s each side, so "12:5" is 12:05 there too.
    assert hm_to_minutes("12:5") == 725


def test_formats_and_wraps():
    assert minutes_to_hm(0) == "00:00"
    assert minutes_to_hm(1440) == "00:00"
    assert minutes_to_hm(-5) == "23:55"


def test_shift_wraps_midnight():
    assert shift("00:00", -5) == "23:55"
    assert shift("23:00", 65) == "00:05"
    assert shift("00:00", -60) == "23:00"


def test_shift_rejects_bad_input():
    with pytest.raises(ValueError):
        shift("nope", 5)


def test_window_inside_one_day():
    assert in_window("12:00", "09:00", "17:00")
    assert not in_window("08:59", "09:00", "17:00")
    assert in_window("17:00", "09:00", "17:00")


def test_window_across_midnight():
    assert in_window("23:30", "22:00", "02:00")
    assert in_window("01:30", "22:00", "02:00")
    assert not in_window("12:00", "22:00", "02:00")


def test_identical_ends_mean_all_day():
    assert in_window("03:00", "10:00", "10:00")


def test_window_length_wraps():
    assert window_minutes("22:00", "17:00") == 19 * 60
    assert window_minutes("17:00", "22:00") == 5 * 60


def test_duration_labels():
    assert format_duration(180) == "3h"
    assert format_duration(185) == "3h05m"
    assert format_duration(45) == "45m"
