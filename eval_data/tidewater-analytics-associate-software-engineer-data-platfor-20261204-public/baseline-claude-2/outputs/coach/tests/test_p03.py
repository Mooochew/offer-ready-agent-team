import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p03 import find_missing_dates

import pytest


def test_example_returns_gaps_in_order():
    assert find_missing_dates(["2026-03-01", "2026-03-03"], "2026-03-01", "2026-03-04") == [
        "2026-03-02",
        "2026-03-04",
    ]


def test_empty_dates_returns_full_range():
    assert find_missing_dates([], "2026-03-01", "2026-03-03") == [
        "2026-03-01",
        "2026-03-02",
        "2026-03-03",
    ]


def test_single_day_present_returns_empty():
    assert find_missing_dates(["2026-03-05"], "2026-03-05", "2026-03-05") == []


def test_single_day_missing_returns_that_day():
    assert find_missing_dates([], "2026-03-05", "2026-03-05") == ["2026-03-05"]


def test_duplicates_and_out_of_range_entries_are_ignored():
    dates = ["2026-03-02", "2026-03-02", "2026-02-27", "2026-04-01"]
    assert find_missing_dates(dates, "2026-03-01", "2026-03-03") == ["2026-03-01", "2026-03-03"]


def test_start_after_end_raises_value_error():
    with pytest.raises(ValueError):
        find_missing_dates([], "2026-03-04", "2026-03-01")


def test_invalid_date_string_raises_value_error():
    with pytest.raises(ValueError):
        find_missing_dates(["not-a-date"], "2026-03-01", "2026-03-03")
