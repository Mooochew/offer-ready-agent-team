"""Task files: create, move through states, list and wait. The only way task status changes.

  task.py [--job SLUG] new <ID> [--note TEXT]     T01..T05, rounds as T02r2 / T04r2 (max r3)
  task.py [--job SLUG] start <ID>
  task.py [--job SLUG] done <ID>
  task.py [--job SLUG] block <ID> [--reason TEXT]
  task.py [--job SLUG] cancel <ID>
  task.py [--job SLUG] reset <ID>                 back to todo (dry runs only)
  task.py [--job SLUG] list [--json]
  task.py [--job SLUG] wait --until-any-done [--timeout 100]

--job defaults to jobs/ACTIVE. Every change appends one line to the job's log.md.
States: todo -> in_progress -> done | blocked; blocked -> in_progress; open -> cancelled.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import common  # noqa: E402

STATUSES = ["todo", "in_progress", "done", "blocked", "cancelled"]
OPEN_STATUSES = {"todo", "in_progress", "blocked"}
FINISHED_STATUSES = {"done", "blocked", "cancelled"}

TRANSITIONS = {
    "start": ({"todo", "blocked"}, "in_progress"),
    "done": ({"in_progress"}, "done"),
    "block": ({"todo", "in_progress"}, "blocked"),
    "cancel": (OPEN_STATUSES, "cancelled"),
}

AUTHOR_OF_REVIEW = {"T04": "T02", "T05": "T03"}
REVIEW_OF_AUTHOR = {"T02": "T04", "T03": "T05"}

VERDICT_PATTERN = re.compile(r"^\s*\**verdict\**\s*:\s*\**\s*(PASS|REVISE)\b", re.IGNORECASE)
ISSUE_PATTERN = re.compile(r"^\s*(\d+)[.)]\s+(.*\S)")


class TaskError(Exception):
    pass


@dataclass
class Task:
    task_id: str
    path: Path
    meta: dict
    body: str

    @property
    def status(self) -> str:
        return self.meta.get("status", "todo")

    @property
    def role(self) -> str:
        return self.meta.get("role", "")

    @property
    def round(self) -> int:
        return int(self.meta.get("round", 1))


# ---------------------------------------------------------------- IDs

def parse_task_id(task_id: str) -> tuple[str, int]:
    match = common.TASK_ID_PATTERN.match(task_id or "")
    if not match:
        raise TaskError(f"bad task ID {task_id!r}: use T01-T05, with r2 or r3 for later rounds")
    base, round_text = match.group(1), match.group(2)
    round_number = int(round_text) if round_text else 1
    if round_number > common.MAX_ROUND:
        raise TaskError(f"{task_id}: the cap is {common.MAX_ROUND} rounds (2 revisions)")
    if base == "T01" and round_number > 1:
        raise TaskError("T01 has no revision rounds")
    return base, round_number


def task_id_for(base: str, round_number: int) -> str:
    return base if round_number == 1 else f"{base}r{round_number}"


def review_file_name(task_id: str) -> str:
    return f"R-{task_id}.md"


def task_sort_key(task_id: str) -> tuple[int, int]:
    base, round_number = parse_task_id(task_id)
    return round_number, int(base[1:])


# ---------------------------------------------------------------- files

def tasks_dir(slug: str) -> Path:
    return common.job_dir(slug) / "tasks"


def task_path(slug: str, task_id: str) -> Path:
    base, _ = parse_task_id(task_id)
    return tasks_dir(slug) / f"{task_id}-{common.TASK_ROLES[base]}.md"


def read_task(path: Path) -> Task:
    meta, body = common.parse_front_matter(path.read_text(encoding="utf-8"))
    return Task(task_id=str(meta.get("id", path.stem.split("-")[0])), path=path, meta=meta, body=body)


def write_task(task: Task) -> None:
    temp = task.path.with_suffix(".md.tmp")
    temp.write_text(common.dump_front_matter(task.meta, task.body), encoding="utf-8")
    temp.replace(task.path)


def load_task(slug: str, task_id: str) -> Task:
    path = task_path(slug, task_id)
    if not path.exists():
        raise TaskError(f"task {task_id} does not exist in jobs/{slug}/tasks")
    return read_task(path)


def load_tasks(slug: str) -> list[Task]:
    folder = tasks_dir(slug)
    if not folder.is_dir():
        return []
    tasks = []
    for path in folder.glob("T*.md"):
        try:
            parse_task_id(path.stem.split("-")[0])
        except TaskError:
            continue
        tasks.append(read_task(path))
    return sorted(tasks, key=lambda task: task_sort_key(task.task_id))


# ---------------------------------------------------------------- reviews

def parse_review(path: Path) -> tuple[str | None, list[str]]:
    """(verdict, numbered issues). The verdict is the last `verdict:` line; issues follow it."""
    if not path.exists():
        return None, []
    lines = path.read_text(encoding="utf-8").splitlines()
    verdict = None
    verdict_index = None
    for index, line in enumerate(lines):
        match = VERDICT_PATTERN.match(line)
        if match:
            verdict = match.group(1).upper()
            verdict_index = index
    if verdict_index is None:
        return None, []

    issues: list[str] = []
    for line in lines[verdict_index + 1:]:
        match = ISSUE_PATTERN.match(line)
        if match:
            issues.append(match.group(2).strip())
        elif issues and line.strip() and not line.lstrip().startswith("#"):
            issues[-1] += " " + line.strip()
    return verdict, issues


# ---------------------------------------------------------------- defaults for new tasks

def writer_outputs(counts: dict) -> list[str]:
    outputs = ["outputs/writer/resume.md", "outputs/writer/cover_letter.md"]
    if counts.get("outreach"):
        outputs.append("outputs/writer/outreach.md")
    if counts.get("star_answers"):
        outputs.append("outputs/writer/star_answers.md")
    outputs.append("outputs/writer/changelog.md")
    return outputs


def coach_outputs(counts: dict) -> list[str]:
    outputs = ["outputs/coach/problems/", "outputs/coach/solutions/", "outputs/coach/tests/"]
    if counts.get("questions"):
        outputs.append("outputs/coach/questions.md")
    if counts.get("cheat_sheet"):
        outputs.append("outputs/coach/cheat_sheet.md")
    outputs.append("outputs/coach/changelog.md")
    return outputs


def default_task(slug: str, task_id: str) -> tuple[dict, dict]:
    """(front matter, body sections) for a fixed task ID, following PLAN.md's handoff protocol."""
    base, round_number = parse_task_id(task_id)
    role = common.TASK_ROLES[base]
    counts = common.read_request(slug).get("counts", common.MODE_COUNTS["full"])
    sections = {"revision_notes": "None (round 1)."}

    if base == "T01":
        title = "Map the posting to the fact bank"
        depends = []
        inputs = ["request.md", "posting.md", "company_notes.md", "profile/fact_bank.md"]
        outputs = ["outputs/analyst/requirements_map.md"]
        sections["goal"] = "Turn the posting into a requirements map the Writer and Coach can work from."
        sections["instructions"] = (
            "Follow team/roles/analyst.md. List must-haves, nice-to-haves, keywords and likely interview "
            "topics; map each to fact IDs from profile/fact_bank.md or mark it GAP."
        )
        sections["acceptance"] = "requirements_map.md follows the schema in the role file; every row has [F##] IDs or GAP."
        review_by = None

    elif base in ("T02", "T03"):
        is_writer = base == "T02"
        review_base = REVIEW_OF_AUTHOR[base]
        title = "Write the application materials" if is_writer else "Build the Python interview prep pack"
        inputs = (
            ["request.md", "posting.md", "company_notes.md", "profile/resume.md", "profile/fact_bank.md",
             "outputs/analyst/requirements_map.md"]
            if is_writer
            else ["request.md", "outputs/analyst/requirements_map.md"]
        )
        outputs = writer_outputs(counts) if is_writer else coach_outputs(counts)
        depends = ["T01"]
        review_by = task_id_for(review_base, round_number)
        if is_writer:
            sections["goal"] = "Write the tailored resume, cover letter and the other deliverables request.md asks for."
            sections["instructions"] = "Follow team/roles/writer.md. Use the counts in request.md. Cite every claim unit as [F##]."
            sections["acceptance"] = "Every file listed in outputs exists, limits hold, and check_citations.py passes on outputs/writer/."
        else:
            sections["goal"] = "Write Python practice problems, questions to ask and a cheat sheet, tailored to the role."
            sections["instructions"] = "Follow team/roles/coach.md. Use the counts in request.md and the topics in the requirements map."
            sections["acceptance"] = "Each problem has a statement, a solution and pytest tests, and the tests pass."

        if round_number > 1:
            previous_review = task_id_for(review_base, round_number - 1)
            review_path = common.job_dir(slug) / "reviews" / review_file_name(previous_review)
            verdict, issues = parse_review(review_path)
            if verdict != "REVISE" or not issues:
                raise TaskError(f"{task_id} needs reviews/{review_path.name} with verdict REVISE and numbered issues")
            title = f"{title}: revision round {round_number}"
            depends = [previous_review]
            inputs = inputs + [f"reviews/{review_path.name}"]
            own_folder = "outputs/writer/" if is_writer else "outputs/coach/"
            inputs.append(own_folder)
            sections["goal"] = f"Fix exactly the {len(issues)} numbered issues from reviews/{review_path.name}."
            sections["instructions"] = (
                "Change only what each issue requires. Log each fix in your changelog.md as "
                f"`round {round_number}, issue N: <what changed>`. Do not rewrite unrelated parts."
            )
            sections["revision_notes"] = f"From reviews/{review_path.name}:\n\n" + "\n".join(
                f"{number}. {issue}" for number, issue in enumerate(issues, start=1)
            )

    else:  # T04 / T05 reviews
        author_base = AUTHOR_OF_REVIEW[base]
        author_id = task_id_for(author_base, round_number)
        is_writing_review = base == "T04"
        title = f"Review {author_id} (round {round_number})"
        depends = [author_id]
        outputs = [f"reviews/{review_file_name(task_id)}"]
        if is_writing_review:
            inputs = ["request.md", "outputs/writer/", "profile/fact_bank.md", "outputs/analyst/requirements_map.md"]
            sections["goal"] = "Verify every claim against the fact bank, score fit, and give a verdict."
            sections["instructions"] = "Follow team/roles/hiring_manager.md: run check_citations.py first, then the chain of verification."
        else:
            inputs = ["request.md", "outputs/coach/"]
            outputs.append("reviews/qa_tests/")
            sections["goal"] = "Run the Coach's tests, write your own edge-case tests, and give a verdict."
            sections["instructions"] = "Follow team/roles/code_qa.md: write edge tests from the statements before reading solutions."
        if round_number > 1:
            previous = review_file_name(task_id_for(base, round_number - 1))
            inputs = inputs + [f"reviews/{previous}"]
            sections["instructions"] += (
                f" This is a re-review: check each issue in reviews/{previous} against the author's changelog, "
                "then review the rest as usual."
            )
        sections["acceptance"] = (
            f"reviews/{review_file_name(task_id)} ends with `verdict: PASS` or `verdict: REVISE` followed by "
            "numbered issues (location, problem, required fix)."
        )
        review_by = None

    meta = {
        "id": task_id,
        "role": role,
        "title": title,
        "status": "todo",
        "round": round_number,
        "depends_on": depends,
        "inputs": inputs,
        "outputs": outputs,
        "review_by": review_by,
        "created": common.now_iso(),
        "started": None,
        "finished": None,
    }
    return meta, sections


def render_body(sections: dict) -> str:
    template_path = common.team_dir() / "templates" / "task.md"
    if template_path.exists():
        template = template_path.read_text(encoding="utf-8")
    else:
        template = (
            "## Goal\n{goal}\n\n## Instructions\n{instructions}\n\n"
            "## Acceptance criteria\n{acceptance}\n\n## Revision notes\n{revision_notes}\n"
        )
    for key in ("goal", "instructions", "acceptance", "revision_notes", "slug", "task_id"):
        template = template.replace("{" + key + "}", sections.get(key, ""))
    return template


# ---------------------------------------------------------------- operations

def require_active_job(slug: str) -> None:
    status = common.read_job_state(slug).get("status", "active")
    if status != "active":
        raise TaskError(f"job {slug} is {status}; no new tasks or dispatches")


def create_task(slug: str, task_id: str, note: str | None = None) -> Task:
    require_active_job(slug)
    path = task_path(slug, task_id)
    if path.exists():
        raise TaskError(f"task {task_id} already exists (duplicate guard)")
    meta, sections = default_task(slug, task_id)
    sections.update(slug=slug, task_id=task_id)
    if note:
        sections["instructions"] = sections.get("instructions", "") + f"\n\nNote from the Manager: {note}"
    path.parent.mkdir(parents=True, exist_ok=True)
    task = Task(task_id=task_id, path=path, meta=meta, body=render_body(sections))
    write_task(task)
    common.append_log(slug, f"{task_id} {meta['role']}: created ({meta['title']})")
    return task


def set_status(slug: str, task_id: str, new_status: str, note: str | None = None) -> Task:
    task = load_task(slug, task_id)
    old_status = task.status
    task.meta["status"] = new_status
    if new_status == "in_progress":
        task.meta["started"] = common.now_iso()
        task.meta["finished"] = None
    elif new_status in FINISHED_STATUSES:
        task.meta["finished"] = common.now_iso()
    elif new_status == "todo":
        task.meta["started"] = None
        task.meta["finished"] = None

    # A blocked or cancelled task closes its track, and summary.md lists this reason as a known issue.
    if new_status in ("blocked", "cancelled"):
        task.meta["stop_reason"] = note or ""
    else:
        task.meta.pop("stop_reason", None)
    write_task(task)
    suffix = f" ({note})" if note else ""
    common.append_log(slug, f"{task_id} {task.role}: {old_status} -> {new_status}{suffix}")
    return task


def output_text_files(slug: str, task: Task) -> list[Path]:
    """The text files this task's `outputs` name, with folders expanded. Never leaves the job folder."""
    job = common.job_dir(slug).resolve()
    files: list[Path] = []
    for output in task.meta.get("outputs") or []:
        target = (job / str(output)).resolve()
        if not target.is_relative_to(job) or not target.exists():
            continue
        candidates = [target] if target.is_file() else [path for path in target.rglob("*") if path.is_file()]
        files.extend(path for path in candidates if path.suffix.lower() in common.AGENT_TEXT_SUFFIXES)
    return files


def normalize_outputs(slug: str, task: Task) -> list[Path]:
    changed = [path for path in output_text_files(slug, task) if common.normalize_to_utf8(path)]
    if changed:
        names = ", ".join(path.name for path in changed)
        common.append_log(slug, f"{task.task_id} {task.role}: re-encoded as UTF-8: {names}")
    return changed


def transition(slug: str, task_id: str, action: str, note: str | None = None) -> Task:
    allowed_from, new_status = TRANSITIONS[action]
    task = load_task(slug, task_id)
    if task.status not in allowed_from:
        raise TaskError(f"cannot {action} {task_id}: it is {task.status}")

    # Readers downstream (review parser, validators, web app) all expect UTF-8.
    if action == "done":
        normalize_outputs(slug, task)

    return set_status(slug, task_id, new_status, note)


def format_table(tasks: list[Task]) -> str:
    if not tasks:
        return "(no tasks yet)"
    rows = [("ID", "ROLE", "STATUS", "ROUND", "STARTED", "FINISHED")]
    for task in tasks:
        rows.append(
            (
                task.task_id,
                task.role,
                task.status,
                str(task.round),
                (task.meta.get("started") or "")[11:19],
                (task.meta.get("finished") or "")[11:19],
            )
        )
    widths = [max(len(row[column]) for row in rows) for column in range(len(rows[0]))]
    return "\n".join("  ".join(cell.ljust(widths[index]) for index, cell in enumerate(row)).rstrip() for row in rows)


def snapshot(slug: str) -> dict[str, str]:
    return {task.task_id: task.status for task in load_tasks(slug)}


def wait_for_change(slug: str, timeout: float, poll: float = 1.0) -> list[str]:
    """Wait until any task newly reaches done, blocked or cancelled. Returns those changes."""
    before = snapshot(slug)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        time.sleep(poll)
        after = snapshot(slug)
        changes = [
            f"{task_id} {status}"
            for task_id, status in after.items()
            if status in FINISHED_STATUSES and before.get(task_id) != status
        ]
        if changes:
            return changes
    return []


# ---------------------------------------------------------------- CLI

def main(argv: list[str] | None = None) -> int:
    # --job works before or after the command. SUPPRESS keeps a subcommand from resetting it to None.
    job_option = argparse.ArgumentParser(add_help=False)
    job_option.add_argument("--job", default=argparse.SUPPRESS, help="job slug (default: jobs/ACTIVE)")

    parser = argparse.ArgumentParser(description="Create and update task files.")
    parser.add_argument("--job", default=None, help="job slug (default: jobs/ACTIVE)")
    commands = parser.add_subparsers(dest="command", required=True)

    new_parser = commands.add_parser("new", parents=[job_option], help="create a task from the fixed-ID defaults")
    new_parser.add_argument("task_id")
    new_parser.add_argument("--note", help="extra instruction appended to the task")

    for action in ("start", "done", "cancel", "reset"):
        action_parser = commands.add_parser(action, parents=[job_option], help=f"{action} a task")
        action_parser.add_argument("task_id")

    block_parser = commands.add_parser("block", parents=[job_option], help="mark a task blocked")
    block_parser.add_argument("task_id")
    block_parser.add_argument("--reason", default="")

    list_parser = commands.add_parser("list", parents=[job_option], help="print the task table")
    list_parser.add_argument("--json", action="store_true")

    wait_parser = commands.add_parser("wait", parents=[job_option], help="wait for a task to finish")
    wait_parser.add_argument("--until-any-done", action="store_true", required=True)
    wait_parser.add_argument("--timeout", type=float, default=100, help="seconds (default 100)")

    args = parser.parse_args(argv)

    try:
        slug = common.resolve_job(args.job)
    except SystemExit as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    try:
        if args.command == "new":
            task = create_task(slug, args.task_id, args.note)
            print(f"created {task.path.relative_to(common.job_dir(slug)).as_posix()}")
        elif args.command in ("start", "done", "cancel"):
            task = transition(slug, args.task_id, args.command)
            print(f"{task.task_id} is now {task.status}")
        elif args.command == "block":
            task = transition(slug, args.task_id, "block", args.reason or None)
            print(f"{task.task_id} is now blocked")
        elif args.command == "reset":
            task = set_status(slug, args.task_id, "todo", "reset")
            print(f"{task.task_id} is now todo")
        elif args.command == "list":
            tasks = load_tasks(slug)
            if args.json:
                print(json.dumps([{**task.meta, "id": task.task_id} for task in tasks], indent=2, default=str))
            else:
                print(f"job {slug}")
                print(format_table(tasks))
        elif args.command == "wait":
            changes = wait_for_change(slug, args.timeout)
            if changes:
                print("changed: " + ", ".join(changes))
            else:
                print(f"no task finished in {args.timeout:g} s; run task.py list")
    except TaskError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
