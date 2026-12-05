VALID_STATUSES = frozenset({"success", "failed", "running"})


def latest_status_by_pipeline(runs: list[tuple[str, str]]) -> dict[str, str]:
    """Map each pipeline to the status of its last run in chronological order."""
    latest: dict[str, str] = {}
    for pipeline, status in runs:
        if not pipeline:
            raise ValueError("pipeline name must not be empty")
        if status not in VALID_STATUSES:
            raise ValueError(f"invalid status: {status!r}")
        latest[pipeline] = status
    return latest
