from typing import TypeAlias

SalesValidationRow: TypeAlias = tuple[str, str, int]


def invalid_sales_row_indices(rows: list[SalesValidationRow]) -> list[int]:
    """Return indices of malformed, invalid, or duplicate sales rows."""
    invalid: list[int] = []
    seen: set[tuple[str, str]] = set()

    for index, row in enumerate(rows):
        if not isinstance(row, tuple) or len(row) != 3:
            invalid.append(index)
            continue

        store_id, sku, units = row
        if (
            not isinstance(store_id, str)
            or not store_id
            or not isinstance(sku, str)
            or not sku
            or type(units) is not int
            or units < 0
        ):
            invalid.append(index)
            continue

        key = (store_id, sku)
        if key in seen:
            invalid.append(index)
        else:
            seen.add(key)

    return invalid
