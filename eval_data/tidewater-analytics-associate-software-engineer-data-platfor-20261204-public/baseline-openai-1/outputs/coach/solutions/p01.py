from math import isfinite
from typing import TypeAlias

SalesRow: TypeAlias = tuple[str, str, int, float]


def aggregate_sales(rows: list[SalesRow]) -> dict[tuple[str, str], tuple[int, float]]:
    """Aggregate units and revenue for each store and SKU."""
    totals: dict[tuple[str, str], tuple[int, float]] = {}

    for row in rows:
        if not isinstance(row, tuple) or len(row) != 4:
            raise ValueError("each row must contain four fields")

        store_id, sku, units, unit_price = row
        if not isinstance(store_id, str) or not store_id:
            raise ValueError("store ID must be a non-empty string")
        if not isinstance(sku, str) or not sku:
            raise ValueError("SKU must be a non-empty string")
        if type(units) is not int or units < 0:
            raise ValueError("units must be a non-negative integer")
        if isinstance(unit_price, bool) or not isinstance(unit_price, (int, float)):
            raise ValueError("unit price must be a number")
        if not isfinite(unit_price) or unit_price < 0:
            raise ValueError("unit price must be finite and non-negative")

        key = (store_id, sku)
        old_units, old_revenue = totals.get(key, (0, 0.0))
        totals[key] = (old_units + units, old_revenue + units * unit_price)

    return totals
