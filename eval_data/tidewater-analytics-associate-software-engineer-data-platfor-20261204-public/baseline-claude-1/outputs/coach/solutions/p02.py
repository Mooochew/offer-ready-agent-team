def total_sales_by_store(sales: list[tuple[str, int]]) -> dict[str, int]:
    """Sum amount_cents per store_id and return the totals with keys in ascending order."""
    totals: dict[str, int] = {}
    for store_id, cents in sales:
        if not store_id or not isinstance(store_id, str):
            raise ValueError("store_id must be a non-empty string")
        if not isinstance(cents, int) or isinstance(cents, bool) or cents < 0:
            raise ValueError(f"invalid amount for store {store_id!r}: {cents!r}")
        totals[store_id] = totals.get(store_id, 0) + cents
    return dict(sorted(totals.items()))
