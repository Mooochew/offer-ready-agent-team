import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p03 import keep_latest

import pytest


def test_empty_input_returns_empty_list():
    assert keep_latest([]) == []


def test_newest_record_wins_regardless_of_order():
    records = [("b", 5, 1), ("a", 3, 9), ("b", 7, 2)]
    assert keep_latest(records) == [("a", 3, 9), ("b", 7, 2)]


def test_tie_keeps_later_input_record():
    assert keep_latest([("a", 4, 1), ("a", 4, 2)]) == [("a", 4, 2)]


def test_output_is_sorted_by_key():
    records = [("c", 1, 0), ("a", 1, 0), ("b", 1, 0)]
    assert [r[0] for r in keep_latest(records)] == ["a", "b", "c"]


def test_empty_key_raises_value_error():
    with pytest.raises(ValueError):
        keep_latest([("", 1, 0)])


def test_negative_timestamp_raises_even_if_superseded():
    with pytest.raises(ValueError):
        keep_latest([("a", -1, 0), ("a", 5, 1)])
