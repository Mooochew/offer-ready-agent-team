from datetime import date, timedelta


def find_missing_dates(dates: list[str], start: str, end: str) -> list[str]:
    """Return ISO dates in [start, end] that do not appear in dates, ascending."""
    first = date.fromisoformat(start)
    last = date.fromisoformat(end)
    if first > last:
        raise ValueError("start must not be after end")
    present = {date.fromisoformat(d) for d in dates}
    missing: list[str] = []
    current = first
    while current <= last:
        if current not in present:
            missing.append(current.isoformat())
        current += timedelta(days=1)
    return missing
