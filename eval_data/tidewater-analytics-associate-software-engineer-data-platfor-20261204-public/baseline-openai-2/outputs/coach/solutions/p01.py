def aggregate_sales(rows: list[dict[str, object]]) -> dict[tuple[str, str], int]:
    totals: dict[tuple[str, str], int] = {}

    for row in rows:
        store_id = row.get("store_id")
        business_date = row.get("business_date")
        amount_cents = row.get("amount_cents")

        if not isinstance(store_id, str) or not store_id:
            continue
        if not isinstance(business_date, str):
            continue
        if isinstance(amount_cents, bool) or not isinstance(amount_cents, int):
            continue
        if amount_cents < 0:
            continue

        key = (store_id, business_date)
        totals[key] = totals.get(key, 0) + amount_cents

    return totals
