from datetime import date, datetime

import pytest

from striya_plan.egypt import CAIRO, dst_active, dst_window, offset_hours, system_offset_hours


def test_2026_window_is_last_friday_of_april_to_last_thursday_of_october():
    window = dst_window(2026)
    assert window.start == date(2026, 4, 24)
    assert window.end == date(2026, 10, 30)
    assert window.start.weekday() == 4  # Friday
    assert (window.end - __import__("datetime").timedelta(days=1)).weekday() == 3  # Thursday


@pytest.mark.parametrize("year", [2025, 2026, 2027, 2028])
def test_start_is_always_a_friday(year):
    assert dst_window(year).start.weekday() == 4


def test_dst_active_dates():
    assert dst_active(date(2026, 7, 1)) is True
    assert dst_active(date(2026, 4, 23)) is False
    assert dst_active(date(2026, 4, 24)) is True
    assert dst_active(date(2026, 10, 29)) is True
    assert dst_active(date(2026, 10, 30)) is False
    assert dst_active(date(2026, 12, 14)) is False


def test_offsets():
    assert offset_hours(date(2026, 1, 15)) == 2
    assert offset_hours(date(2026, 8, 15)) == 3


@pytest.mark.skipif(CAIRO is None, reason="no tz database on this host")
@pytest.mark.parametrize("day", [date(2026, 1, 15), date(2026, 5, 1), date(2026, 10, 20), date(2026, 11, 1)])
def test_rule_matches_system_tz_database(day):
    system = system_offset_hours(datetime(day.year, day.month, day.day, 12, 0))
    if system is None:
        pytest.skip("tz database has no Cairo entry")
    assert system == offset_hours(day)
