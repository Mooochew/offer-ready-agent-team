def find_invalid_rows(rows: list[dict[str, str | None]]) -> list[int]:
    """Return ascending 0-based indexes of invalid visit rows."""
    seen: set[str] = set()
    invalid: list[int] = []
    for index, row in enumerate(rows):
        value = row.get("visit_id")
        if value is not None and not isinstance(value, str):
            raise TypeError(f"visit_id at row {index} must be str or None")
        if value is None:
            invalid.append(index)
            continue
        cleaned = value.strip()
        if not cleaned or cleaned in seen:
            invalid.append(index)
        else:
            seen.add(cleaned)
    return invalid
