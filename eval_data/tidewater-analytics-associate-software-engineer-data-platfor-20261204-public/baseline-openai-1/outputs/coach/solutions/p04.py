def quality_metrics(loaded: int, rejected: int) -> dict[str, int | float]:
    """Return loaded/rejected counts and the fraction of records rejected."""
    if type(loaded) is not int or loaded < 0:
        raise ValueError("loaded must be a non-negative integer")
    if type(rejected) is not int or rejected < 0:
        raise ValueError("rejected must be a non-negative integer")

    total = loaded + rejected
    rejection_rate = rejected / total if total else 0.0
    return {
        "loaded": loaded,
        "rejected": rejected,
        "rejection_rate": rejection_rate,
    }
