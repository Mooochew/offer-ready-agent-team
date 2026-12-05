import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p02 import total_sales_by_store

import pytest


def test_empty_input_returns_empty_dict():
    assert total_sales_by_store([]) == {}


def test_amounts_are_summed_per_store():
    sales = [("S2", 500), ("S1", 250), ("S2", 125)]
    assert total_sales_by_store(sales) == {"S1": 250, "S2": 625}


def test_keys_are_in_ascending_order():
    result = total_sales_by_store([("S3", 1), ("S1", 2), ("S2", 3)])
    assert list(result) == ["S1", "S2", "S3"]


def test_zero_amounts_are_allowed():
    assert total_sales_by_store([("S1", 0)]) == {"S1": 0}


def test_negative_amount_raises_value_error():
    with pytest.raises(ValueError):
        total_sales_by_store([("S1", -5)])


def test_empty_store_id_raises_value_error():
    with pytest.raises(ValueError):
        total_sales_by_store([("", 10)])


def test_bool_amount_raises_value_error():
    with pytest.raises(ValueError):
        total_sales_by_store([("S1", True)])
