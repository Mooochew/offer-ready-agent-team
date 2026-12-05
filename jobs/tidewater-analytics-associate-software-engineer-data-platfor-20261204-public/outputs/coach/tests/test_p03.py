import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p03 import latest_pipeline_status


def test_greatest_timestamp_per_pipeline():
    assert latest_pipeline_status([("sales", 2, "running"), ("sales", 5, "failed"), ("stock", 3, "complete")]) == {
        "sales": "failed", "stock": "complete"
    }


def test_empty_events():
    assert latest_pipeline_status([]) == {}


def test_later_event_wins_timestamp_tie():
    assert latest_pipeline_status([("sales", 5, "failed"), ("sales", 5, "complete")]) == {"sales": "complete"}


def test_negative_timestamp_and_out_of_order_events():
    assert latest_pipeline_status([("sales", 0, "new"), ("sales", -2, "old")]) == {"sales": "new"}
