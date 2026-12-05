from typing import Any


def find_duplicate_rows(rows: list[dict[str, Any]], key_fields: tuple[str, ...]) -> list[dict[str, Any]]:
    """Return rows whose key already appeared earlier, in input order."""
    if not key_fields:
        raise ValueError("key_fields must not be empty")
    seen: set[tuple[Any, ...]] = set()
    duplicates: list[dict[str, Any]] = []
    for row in rows:
        key = tuple(row[field] for field in key_fields)
        if key in seen:
            duplicates.append(row)
        else:
            seen.add(key)
    return duplicates
