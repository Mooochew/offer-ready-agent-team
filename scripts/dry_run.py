"""Dry-run one role alone on an existing job, with everything else held still.  [stateful]

  dry_run.py <role> <job> [--timeout SECONDS]
  dry_run.py manager --posting <file> --keywords <file> [--timeout SECONDS]

Worker roles (launch the team first with `launch.py --real <role>`):
  sets ACTIVE to <job> and creates .herdr/dry_run (no board pings, the Manager stays idle),
  resets the role's round-1 task to todo (or creates it), dispatches it through nudge.py,
  waits for done or blocked, runs validate_outputs.py --role, saves a log to tmp/dry_runs/,
  then removes the marker and restores ACTIVE and the job's state.
Manager: launch with `launch.py --real manager` (workers fake), then this runs a normal
  submit_job.py on a fresh job and waits for the whole run to finish.
The log includes the pane's last screen, so a permission prompt is visible as evidence.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import common  # noqa: E402
import herdr_client  # noqa: E402
import nudge  # noqa: E402
import task as task_lib  # noqa: E402
import validate_outputs  # noqa: E402

ROLE_TASKS = {"analyst": "T01", "writer": "T02", "coach": "T03", "hiring_manager": "T04", "code_qa": "T05"}
# Exact phrases of the agents' approval prompts (not bare words like "permission", which agents echo).
PERMISSION_PROMPT = re.compile(
    r"(Do you want to (proceed|make this edit|create|run this command)\?|Yes, and don't ask again|"
    r"Allow command\?|Would you like to run the following command\?|Approve this command\?|requires approval)",
    re.IGNORECASE,
)


def marker_path() -> Path:
    return common.herdr_dir() / "dry_run"


def pane_screen(role: str) -> str:
    info = herdr_client.load_panes().get("panes", {}).get(role)
    if not info:
        return ""
    try:
        return herdr_client.read(info["pane_id"], 200)
    except herdr_client.HerdrError as error:
        return f"(could not read pane: {error})"


def move_previous_outputs(slug: str, task_id: str, role: str) -> Path | None:
    """Move the role's existing outputs aside, so validation sees only what this run produced."""
    job = common.job_dir(slug)
    outputs = task_lib.load_task(slug, task_id).meta.get("outputs", [])
    stash = common.tmp_dir() / "dry_runs" / f"{role}-{time.strftime('%Y%m%d-%H%M%S')}-previous"
    moved = False
    for relative in outputs:
        source = job / relative.rstrip("/")
        if not source.exists():
            continue
        target = stash / relative.rstrip("/")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source), str(target))
        moved = True
    for relative in outputs:  # authors' folders must still exist for the agent to write into
        if relative.endswith("/") and relative.startswith("outputs/"):
            (job / relative).mkdir(parents=True, exist_ok=True)
    return stash if moved else None


def wait_for_task(slug: str, task_id: str, timeout: float) -> str:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        status = task_lib.load_task(slug, task_id).status
        if status in ("done", "blocked", "cancelled"):
            return status
        time.sleep(2)
    return "timeout"


def write_log(role: str, lines: list[str]) -> Path:
    folder = common.tmp_dir() / "dry_runs"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{role}-{time.strftime('%Y%m%d-%H%M%S')}.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def report_lines(role: str, slug: str, kind: str, outcome: str, started: float, report, screen: str) -> list[str]:
    prompts = sorted({match.group(0) for match in PERMISSION_PROMPT.finditer(screen)})
    lines = [
        f"# Dry run: {role}",
        "",
        f"- job: `{slug}`",
        f"- pane kind: {kind}",
        f"- outcome: {outcome}",
        f"- duration: {time.monotonic() - started:.0f} s",
        f"- validate_outputs: {'PASS' if report.ok else 'FAIL'}",
        f"- permission prompts seen on screen: {', '.join(prompts) if prompts else 'none'}",
        "",
        "## validate_outputs.py",
        "",
        "```",
    ]
    lines += [f"{'PASS' if check['ok'] else 'FAIL'}  {check['check']}  {check['detail']}" for check in report.checks]
    lines += ["```", "", "## Pane screen (last 200 lines)", "", "```", screen.rstrip(), "```"]
    return lines


def dry_run_worker(role: str, slug: str, timeout: float) -> int:
    common.validate_slug(slug)
    if not common.job_dir(slug).is_dir():
        print(f"error: jobs/{slug} not found", file=sys.stderr)
        return 1
    info = herdr_client.load_panes().get("panes", {}).get(role)
    if not info:
        print("error: the team isn't launched; run launch.py --real " + role, file=sys.stderr)
        return 1

    task_id = ROLE_TASKS[role]
    previous_active = common.read_active()
    previous_state = common.read_job_state(slug)
    started = time.monotonic()
    outcome = "not started"
    try:
        marker_path().parent.mkdir(parents=True, exist_ok=True)
        marker_path().write_text(f"{role} {slug}\n", encoding="utf-8")
        common.write_active(slug)
        common.write_job_state(slug, {**previous_state, "slug": slug, "status": "active"})
        common.append_log(slug, f"dry run of {role} ({task_id}) started")

        if task_lib.task_path(slug, task_id).exists():
            task_lib.set_status(slug, task_id, "todo", "dry run reset")
        else:
            task_lib.create_task(slug, task_id)
        stash = move_previous_outputs(slug, task_id, role)
        if stash:
            print(f"moved earlier {role} outputs to {stash.relative_to(common.repo_root()).as_posix()}")

        try:
            nudge.dispatch_task(role, task_id, slug)
            outcome = wait_for_task(slug, task_id, timeout)
        except nudge.NudgeError as error:
            outcome = f"dispatch failed: {error}"

        report = validate_outputs.validate(common.job_dir(slug), [role])
        screen = pane_screen(role)
        log = write_log(role, report_lines(role, slug, info.get("kind", "?"), outcome, started, report, screen))
        print(f"{role}: {outcome}; validate_outputs {'PASS' if report.ok else 'FAIL'}; log {log.relative_to(common.repo_root()).as_posix()}")
        prompts_seen = bool(PERMISSION_PROMPT.search(screen))
        return 0 if outcome == "done" and report.ok and not prompts_seen else 1
    finally:
        marker_path().unlink(missing_ok=True)
        if previous_state:
            common.write_job_state(slug, previous_state)
        else:
            (common.job_dir(slug) / "job.json").unlink(missing_ok=True)
        if previous_active:
            common.write_active(previous_active)
        else:
            common.clear_active()
        common.append_log(slug, f"dry run of {role} finished: {outcome}")


def dry_run_manager(posting: str, keywords: str, timeout: float) -> int:
    info = herdr_client.load_panes().get("panes", {}).get("manager")
    if not info:
        print("error: the team isn't launched; run launch.py --real manager", file=sys.stderr)
        return 1
    if marker_path().exists():
        print("error: .herdr/dry_run exists; a worker dry run is in progress or crashed (delete it)", file=sys.stderr)
        return 1

    started = time.monotonic()
    result = common.run_script("submit_job.py", "--posting", posting, "--keywords", keywords)
    if result.returncode != 0:
        print(result.stderr.strip(), file=sys.stderr)
        return 1
    slug = result.stdout.strip().splitlines()[-1]

    deadline = time.monotonic() + timeout
    outcome = "timeout"
    while time.monotonic() < deadline:
        status = common.read_job_state(slug).get("status")
        if status in ("done", "cancelled"):
            outcome = status
            break
        time.sleep(3)

    report = validate_outputs.validate(common.job_dir(slug), validate_outputs.ROLE_CHOICES)
    screen = pane_screen("manager")
    log = write_log("manager", report_lines("manager", slug, info.get("kind", "?"), outcome, started, report, screen))
    print(f"manager: {outcome}; validate_outputs {'PASS' if report.ok else 'FAIL'}; log {log.relative_to(common.repo_root()).as_posix()}")
    return 0 if outcome == "done" and report.ok and not PERMISSION_PROMPT.search(screen) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Dry-run one role alone (real agent, fakes around it).")
    parser.add_argument("role", choices=["manager", *ROLE_TASKS])
    parser.add_argument("job", nargs="?", help="job slug with upstream outputs in place (worker roles)")
    parser.add_argument("--posting", help="manager: posting for a fresh job")
    parser.add_argument("--keywords", help="manager: keywords file")
    parser.add_argument("--timeout", type=float, default=1800, help="seconds to wait (default 1800)")
    args = parser.parse_args(argv)
    common.load_env()

    if args.role == "manager":
        if not (args.posting and args.keywords):
            parser.error("manager dry run needs --posting and --keywords")
        return dry_run_manager(args.posting, args.keywords, args.timeout)
    if not args.job:
        parser.error("worker dry run needs <job>")
    try:
        return dry_run_worker(args.role, args.job, args.timeout)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
