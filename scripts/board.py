"""Status board: the task table, and the deterministic completion pings to the Manager.

  board.py              print the board once
  board.py --watch      redraw every 2 s; when a task turns done, blocked or cancelled, send
                        "[auto] <ID> <status> (<role>)" to the Manager pane, once per transition

Dedup state lives in .herdr/board_state.json. No pings while .herdr/dry_run exists or for a
cancelled job (the state is still recorded, so nothing is replayed later). The job that is
already active when the board starts is recorded silently, so a restart never replays pings.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import common  # noqa: E402
import herdr_client  # noqa: E402
import task as task_lib  # noqa: E402

PING_STATUSES = {"done", "blocked", "cancelled"}


def state_path() -> Path:
    return common.herdr_dir() / "board_state.json"


def dry_run_active() -> bool:
    return (common.herdr_dir() / "dry_run").exists()


def load_state() -> dict:
    return common.read_json(state_path(), default={"jobs": {}}) or {"jobs": {}}


def save_state(state: dict) -> None:
    common.write_json(state_path(), state)


def find_transitions(state: dict, slug: str, statuses: dict[str, tuple[str, str]]) -> list[tuple[str, str, str]]:
    """Compare current (status, role) per task with the recorded state; update it in place.

    Returns (task_id, status, role) for tasks that newly reached a ping status.
    """
    seen = state.setdefault("jobs", {}).setdefault(slug, {})
    transitions = []
    for task_id, (status, role) in statuses.items():
        previous = seen.get(task_id)
        seen[task_id] = status
        if previous == status:
            continue
        if status in PING_STATUSES:
            transitions.append((task_id, status, role))
    return transitions


def prime_state(state: dict) -> None:
    """Record the already-active job's statuses without pinging (used at board startup)."""
    slug = common.read_active()
    if not slug or slug in state.get("jobs", {}):
        return
    statuses = {task.task_id: (task.status, task.role) for task in task_lib.load_tasks(slug)}
    find_transitions(state, slug, statuses)
    save_state(state)


def ping_text(task_id: str, status: str, role: str) -> str:
    return f"[auto] {task_id} {status} ({role})"


def send_ping(text: str) -> bool:
    manager = herdr_client.load_panes().get("panes", {}).get("manager")
    if not manager:
        return False
    try:
        herdr_client.run(manager["pane_id"], text)
        return True
    except herdr_client.HerdrError:
        return False


def tick(state: dict, sender=send_ping) -> list[str]:
    """One watch cycle: find transitions for the active job and ping. Returns pings sent."""
    slug = common.read_active()
    if not slug:
        return []
    try:
        tasks = task_lib.load_tasks(slug)
    except (ValueError, OSError):
        return []
    statuses = {task.task_id: (task.status, task.role) for task in tasks}
    transitions = find_transitions(state, slug, statuses)
    save_state(state)

    if not transitions:
        return []
    if dry_run_active() or common.read_job_state(slug).get("status") == "cancelled":
        return []

    sent = []
    for task_id, status, role in transitions:
        text = ping_text(task_id, status, role)
        if sender(text):
            common.append_log(slug, f"board pinged manager: {text}")
            sent.append(text)
        else:
            common.append_log(slug, f"board could not ping manager: {text}")
    return sent


def render(slug: str | None) -> str:
    lines = [f"Offer Ready board  {time.strftime('%H:%M:%S')}"]
    if dry_run_active():
        lines.append("DRY RUN: pings are off")
    if not slug:
        lines.append("no active job")
        return "\n".join(lines)
    state = common.read_job_state(slug)
    lines.append(f"job {slug}  [{state.get('status', '?')}]")
    lines.append("")
    lines.append(task_lib.format_table(task_lib.load_tasks(slug)))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Show the task board; with --watch, ping the Manager on transitions.")
    parser.add_argument("--watch", action="store_true", help="redraw and ping until stopped")
    parser.add_argument("--interval", type=float, default=2.0, help="seconds between redraws (default 2)")
    args = parser.parse_args(argv)

    if not args.watch:
        print(render(common.read_active()))
        return 0

    state = load_state()
    prime_state(state)
    while True:
        tick(state)
        print("\033[2J\033[H" + render(common.read_active()), flush=True)
        time.sleep(args.interval)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(0)
