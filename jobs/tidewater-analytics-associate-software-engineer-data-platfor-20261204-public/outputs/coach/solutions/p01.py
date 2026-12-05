from datetime import date


def clean_sales_rows(
    rows: list[dict[str, object]],
) -> tuple[list[dict[str, object]], list[tuple[int, str]]]:
    clean: list[dict[str, object]] = []
    errors: list[tuple[int, str]] = []

    for index, row in enumerate(rows):
        transaction_id = row.get("transaction_id")
        store_id = row.get("store_id")
        sale_date = row.get("sale_date")
        amount_cents = row.get("amount_cents")

        if not isinstance(transaction_id, str) or not transaction_id.strip():
            errors.append((index, "transaction_id"))
        elif not isinstance(store_id, str) or not store_id.strip():
            errors.append((index, "store_id"))
        elif not isinstance(sale_date, str) or not _valid_date(sale_date):
            errors.append((index, "sale_date"))
        elif (
            not isinstance(amount_cents, int)
            or isinstance(amount_cents, bool)
            or amount_cents < 0
        ):
            errors.append((index, "amount_cents"))
        else:
            cleaned = dict(row)
            cleaned["transaction_id"] = transaction_id.strip()
            cleaned["store_id"] = store_id.strip()
            clean.append(cleaned)

    return clean, errors


def _valid_date(value: str) -> bool:
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True
