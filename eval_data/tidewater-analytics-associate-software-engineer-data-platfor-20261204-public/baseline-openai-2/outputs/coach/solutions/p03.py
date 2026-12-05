from datetime import datetime


def deduplicate_events(events: list[dict[str, str]]) -> list[dict[str, str]]:
    latest: dict[str, tuple[datetime, int, dict[str, str]]] = {}

    for index, event in enumerate(events):
        event_id = event.get("event_id")
        updated_at = event.get("updated_at")
        if not isinstance(event_id, str) or not event_id:
            continue
        if not isinstance(updated_at, str):
            continue

        try:
            timestamp = datetime.fromisoformat(updated_at)
        except ValueError:
            continue

        current = latest.get(event_id)
        if current is None or timestamp >= current[0]:
            latest[event_id] = (timestamp, index, event)

    return [item[2] for item in latest.values()]
