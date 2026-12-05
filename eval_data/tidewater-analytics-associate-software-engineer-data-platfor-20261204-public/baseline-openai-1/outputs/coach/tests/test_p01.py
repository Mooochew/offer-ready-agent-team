import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p01 import aggregate_sales

import pytest


def test_aggregates_rows_for_each_store_and_sku():
    result = aggregate_sales([
        ("s1", "tea", 2, 3.5),
        ("s1", "tea", 1, 3.5),
        ("s2", "tea", 4, 2.0),
    ])
    assert result == {("s1", "tea"): (3, 10.5), ("s2", "tea"): (4, 8.0)}


def test_empty_input_returns_empty_dict():
    assert aggregate_sales([]) == {}


def test_zero_units_produce_zero_revenue():
    assert aggregate_sales([("s1", "tea", 0, 3.5)]) == {("s1", "tea"): (0, 0.0)}


@pytest.mark.parametrize("row", [
    ("", "tea", 1, 2.0),
    ("s1", "", 1, 2.0),
    ("s1", "tea", -1, 2.0),
    ("s1", "tea", True, 2.0),
    ("s1", "tea", 1, float("inf")),
    ("s1", "tea", 1, -1.0),
    ("s1", "tea", 1),
])
def test_invalid_rows_raise_value_error(row):
    with pytest.raises(ValueError):
        aggregate_sales([row])
