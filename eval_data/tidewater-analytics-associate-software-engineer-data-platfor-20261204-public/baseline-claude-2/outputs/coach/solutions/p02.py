from typing import Any


def total_quantity_by_store_day(rows: list[dict[str, Any]]) -> dict[tuple[str, str], int]:
    """Sum quantity for each (store_id, sale_date) pair."""
    totals: dict[tuple[str, str], int] = {}
    for row in rows:
        quantity = row["quantity"]
        if not isinstance(quantity, int) or isinstance(quantity, bool):
            raise TypeError("quantity must be an int")
        key = (row["store_id"], row["sale_date"])
        totals[key] = totals.get(key, 0) + quantity
    return totals
