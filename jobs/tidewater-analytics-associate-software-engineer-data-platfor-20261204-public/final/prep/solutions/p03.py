def latest_pipeline_status(
    events: list[tuple[str, int, str]],
) -> dict[str, str]:
    latest: dict[str, tuple[int, str]] = {}
    for pipeline_id, timestamp, status in events:
        previous = latest.get(pipeline_id)
        if previous is None or timestamp >= previous[0]:
            latest[pipeline_id] = (timestamp, status)
    return {pipeline_id: value[1] for pipeline_id, value in latest.items()}
