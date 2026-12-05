from typing import TypeAlias

Event: TypeAlias = tuple[str, int]


def deduplicate_events(events: list[Event]) -> list[Event]:
    """Keep the latest event per ID and sort the retained events."""
    latest: dict[str, int] = {}

    for event in events:
        if not isinstance(event, tuple) or len(event) != 2:
            raise ValueError("each event must contain an ID and timestamp")

        event_id, timestamp = event
        if not isinstance(event_id, str) or not event_id:
            raise ValueError("event ID must be a non-empty string")
        if type(timestamp) is not int or timestamp < 0:
            raise ValueError("timestamp must be a non-negative integer")

        if event_id not in latest or timestamp > latest[event_id]:
            latest[event_id] = timestamp

    return sorted(
        ((event_id, timestamp) for event_id, timestamp in latest.items()),
        key=lambda event: (event[1], event[0]),
    )
