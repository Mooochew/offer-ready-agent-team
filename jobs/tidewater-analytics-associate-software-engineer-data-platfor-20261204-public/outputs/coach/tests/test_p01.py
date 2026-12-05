import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p01 import clean_sales_rows


def row(**changes):
    data = {"transaction_id": "T1", "store_id": "S1", "sale_date": "2026-01-02", "amount_cents": 5}
    data.update(changes)
    return data


def test_normalizes_whitespace_and_keeps_extra_keys():
    assert clean_sales_rows([row(transaction_id=" T1 ", store_id=" S1 ", note="x")]) == (
        [row(transaction_id="T1", store_id="S1", note="x")], []
    )


def test_empty_input():
    assert clean_sales_rows([]) == ([], [])


def test_first_invalid_field_and_order():
    rows = [row(transaction_id=" ", store_id=""), row(sale_date="2026-02-30"), row(amount_cents=True)]
    assert clean_sales_rows(rows) == ([], [(0, "transaction_id"), (1, "sale_date"), (2, "amount_cents")])


def test_missing_field_and_zero_amount():
    missing = {"store_id": "S", "sale_date": "2026-01-01", "amount_cents": 0}
    assert clean_sales_rows([missing, row(amount_cents=0)]) == (
        [row(amount_cents=0)], [(0, "transaction_id")]
    )
