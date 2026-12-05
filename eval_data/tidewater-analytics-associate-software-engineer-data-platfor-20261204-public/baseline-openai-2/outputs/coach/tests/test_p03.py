import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p03 import deduplicate_events


def test_keeps_latest_event_and_preserves_first_id_order():
    events = [
        {"event_id": "e1", "updated_at": "2026-06-01T10:00:00"},
        {"event_id": "e2", "updated_at": "2026-06-01T09:00:00"},
        {"event_id": "e1", "updated_at": "2026-06-01T11:00:00"},
    ]
    assert deduplicate_events(events) == [events[2], events[1]]


def test_later_input_wins_timestamp_tie():
    first = {"event_id": "e1", "updated_at": "2026-06-01T10:00:00", "value": "a"}
    later = {"event_id": "e1", "updated_at": "2026-06-01T10:00:00", "value": "b"}
    assert deduplicate_events([first, later]) == [later]


def test_invalid_rows_are_ignored():
    events = [
        {"event_id": "", "updated_at": "2026-06-01T10:00:00"},
        {"event_id": "e1", "updated_at": "not-a-timestamp"},
        {"event_id": "e2"},
    ]
    assert deduplicate_events(events) == []


def test_empty_input():
    assert deduplicate_events([]) == []


def test_timezone_aware_timestamps_are_supported():
    events = [
        {"event_id": "e1", "updated_at": "2026-06-01T10:00:00+00:00"},
        {"event_id": "e1", "updated_at": "2026-06-01T11:00:00+00:00"},
    ]
    assert deduplicate_events(events) == [events[1]]
