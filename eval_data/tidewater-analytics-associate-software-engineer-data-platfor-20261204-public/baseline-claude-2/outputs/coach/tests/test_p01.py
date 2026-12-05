import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p01 import find_duplicate_rows

import pytest


def test_empty_rows_returns_empty_list():
    assert find_duplicate_rows([], ("sku",)) == []


def test_no_duplicates_returns_empty_list():
    rows = [{"sku": "A"}, {"sku": "B"}]
    assert find_duplicate_rows(rows, ("sku",)) == []


def test_returns_later_occurrences_in_input_order():
    rows = [{"sku": "A", "n": 1}, {"sku": "B", "n": 2}, {"sku": "A", "n": 3}, {"sku": "A", "n": 4}]
    assert find_duplicate_rows(rows, ("sku",)) == [{"sku": "A", "n": 3}, {"sku": "A", "n": 4}]


def test_fields_outside_key_are_ignored():
    rows = [{"store_id": 1, "sku": "A", "note": "x"}, {"store_id": 1, "sku": "A", "note": "y"}]
    assert find_duplicate_rows(rows, ("store_id", "sku")) == [rows[1]]


def test_empty_key_fields_raises_value_error():
    with pytest.raises(ValueError):
        find_duplicate_rows([{"sku": "A"}], ())


def test_missing_key_field_raises_key_error():
    with pytest.raises(KeyError):
        find_duplicate_rows([{"sku": "A"}], ("store_id",))
