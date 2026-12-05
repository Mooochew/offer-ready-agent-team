"""Dispatch a task to an agent with a fresh context (PLAN.md "Fresh context for every task").

  nudge.py <role> <task_id> [--job SLUG]
  nudge.py <role> --line "<text>" [--no-reset]

Sequence: wait for the pane to be idle -> send /clear (Claude Code) or /new (Codex) ->
confirm the reset landed -> wait for idle again -> send one self-contained line.
On any timeout the task is marked blocked (the Job page shows it) and the exit code is 1.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import common  # noqa: E402
import herdr_client  # noqa: E402

# Text a pane shows once a reset has landed. Fake agents print "fresh session". Real tools are
# confirmed by the screen changing after the reset (Herdr agent detection then reports idle).
RESET_MARKERS = {"fake": ["fresh session"]}

# Menus a reset can open, keyed by tool. Codex 0.17x asks where a /new conversation runs; Enter keeps
# the highlighted first option ("Use current Git worktree"). Typing the task into it instead would
# pick "Create new Git worktree" and drop the start of the line.
RESET_MENUS = {"codex": ["Where should the new conversation run?"]}


class NudgeError(RuntimeError):
    pass


def idle_timeout() -> float:
    return float(os.environ.get("NUDGE_IDLE_TIMEOUT", "120"))


def reset_timeout() -> float:
    return float(os.environ.get("NUDGE_RESET_TIMEOUT", "30"))


def dispatch_text(role: str, slug: str, task_id: str) -> str:
    task_file = f"jobs/{slug}/tasks/{task_id}-{role}.md"
    title = common.ROLE_TITLES[role]
    return f"You are the {title}. Read team/PROTOCOL.md and team/roles/{role}.md, then do {task_file}."


def new_job_text(slug: str) -> str:
    """The Manager's first line on a job. It starts a fresh session, so it carries the role like a worker's."""
    title = common.ROLE_TITLES["manager"]
    return f"You are the {title}. Read team/PROTOCOL.md and team/roles/manager.md. New client job: jobs/{slug}/request.md"


def pane_for(role: str) -> dict:
    panes = herdr_client.load_panes().get("panes", {})
    if role not in panes:
        raise NudgeError(f"no pane for {role} in .herdr/panes.json; is the team launched?")
    return panes[role]


def menu_showing(screen: str, tool: str, kind: str) -> bool:
    """A reset menu is on screen and not yet answered (no reset marker printed after it)."""
    for prompt in RESET_MENUS.get(tool, []):
        position = screen.rfind(prompt)
        if position >= 0:
            after = screen[position:]
            return not any(marker in after for marker in RESET_MARKERS.get(kind, []))
    return False


def confirm_reset(pane_id: str, kind: str, tool: str, before: str, timeout: float) -> bool:
    """True once the reset has landed. A reset menu that appears meanwhile is answered with Enter."""
    markers = RESET_MARKERS.get(kind, [])
    before_count = sum(before.count(marker) for marker in markers)
    baseline = before
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        time.sleep(0.2)
        now = herdr_client.screen(pane_id)
        if menu_showing(now, tool, kind):
            if baseline is before:
                herdr_client.keys(pane_id, "enter")
                baseline = now
            continue
        if markers:
            if sum(now.count(marker) for marker in markers) > before_count:
                return True
        elif now != baseline:
            return True
    return False


def answer_reset_menu(pane_id: str, tool: str, kind: str, timeout: float) -> None:
    """A menu that drew only after the screen first changed: press Enter and wait for it to close."""
    if not RESET_MENUS.get(tool):
        return
    time.sleep(0.5)
    if not menu_showing(herdr_client.screen(pane_id), tool, kind):
        return
    herdr_client.keys(pane_id, "enter")
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        time.sleep(0.3)
        if not menu_showing(herdr_client.screen(pane_id), tool, kind):
            return
    raise NudgeError(f"pane {pane_id}: the reset menu did not close after Enter")


def dispatch_line(role: str, line: str, reset: bool = True, still_wanted=None) -> None:
    """Send one line to a role's pane, after a confirmed context reset when `reset` is set.

    `still_wanted`, if given, is checked right before the line goes out (a job cancelled while
    the reset was in flight must not reach the agent).
    """
    info = pane_for(role)
    pane_id = info["pane_id"]
    kind = info.get("kind", "real")

    if not herdr_client.wait_status(pane_id, "idle", idle_timeout()):
        raise NudgeError(f"{role} pane {pane_id} did not become idle in {idle_timeout():g} s")

    if reset:
        before = herdr_client.screen(pane_id)
        herdr_client.run(pane_id, common.RESET_COMMANDS[common.ROLE_TOOLS[role]])
        tool = common.ROLE_TOOLS[role]
        if not confirm_reset(pane_id, kind, tool, before, reset_timeout()):
            raise NudgeError(f"{role} pane {pane_id}: reset was not confirmed")
        answer_reset_menu(pane_id, tool, kind, reset_timeout())  # a menu that drew after the screen first changed
        if not herdr_client.wait_status(pane_id, "idle", reset_timeout()):
            raise NudgeError(f"{role} pane {pane_id} did not become idle after the reset")

    if still_wanted is not None and not still_wanted():
        raise NudgeError("dispatch withdrawn: the job is no longer active")
    herdr_client.run(pane_id, line)


def dispatch_task(role: str, task_id: str, slug: str) -> None:
    import task as task_lib

    # Preconditions: refuse without touching the task.
    try:
        base, _ = task_lib.parse_task_id(task_id)
        task_lib.require_active_job(slug)
        current_status = task_lib.load_task(slug, task_id).status
    except task_lib.TaskError as error:
        raise NudgeError(str(error)) from error
    if common.TASK_ROLES[base] != role:
        raise NudgeError(f"{task_id} belongs to {common.TASK_ROLES[base]}, not {role}")
    if current_status != "todo":
        raise NudgeError(f"{task_id} is {current_status}; only todo tasks are dispatched")

    # Dispatch: a failure here blocks the task so the Job page shows it.
    try:
        job_active = lambda: common.read_job_state(slug).get("status", "active") == "active"  # noqa: E731
        dispatch_line(role, dispatch_text(role, slug, task_id), reset=True, still_wanted=job_active)
        common.append_log(slug, f"{task_id} dispatched to {role}")
    except (NudgeError, herdr_client.HerdrError) as error:
        try:
            current = task_lib.load_task(slug, task_id).status
            if current == "todo":
                task_lib.transition(slug, task_id, "block", f"dispatch failed: {error}")
        except task_lib.TaskError:
            pass
        raise NudgeError(str(error)) from error


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Dispatch a task to an agent pane with a fresh context.")
    parser.add_argument("role", choices=common.ROLES)
    parser.add_argument("task_id", nargs="?", help="task to dispatch, e.g. T02 or T02r2")
    parser.add_argument("--job", help="job slug (default: jobs/ACTIVE)")
    parser.add_argument("--line", help="send this line instead of a task dispatch")
    parser.add_argument("--no-reset", action="store_true", help="with --line: skip the context reset")
    args = parser.parse_args(argv)

    if bool(args.task_id) == bool(args.line):
        parser.error("give a task_id or --line, not both")

    try:
        if args.line:
            dispatch_line(args.role, args.line, reset=not args.no_reset)
            print(f"sent to {args.role}")
        else:
            slug = common.resolve_job(args.job)
            dispatch_task(args.role, args.task_id, slug)
            print(f"dispatched {args.task_id} to {args.role}")
    except (NudgeError, herdr_client.HerdrError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except SystemExit as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
