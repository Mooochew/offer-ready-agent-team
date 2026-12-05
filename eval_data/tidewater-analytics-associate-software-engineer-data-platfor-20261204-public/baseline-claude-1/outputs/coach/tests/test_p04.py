import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p04 import inner_join

import pytest


def test_empty_left_returns_empty_list():
    assert inner_join([], [{"id": 1, "b": 2}], "id") == []


def test_one_to_one_join_merges_rows():
    left = [{"id": 1, "a": "x"}]
    right = [{"id": 1, "b": "p"}]
    assert inner_join(left, right, "id") == [{"id": 1, "a": "x", "b": "p"}]


def test_many_to_many_yields_all_pairs_in_order():
    left = [{"id": 1, "a": "x"}, {"id": 2, "a": "y"}]
    right = [{"id": 1, "b": "p"}, {"id": 1, "b": "q"}, {"id": 2, "b": "r"}]
    assert inner_join(left, right, "id") == [
        {"id": 1, "a": "x", "b": "p"},
        {"id": 1, "a": "x", "b": "q"},
        {"id": 2, "a": "y", "b": "r"},
    ]


def test_rows_with_missing_or_none_key_are_skipped():
    left = [{"a": 1}, {"id": None, "a": 2}, {"id": 3, "a": 3}]
    right = [{"id": 3, "b": 4}, {"b": 5}]
    assert inner_join(left, right, "id") == [{"id": 3, "a": 3, "b": 4}]


def test_no_matches_returns_empty_list():
    assert inner_join([{"id": 1, "a": 1}], [{"id": 2, "b": 2}], "id") == []


def test_shared_non_key_column_raises_value_error():
    with pytest.raises(ValueError):
        inner_join([{"id": 1, "v": 1}], [{"id": 1, "v": 2}], "id")
