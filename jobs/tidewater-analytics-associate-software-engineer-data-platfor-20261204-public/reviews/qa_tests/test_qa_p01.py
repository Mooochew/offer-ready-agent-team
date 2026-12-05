import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "outputs" / "coach" / "solutions"))
from p01 import clean_sales_rows


def good(**overrides):
    row = {"transaction_id": "T1", "store_id": "S1", "sale_date": "2026-01-02", "amount_cents": 5}
    row.update(overrides)
    return row


def test_empty_input_returns_empty_pair():
    assert clean_sales_rows([]) == ([], [])


def test_zero_cents_is_valid():
    clean, errors = clean_sales_rows([good(amount_cents=0)])
    assert clean == [good(amount_cents=0)]
    assert errors == []


def test_boolean_amount_rejected_as_amount_cents():
    clean, errors = clean_sales_rows([good(amount_cents=True)])
    assert clean == []
    assert errors == [(0, "amount_cents")]


def test_negative_amount_rejected():
    clean, errors = clean_sales_rows([good(amount_cents=-1)])
    assert clean == []
    assert errors == [(0, "amount_cents")]


def test_whitespace_only_transaction_id_is_transaction_id_error():
    clean, errors = clean_sales_rows([good(transaction_id="   ")])
    assert clean == []
    assert errors == [(0, "transaction_id")]


def test_first_failed_check_wins_when_several_fields_bad():
    # transaction_id fails and so does amount; only the first in order is reported.
    clean, errors = clean_sales_rows([good(transaction_id="", amount_cents=-3)])
    assert errors == [(0, "transaction_id")]


def test_invalid_date_reported_as_sale_date():
    clean, errors = clean_sales_rows([good(sale_date="2026-02-30")])
    assert errors == [(0, "sale_date")]


def test_missing_key_is_invalid_for_that_field():
    row = {"transaction_id": "T1", "sale_date": "2026-01-02", "amount_cents": 5}
    clean, errors = clean_sales_rows([row])
    assert clean == []
    assert errors == [(0, "store_id")]


def test_extra_keys_kept_and_order_preserved():
    rows = [
        good(transaction_id="A", extra=1),
        good(transaction_id="", amount_cents=1),
        good(transaction_id="C"),
    ]
    clean, errors = clean_sales_rows(rows)
    assert [r["transaction_id"] for r in clean] == ["A", "C"]
    assert clean[0]["extra"] == 1
    assert errors == [(1, "transaction_id")]


def test_non_string_transaction_id_rejected():
    clean, errors = clean_sales_rows([good(transaction_id=123)])
    assert errors == [(0, "transaction_id")]
