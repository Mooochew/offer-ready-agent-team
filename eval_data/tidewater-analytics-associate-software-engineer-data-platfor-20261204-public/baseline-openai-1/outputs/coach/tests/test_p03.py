import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p03 import deduplicate_events

import pytest


def test_keeps_latest_event_and_sorts_results():
    assert deduplicate_events([("a", 3), ("b", 2), ("a", 5)]) == [("b", 2), ("a", 5)]


def test_equal_timestamps_sort_by_event_id():
    assert deduplicate_events([("z", 4), ("a", 4)]) == [("a", 4), ("z", 4)]


def test_tied_duplicate_timestamp_keeps_one_event():
    assert deduplicate_events([("a", 4), ("a", 4)]) == [("a", 4)]


def test_empty_input_returns_empty_list():
    assert deduplicate_events([]) == []


@pytest.mark.parametrize("event", [
    ("", 1),
    ("a", -1),
    ("a", True),
    ("a",),
])
def test_invalid_events_raise_value_error(event):
    with pytest.raises(ValueError):
        deduplicate_events([event])
