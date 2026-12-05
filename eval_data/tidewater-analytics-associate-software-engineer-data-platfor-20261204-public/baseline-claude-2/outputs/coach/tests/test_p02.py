import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p02 import total_quantity_by_store_day

import pytest


def test_empty_rows_returns_empty_dict():
    assert total_quantity_by_store_day([]) == {}


def test_sums_per_store_and_day():
    rows = [
        {"store_id": "S1", "sale_date": "2026-03-01", "quantity": 2},
        {"store_id": "S1", "sale_date": "2026-03-01", "quantity": 3},
        {"store_id": "S1", "sale_date": "2026-03-02", "quantity": 1},
    ]
    assert total_quantity_by_store_day(rows) == {("S1", "2026-03-01"): 5, ("S1", "2026-03-02"): 1}


def test_different_stores_are_kept_separate():
    rows = [
        {"store_id": "S1", "sale_date": "2026-03-01", "quantity": 4},
        {"store_id": "S2", "sale_date": "2026-03-01", "quantity": 7},
    ]
    assert total_quantity_by_store_day(rows) == {("S1", "2026-03-01"): 4, ("S2", "2026-03-01"): 7}


def test_negative_quantities_are_netted():
    rows = [
        {"store_id": "S1", "sale_date": "2026-03-01", "quantity": 5},
        {"store_id": "S1", "sale_date": "2026-03-01", "quantity": -2},
    ]
    assert total_quantity_by_store_day(rows) == {("S1", "2026-03-01"): 3}


def test_bool_quantity_raises_type_error():
    rows = [{"store_id": "S1", "sale_date": "2026-03-01", "quantity": True}]
    with pytest.raises(TypeError):
        total_quantity_by_store_day(rows)


def test_string_quantity_raises_type_error():
    rows = [{"store_id": "S1", "sale_date": "2026-03-01", "quantity": "3"}]
    with pytest.raises(TypeError):
        total_quantity_by_store_day(rows)


def test_missing_key_raises_key_error():
    with pytest.raises(KeyError):
        total_quantity_by_store_day([{"store_id": "S1", "quantity": 1}])
