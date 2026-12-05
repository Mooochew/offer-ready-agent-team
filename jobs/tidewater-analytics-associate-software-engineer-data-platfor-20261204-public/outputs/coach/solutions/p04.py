def check_daily_load(
    rows: list[tuple[str, str, int]],
    required_stores: set[str],
    min_rows_per_store: int,
) -> list[str]:
    counts: dict[str, int] = {}
    for _, store_id, _ in rows:
        counts[store_id] = counts.get(store_id, 0) + 1

    issues: list[str] = []
    for store_id in sorted(required_stores):
        if counts.get(store_id, 0) == 0:
            issues.append(f"missing_store:{store_id}")
    for store_id in sorted(required_stores):
        count = counts.get(store_id, 0)
        if count > 0 and count < min_rows_per_store:
            issues.append(f"low_count:{store_id}:{count}")
    for index, (_, _, amount_cents) in enumerate(rows):
        if amount_cents < 0:
            issues.append(f"negative_amount:{index}")
    return issues
