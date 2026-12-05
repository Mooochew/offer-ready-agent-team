"""Assemble a finished job's package and close the job (the Manager's last step).

  finish_job.py [<slug>]      defaults to jobs/ACTIVE

1. final/: the Writer's deliverables with citations stripped, as .md and .docx;
   final/prep/: the Coach's prep pack (problems, solutions, tests, questions, cheat sheet).
2. summary.md: tasks, review rounds and verdicts, known issues (from capped tracks and from
   tracks closed by a blocked or cancelled task, with its reason), and gaps.
3. Marks the job done, logs it and clears ACTIVE.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import common  # noqa: E402
import export_docx  # noqa: E402
import strip_citations  # noqa: E402
import task as task_lib  # noqa: E402

WRITER_FILES = ["resume.md", "cover_letter.md", "outreach.md", "star_answers.md"]
COACH_ITEMS = ["problems", "solutions", "tests", "questions.md", "cheat_sheet.md"]
TRACKS = [("Writing", "T02", "T04"), ("Code", "T03", "T05")]
STOPPED = ("blocked", "cancelled")


def stop_note(task) -> str:
    reason = str(task.meta.get("stop_reason") or "").strip() or "no reason given"
    return f"{task.task_id} ({task.role}) {task.status}: {reason}"


def track_outcome(slug: str, tasks: dict, author_base: str, review_base: str) -> dict:
    """The last review round of a track, its verdict and issues, and the task that stopped it, if any."""
    outcome = {"rounds": 0, "verdict": None, "issues": [], "capped": False, "stopped": None}
    if "T01" in tasks and tasks["T01"].status in STOPPED:
        outcome["stopped"] = stop_note(tasks["T01"])
        return outcome
    for round_number in range(1, common.MAX_ROUND + 1):
        for task_id in (task_lib.task_id_for(author_base, round_number), task_lib.task_id_for(review_base, round_number)):
            if task_id in tasks and tasks[task_id].status in STOPPED:
                outcome["stopped"] = stop_note(tasks[task_id])
    for round_number in range(1, common.MAX_ROUND + 1):
        review_id = task_lib.task_id_for(review_base, round_number)
        if review_id not in tasks or tasks[review_id].status != "done":
            break
        verdict, issues = task_lib.parse_review(common.job_dir(slug) / "reviews" / task_lib.review_file_name(review_id))
        outcome.update(rounds=round_number, verdict=verdict, issues=issues)
    outcome["capped"] = outcome["verdict"] != "PASS" and outcome["rounds"] == common.MAX_ROUND
    return outcome


def collect_gaps(job: Path) -> list[str]:
    gaps = []
    for changelog in sorted(job.glob("outputs/*/changelog.md")):
        for line in changelog.read_text(encoding="utf-8").splitlines():
            if re.search(r"\bGAP\b", line, re.IGNORECASE):
                gaps.append(f"{changelog.parent.name}: {line.strip('- ').strip()}")
    return gaps


def assemble_final(job: Path) -> list[str]:
    final = job / "final"
    final.mkdir(exist_ok=True)
    written = []
    for name in WRITER_FILES:
        source = job / "outputs" / "writer" / name
        if not source.exists():
            continue
        stripped = final / name
        strip_citations.strip_file(source, stripped)
        export_docx.export(stripped, stripped.with_suffix(".docx"))
        written += [name, stripped.with_suffix(".docx").name]
    coach = job / "outputs" / "coach"
    for item in COACH_ITEMS:
        source = coach / item
        target = final / "prep" / item
        if source.is_dir():
            shutil.copytree(source, target, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
            written.append(f"prep/{item}/")
        elif source.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
            written.append(f"prep/{item}")
    return written


def write_summary(slug: str, tasks: dict, outcomes: dict, gaps: list[str], written: list[str]) -> None:
    job = common.job_dir(slug)
    request = common.read_request(slug)
    lines = [
        f"# Summary: {request.get('role', '')} at {request.get('company', '')}",
        "",
        f"Job `{slug}`, mode {request.get('mode')}, finished {common.now_iso()}.",
        "",
        "## Tasks",
        "",
        "```",
        task_lib.format_table(list(tasks.values())),
        "```",
        "",
        "## Reviews",
        "",
    ]
    for label, outcome in outcomes.items():
        result = outcome["verdict"] or "no verdict"
        note = " (revision cap reached; shipped with known issues)" if outcome["capped"] else ""
        if outcome["stopped"]:
            note = " (closed early by a stopped task; shipped with known issues)"
        lines.append(f"- {label}: {result} after {outcome['rounds']} round(s){note}")
    known = [(label, outcome["stopped"]) for label, outcome in outcomes.items() if outcome["stopped"]]
    known += [(label, issue) for label, outcome in outcomes.items() if outcome["verdict"] != "PASS" for issue in outcome["issues"]]
    lines += ["", "## Known issues", ""]
    lines += [f"- {label}: {issue}" for label, issue in known] or ["None."]
    lines += ["", "## Gaps (facts the team needed but the fact bank lacks)", ""]
    lines += [f"- {gap}" for gap in gaps] or ["None logged."]
    lines += ["", "## Package (final/)", ""]
    lines += [f"- {item}" for item in written] or ["Nothing was assembled."]
    (job / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def finish(slug: str) -> None:
    job = common.job_dir(slug)
    tasks = {task.task_id: task for task in task_lib.load_tasks(slug)}
    outcomes = {label: track_outcome(slug, tasks, author, review) for label, author, review in TRACKS}
    written = assemble_final(job)
    write_summary(slug, tasks, outcomes, collect_gaps(job), written)

    state = common.read_job_state(slug)
    state.update({"slug": slug, "status": "done", "finished": common.now_iso()})
    common.write_job_state(slug, state)
    common.append_log(slug, "job finished: final/ assembled, summary.md written")
    if common.read_active() == slug:
        common.clear_active()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Assemble final/, write summary.md, mark the job done, clear ACTIVE.")
    parser.add_argument("slug", nargs="?", help="job slug (default: jobs/ACTIVE)")
    args = parser.parse_args(argv)

    try:
        slug = common.resolve_job(args.slug)
    except SystemExit as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    if common.read_job_state(slug).get("status") == "cancelled":
        print(f"error: job {slug} was cancelled", file=sys.stderr)
        return 1
    try:
        finish(slug)
    except Exception as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"finished {slug}: see jobs/{slug}/final/ and summary.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
