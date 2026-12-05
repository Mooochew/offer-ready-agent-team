def inner_join(
    left: list[dict[str, object]],
    right: list[dict[str, object]],
    key: str,
) -> list[dict[str, object]]:
    """Hash-join left and right on key, preserving left then right order."""
    index: dict[object, list[dict[str, object]]] = {}
    for rrow in right:
        value = rrow.get(key)
        if value is not None:
            index.setdefault(value, []).append(rrow)

    result: list[dict[str, object]] = []
    for lrow in left:
        value = lrow.get(key)
        if value is None:
            continue
        for rrow in index.get(value, []):
            collisions = (set(lrow) & set(rrow)) - {key}
            if collisions:
                raise ValueError(f"column collision on {sorted(collisions)}")
            result.append({**lrow, **rrow})
    return result
