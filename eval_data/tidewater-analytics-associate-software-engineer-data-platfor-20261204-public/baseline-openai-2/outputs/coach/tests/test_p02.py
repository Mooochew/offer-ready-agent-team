import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p02 import find_invalid_sales


def test_all_valid_rows():
    rows = [
        {"store_id": "S1", "business_date": "2026-06-01", "amount_cents": 1200},
        {"store_id": "S2", "business_date": "2024-02-29", "amount_cents": 0},
    ]
    assert find_invalid_sales(rows) == []


def test_empty_input():
    assert find_invalid_sales([]) == []


def test_reports_invalid_rows_in_input_order():
    rows = [
        {"store_id": "S1", "business_date": "2026-06-01", "amount_cents": 1200},
        {"store_id": "", "business_date": "2026-06-01", "amount_cents": 1},
        {"store_id": "S2", "business_date": "2026-02-30", "amount_cents": 1},
        {"store_id": "S3", "business_date": "2026-06-01", "amount_cents": -1},
    ]
    assert find_invalid_sales(rows) == [1, 2, 3]


def test_missing_fields_and_wrong_types_are_invalid():
    rows = [
        {"store_id": "S1", "business_date": "2026-06-01"},
        {"store_id": 7, "business_date": "2026-06-01", "amount_cents": 1},
        {"store_id": "S1", "business_date": "2026-06-01", "amount_cents": True},
    ]
    assert find_invalid_sales(rows) == [0, 1, 2]


def test_whitespace_store_id_is_nonempty():
    assert find_invalid_sales([
        {"store_id": " ", "business_date": "2026-06-01", "amount_cents": 1}
    ]) == []
