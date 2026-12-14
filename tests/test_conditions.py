import json
from pathlib import Path

import pytest

from striya_plan.conditions import (
    DAY_ID_BASE,
    ConditionSpec,
    build_condition,
    day_condition,
    day_id,
    styria_conditions,
    time_condition,
    to_json,
)

GOLDEN = Path(__file__).parent / "golden"


def test_summer_day_ids_start_at_75_for_monday():
    assert day_id(0, "summer") == 75
    assert day_id(4, "summer") == 79  # Friday
    assert day_id(6, "summer") == 81  # Sunday
    assert DAY_ID_BASE == 75


def test_winter_day_ids_move_one_day_earlier():
    assert day_id(4, "winter") == 78  # Friday -> Thursday
    assert day_id(6, "winter") == 80  # Sunday -> Saturday


def test_winter_monday_wraps_to_sunday():
    assert day_id(0, "winter") == 81


def test_invalid_weekday_index():
    with pytest.raises(ValueError):
        day_id(7, "summer")


def test_time_and_day_entries_have_the_plugin_shape():
    assert time_condition("23:55", 1) == {"if": 47, "op": 1, "value_1": "23:55", "value_2": ""}
    assert day_condition(4, "summer") == {"if": 79, "op": 2, "value_1": "", "value_2": ""}


def test_build_condition_orders_days_then_window():
    block = build_condition(
        ConditionSpec(
            name="register",
            mode="summer",
            start_hm="00:00",
            end_hm="00:40",
            weekdays=(4, 5),
            then=({"then": 17, "value": "autostyria_register", "value_2": ""},),
        )
    )
    assert block["Enabled"] is True
    assert [entry["if"] for entry in block["if"]] == [79, 80, 47, 47]
    assert block["then"] == [{"then": 17, "value": "autostyria_register", "value_2": ""}]


def test_disabled_spec():
    block = build_condition(ConditionSpec("x", "summer", "00:00", "00:10", enabled=False))
    assert block["Enabled"] is False


def test_styria_conditions_cover_the_four_phases():
    blocks = styria_conditions("summer", (4, 5))
    assert len(blocks) == 4
    windows = [(block["if"][-2]["value_1"], block["if"][-1]["value_1"]) for block in blocks]
    assert windows == [("23:55", "00:35"), ("00:00", "00:40"), ("00:46", "00:58"), ("01:05", "01:20")]


def test_winter_windows_are_one_hour_earlier():
    blocks = styria_conditions("winter", (4, 5))
    windows = [(block["if"][-2]["value_1"], block["if"][-1]["value_1"]) for block in blocks]
    assert windows == [("22:55", "23:35"), ("23:00", "23:40"), ("23:46", "23:58"), ("00:05", "00:20")]


@pytest.mark.parametrize("mode", ["summer", "winter"])
def test_golden_files(mode):
    produced = to_json(styria_conditions(mode, (4, 5)))
    expected = (GOLDEN / f"styria_{mode}.json").read_text(encoding="utf-8")
    assert json.loads(produced) == json.loads(expected)
    assert produced == expected
