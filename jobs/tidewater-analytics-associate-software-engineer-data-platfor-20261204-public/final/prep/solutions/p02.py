def monthly_region_totals(
    rows: list[tuple[str, str, int]],
) -> dict[tuple[str, str], int]:
    totals: dict[tuple[str, str], int] = {}
    for sale_date, region, amount_cents in rows:
        key = (sale_date[:7], region)
        totals[key] = totals.get(key, 0) + amount_cents
    return totals
