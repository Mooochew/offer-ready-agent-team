"""Cancel a job: mark it and all its open tasks cancelled, and clear ACTIVE.

  cancel_job.py [<slug>]      defaults to jobs/ACTIVE

Cancelled tasks make the board stop pinging the Manager for this job.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import common  # noqa: E402


def cancel(slug: str) -> list[str]:
    import task as task_lib

    # Mark the job first, so the Manager can't create or dispatch a task in between.
    state = common.read_job_state(slug)
    state.update({"slug": slug, "status": "cancelled", "finished": common.now_iso()})
    common.write_job_state(slug, state)

    cancelled_tasks = []
    for task in task_lib.load_tasks(slug):
        if task.status in task_lib.OPEN_STATUSES:
            task_lib.set_status(slug, task.task_id, "cancelled", note="job cancelled")
            cancelled_tasks.append(task.task_id)

    if common.read_active() == slug:
        common.clear_active()
    common.append_log(slug, "job cancelled" + (f"; tasks cancelled: {', '.join(cancelled_tasks)}" if cancelled_tasks else ""))
    return cancelled_tasks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cancel a job and clear ACTIVE.")
    parser.add_argument("slug", nargs="?", help="job slug (default: jobs/ACTIVE)")
    args = parser.parse_args(argv)

    try:
        slug = common.resolve_job(args.slug)
    except (SystemExit, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    if common.read_job_state(slug).get("status") in ("cancelled", "done"):
        print(f"job {slug} is already {common.read_job_state(slug)['status']}")
        if common.read_active() == slug:
            common.clear_active()
        return 0

    cancelled_tasks = cancel(slug)
    print(f"cancelled {slug}" + (f" and tasks {', '.join(cancelled_tasks)}" if cancelled_tasks else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
