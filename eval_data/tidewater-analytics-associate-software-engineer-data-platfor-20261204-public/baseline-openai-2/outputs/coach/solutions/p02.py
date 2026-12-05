from datetime import date


def find_invalid_sales(rows: list[dict[str, object]]) -> list[int]:
    invalid_indexes: list[int] = []

    for index, row in enumerate(rows):
        store_id = row.get("store_id")
        business_date = row.get("business_date")
        amount_cents = row.get("amount_cents")

        valid_store = isinstance(store_id, str) and bool(store_id)
        valid_date = False
        if isinstance(business_date, str):
            try:
                parsed_date = date.fromisoformat(business_date)
                valid_date = parsed_date.isoformat() == business_date
            except ValueError:
                valid_date = False
        valid_amount = (
            isinstance(amount_cents, int)
            and not isinstance(amount_cents, bool)
            and amount_cents >= 0
        )

        if not (valid_store and valid_date and valid_amount):
            invalid_indexes.append(index)

    return invalid_indexes
