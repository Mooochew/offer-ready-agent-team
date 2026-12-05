"""A deterministic Career Manager: the executable spec that team/roles/manager.md must match.

  fake_manager.py

Reads lines from stdin like a TUI. "New client job: jobs/<slug>/request.md" starts a job;
"[auto] <ID> <status> (<role>)" pings from the board move it on. Every decision is computed
from the task files on disk (next_actions), so pings may arrive in any order or twice.

Procedure (PLAN.md "One full run"):
1. Create T01 (analyst) and dispatch it.
2. T01 done: create and dispatch T02 (writer) and T03 (coach).
3. An author task done: create and dispatch its review (T02 -> T04, T03 -> T05, same round).
4. A review done: PASS closes the track. REVISE creates the next author round (T02r2, then
   T04r2), up to round 3 (2 revision rounds); a REVISE in round 3 closes the track with
   known issues.
5. Both tracks closed: run finish_job.py (final/, summary.md, clear ACTIVE).
A blocked or cancelled task closes its track with known issues (its reason goes into summary.md);
a blocked T01 closes both tracks. So a run always finishes without a human stepping in.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import common  # noqa: E402
import herdr_client  # noqa: E402
import task as task_lib  # noqa: E402

NEW_JOB = re.compile(r"New client job:\s*jobs/([a-z0-9-]+)/request\.md")
PING = re.compile(r"\[auto\]\s+(T0[1-5](?:r[2-9])?)\s+(done|blocked|cancelled)")
TRACKS = [("T02", "T04"), ("T03", "T05")]
STOPPED = ("blocked", "cancelled")


def say(text: str) -> None:
    print(text, flush=True)


def track_next(slug: str, tasks: dict, author_base: str, review_base: str) -> tuple[str, str | None]:
    """(state, task to create) for one author/reviewer track. state: open | closed."""
    for round_number in range(1, common.MAX_ROUND + 1):
        author_id = task_lib.task_id_for(author_base, round_number)
        review_id = task_lib.task_id_for(review_base, round_number)

        if author_id not in tasks:
            return "open", author_id
        author = tasks[author_id]
        if author.status in STOPPED:
            return "closed", None  # ships with known issues; finish_job lists the reason
        if author.status != "done":
            return "open", None

        if review_id not in tasks:
            return "open", review_id
        review = tasks[review_id]
        if review.status in STOPPED:
            return "closed", None
        if review.status != "done":
            return "open", None

        verdict, issues = task_lib.parse_review(common.job_dir(slug) / "reviews" / task_lib.review_file_name(review_id))
        if verdict == "PASS":
            return "closed", None
        if verdict != "REVISE" or not issues or round_number == common.MAX_ROUND:
            return "closed", None  # no usable verdict, or the cap: ship with known issues
    return "closed", None


def next_actions(slug: str) -> list[tuple[str, str]]:
    """The decision table. Returns [("dispatch", task_id) ...] or [("finish", slug)] or []."""
    if common.read_job_state(slug).get("status") != "active":
        return []
    tasks = {task.task_id: task for task in task_lib.load_tasks(slug)}

    if "T01" not in tasks:
        return [("dispatch", "T01")]
    if tasks["T01"].status in STOPPED:
        return [("finish", slug)]  # nothing to tailor without the map: both tracks close
    if tasks["T01"].status != "done":
        return []

    actions = []
    states = []
    for author_base, review_base in TRACKS:
        state, to_create = track_next(slug, tasks, author_base, review_base)
        states.append(state)
        if to_create:
            actions.append(("dispatch", to_create))
    if all(state == "closed" for state in states):
        return [("finish", slug)]
    return actions


def dispatch(slug: str, task_id: str) -> None:
    role = common.TASK_ROLES[task_lib.parse_task_id(task_id)[0]]
    created = common.run_script("task.py", "--job", slug, "new", task_id)
    if created.returncode != 0 and "already exists" not in created.stderr:
        raise RuntimeError(created.stderr.strip())
    say(f"created {task_id}; dispatching to {role}")
    result = common.run_script("nudge.py", role, task_id, "--job", slug)
    if result.returncode != 0:
        say(f"dispatch of {task_id} failed: {result.stderr.strip()}")


def advance(slug: str) -> None:
    for action, target in next_actions(slug):
        if action == "dispatch":
            dispatch(slug, target)
        elif action == "finish":
            result = common.run_script("finish_job.py", slug)
            say(result.stdout.strip() or result.stderr.strip())


class FakeManager:
    def __init__(self):
        self.slug: str | None = None

    def handle_line(self, line: str) -> None:
        text = line.strip()
        if not text:
            return
        if text in ("/clear", "/new"):
            self.slug = None
            say("fresh session")
            return

        new_job = NEW_JOB.search(text.replace("\\", "/"))
        ping = PING.search(text)
        if new_job:
            self.slug = new_job.group(1)
            say(f"new job {self.slug}")
        elif ping:
            self.slug = self.slug or common.read_active()
            if ping.group(2) in STOPPED:
                say(f"{ping.group(1)} is {ping.group(2)}; closing its track with known issues")
        else:
            say("(fake manager) not a job or ping line; ignoring")
            return

        if not self.slug:
            say("no active job")
            return
        herdr_client.write_fake_status("manager", "working")
        try:
            advance(self.slug)
        except Exception as error:
            say(f"(fake manager) error: {error}")
        finally:
            herdr_client.write_fake_status("manager", "idle")

    def serve(self) -> int:
        herdr_client.write_fake_status("manager", "idle")
        say("(fake manager) ready")
        while True:
            line = sys.stdin.readline()
            if not line:
                return 0
            self.handle_line(line)


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description="Deterministic fake Career Manager (reads job and ping lines on stdin).").parse_args(argv)
    return FakeManager().serve()


if __name__ == "__main__":
    sys.exit(main())
