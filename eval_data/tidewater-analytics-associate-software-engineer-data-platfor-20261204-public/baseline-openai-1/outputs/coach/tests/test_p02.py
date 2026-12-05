import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p02 import invalid_sales_row_indices

import pytest


def test_valid_unique_rows_have_no_invalid_indices():
    assert invalid_sales_row_indices([("s1", "tea", 2), ("s2", "rice", 0)]) == []


def test_duplicate_key_marks_later_valid_row():
    assert invalid_sales_row_indices([("s1", "tea", 2), ("s1", "tea", 3)]) == [1]


def test_invalid_row_does_not_reserve_duplicate_key():
    rows = [("s1", "tea", -1), ("s1", "tea", 3)]
    assert invalid_sales_row_indices(rows) == [0]


def test_empty_input_returns_empty_list():
    assert invalid_sales_row_indices([]) == []


@pytest.mark.parametrize("row", [
    ("", "tea", 1),
    ("s1", "", 1),
    ("s1", "tea", -1),
    ("s1", "tea", True),
    ("s1", "tea"),
])
def test_malformed_or_invalid_rows_are_reported(row):
    assert invalid_sales_row_indices([row]) == [0]
