import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "outputs" / "coach" / "solutions"))
from p04 import check_daily_load


def test_empty_rows_report_all_required_stores_missing_only():
    result = check_daily_load([], {"B", "A"}, 3)
    assert result == ["missing_store:A", "missing_store:B"]


def test_empty_required_set_produces_no_store_messages():
    rows = [("2026-01-01", "X", 1)]
    assert check_daily_load(rows, set(), 5) == []


def test_min_rows_zero_never_low_count():
    rows = [("2026-01-01", "A", 1)]
    assert check_daily_load(rows, {"A"}, 0) == []


def test_low_count_at_exact_boundary_not_reported():
    rows = [("2026-01-01", "A", 1), ("2026-01-02", "A", 1)]
    assert check_daily_load(rows, {"A"}, 2) == []


def test_low_count_one_below_boundary_reported():
    rows = [("2026-01-01", "A", 1)]
    assert check_daily_load(rows, {"A"}, 2) == ["low_count:A:1"]


def test_negative_reported_for_non_required_store():
    rows = [("2026-01-01", "Z", -4)]
    assert check_daily_load(rows, set(), 0) == ["negative_amount:0"]


def test_message_order_missing_then_low_then_negative_and_sorted():
    rows = [
        ("2026-01-01", "C", -1),
        ("2026-01-01", "B", 1),
        ("2026-01-01", "C", 1),
    ]
    result = check_daily_load(rows, {"A", "B", "C", "D"}, 2)
    assert result == [
        "missing_store:A",
        "missing_store:D",
        "low_count:B:1",
        "negative_amount:0",
    ]


def test_zero_amount_is_not_negative():
    rows = [("2026-01-01", "A", 0), ("2026-01-02", "A", 0)]
    assert check_daily_load(rows, {"A"}, 2) == []


def test_store_sort_is_unicode_ascending():
    rows = []
    result = check_daily_load(rows, {"b", "B", "a"}, 1)
    assert result == ["missing_store:B", "missing_store:a", "missing_store:b"]
