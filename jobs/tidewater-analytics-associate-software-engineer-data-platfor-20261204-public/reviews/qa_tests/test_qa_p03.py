import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "outputs" / "coach" / "solutions"))
from p03 import latest_pipeline_status


def test_empty_input_returns_empty_dict():
    assert latest_pipeline_status([]) == {}


def test_tie_later_in_input_wins():
    events = [("p", 5, "failed"), ("p", 5, "complete")]
    assert latest_pipeline_status(events) == {"p": "complete"}


def test_tie_later_in_input_wins_reversed_order():
    events = [("p", 5, "complete"), ("p", 5, "failed")]
    assert latest_pipeline_status(events) == {"p": "failed"}


def test_negative_timestamps_ordered_numerically():
    events = [("p", -1, "old"), ("p", -10, "older"), ("p", 0, "newest")]
    assert latest_pipeline_status(events) == {"p": "newest"}


def test_input_order_does_not_override_greater_timestamp():
    events = [("p", 9, "late-ts"), ("p", 2, "early-ts-but-last")]
    assert latest_pipeline_status(events) == {"p": "late-ts"}


def test_input_not_mutated():
    events = [("p", 1, "a"), ("p", 2, "b")]
    snapshot = list(events)
    latest_pipeline_status(events)
    assert events == snapshot
