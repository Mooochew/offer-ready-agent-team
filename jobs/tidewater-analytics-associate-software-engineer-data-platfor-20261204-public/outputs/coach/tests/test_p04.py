import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p04 import check_daily_load


def test_missing_low_count_and_bad_amount_order():
    rows = [("2026-01-01", "A", 2), ("2026-01-01", "A", -1), ("2026-01-01", "C", -4)]
    assert check_daily_load(rows, {"B", "A", "C"}, 3) == [
        "missing_store:B", "low_count:A:2", "low_count:C:1", "negative_amount:1", "negative_amount:2"
    ]


def test_empty_rows_report_sorted_missing_stores():
    assert check_daily_load([], {"B", "A"}, 1) == ["missing_store:A", "missing_store:B"]


def test_zero_threshold_and_empty_required_set():
    assert check_daily_load([("2026-01-01", "X", 1)], {"X"}, 0) == []
    assert check_daily_load([("2026-01-01", "X", -1)], set(), 10) == ["negative_amount:0"]


def test_exact_minimum_count_is_not_low():
    rows = [("2026-01-01", "A", 0), ("2026-01-01", "A", 1)]
    assert check_daily_load(rows, {"A"}, 2) == []
