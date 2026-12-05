import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p01 import aggregate_sales


def test_aggregates_matching_store_and_date():
    rows = [
        {"store_id": "S1", "business_date": "2026-06-01", "amount_cents": 1200},
        {"store_id": "S1", "business_date": "2026-06-01", "amount_cents": 300},
        {"store_id": "S2", "business_date": "2026-06-01", "amount_cents": 700},
    ]
    assert aggregate_sales(rows) == {
        ("S1", "2026-06-01"): 1500,
        ("S2", "2026-06-01"): 700,
    }


def test_empty_input_returns_empty_dictionary():
    assert aggregate_sales([]) == {}


def test_skips_invalid_rows():
    rows = [
        {"store_id": "", "business_date": "2026-06-01", "amount_cents": 2},
        {"store_id": "S1", "business_date": 20260601, "amount_cents": 2},
        {"store_id": "S1", "business_date": "2026-06-01", "amount_cents": -1},
        {"store_id": "S1", "business_date": "2026-06-01", "amount_cents": True},
        {"store_id": "S1", "business_date": "2026-06-01"},
    ]
    assert aggregate_sales(rows) == {}


def test_zero_amount_is_valid_and_whitespace_store_is_nonempty():
    rows = [
        {"store_id": " ", "business_date": "", "amount_cents": 0},
    ]
    assert aggregate_sales(rows) == {(" ", ""): 0}


def test_keys_keep_first_valid_occurrence_order():
    rows = [
        {"store_id": "B", "business_date": "d", "amount_cents": 1},
        {"store_id": "A", "business_date": "d", "amount_cents": 1},
        {"store_id": "B", "business_date": "d", "amount_cents": 2},
    ]
    assert list(aggregate_sales(rows)) == [("B", "d"), ("A", "d")]
