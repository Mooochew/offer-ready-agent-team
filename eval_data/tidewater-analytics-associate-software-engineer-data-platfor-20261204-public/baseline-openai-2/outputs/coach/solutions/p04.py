def top_products(sales: list[tuple[str, int]], limit: int) -> list[tuple[str, int]]:
    if limit <= 0:
        return []

    totals: dict[str, int] = {}
    for row in sales:
        if not isinstance(row, (tuple, list)) or len(row) != 2:
            continue

        product, units = row
        if not isinstance(product, str) or not product:
            continue
        if isinstance(units, bool) or not isinstance(units, int) or units < 0:
            continue

        totals[product] = totals.get(product, 0) + units

    ranked = sorted(totals.items(), key=lambda item: (-item[1], item[0]))
    return ranked[:limit]
