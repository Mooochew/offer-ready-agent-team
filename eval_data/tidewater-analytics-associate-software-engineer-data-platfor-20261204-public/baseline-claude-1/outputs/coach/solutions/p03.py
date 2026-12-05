def keep_latest(records: list[tuple[str, int, int]]) -> list[tuple[str, int, int]]:
    """Keep the newest record per key; on ties the later input record wins."""
    latest: dict[str, tuple[str, int, int]] = {}
    for record in records:
        key, updated_at, _value = record
        if not key or not isinstance(key, str):
            raise ValueError("key must be a non-empty string")
        if not isinstance(updated_at, int) or updated_at < 0:
            raise ValueError("updated_at must be a non-negative int")
        current = latest.get(key)
        if current is None or updated_at >= current[1]:
            latest[key] = record
    return [latest[key] for key in sorted(latest)]
