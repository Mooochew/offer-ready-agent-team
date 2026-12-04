"""Check a job's outputs against the contract (reused by dry runs, baselines and evaluation).

  validate_outputs.py <job> [--role ROLE] [--json]

<job> is a slug under jobs/, or a folder laid out like a job (outputs/, reviews/, profile/,
request.md), e.g. an eval_data baseline run. Checks per role:
- analyst:        requirements_map.md schema; every evidence cell is [F##] (real IDs) or GAP
- writer:         files per request.md counts, word/char limits on stripped text, STAR count,
                  citations (check_citations.py)
- coach:          problem count, three files per problem, questions count, cheat sheet,
                  the Coach's pytest passes
- hiring_manager: each done T04* review has a verdict line; REVISE has numbered issues
- code_qa:        same for T05*, plus reviews/qa_tests/ holds tests
- manager:        final/ with .md and .docx, summary.md, job marked done
Exits 1 if any check fails.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import check_citations  # noqa: E402
import common  # noqa: E402
import strip_citations  # noqa: E402
import task as task_lib  # noqa: E402

ROLE_CHOICES = ["analyst", "writer", "coach", "hiring_manager", "code_qa", "manager"]
MAP_SECTIONS = ["Must-haves", "Nice-to-haves", "Keywords", "Interview topics", "Strongest matches"]


class Report:
    def __init__(self):
        self.checks: list[dict] = []

    def add(self, role: str, name: str, ok: bool, detail: str = "") -> None:
        self.checks.append({"role": role, "check": name, "ok": bool(ok), "detail": detail})

    @property
    def ok(self) -> bool:
        return all(check["ok"] for check in self.checks)


def word_count(text: str) -> int:
    plain = strip_citations.strip_text(text)
    plain = re.sub(r"[#*_>`|]", " ", plain)
    plain = re.sub(r"^\s*[-+]\s+", " ", plain, flags=re.MULTILINE)
    return len([word for word in plain.split() if re.search(r"\w", word)])


def section_text(text: str, heading: str) -> str:
    match = re.search(rf"^##\s*{re.escape(heading)}\s*$(.*?)(?=^##\s|\Z)", text, flags=re.MULTILINE | re.DOTALL)
    return match.group(1).strip() if match else ""


def load_counts(job: Path) -> dict:
    request = job / "request.md"
    if request.exists():
        meta, _ = common.parse_front_matter(request.read_text(encoding="utf-8"))
        if meta.get("counts"):
            return meta["counts"]
    return common.MODE_COUNTS["full"]


def known_fact_ids(job: Path) -> set[str]:
    bank = job / "profile" / "fact_bank.md"
    return check_citations.fact_ids(bank) if bank.exists() else set()


# ---------------------------------------------------------------- per-role checks

def check_analyst(job: Path, report: Report) -> None:
    path = job / "outputs" / "analyst" / "requirements_map.md"
    if not path.exists():
        report.add("analyst", "requirements_map.md exists", False)
        return
    report.add("analyst", "requirements_map.md exists", True)
    text = path.read_text(encoding="utf-8")
    for heading in MAP_SECTIONS:
        report.add("analyst", f"section '{heading}'", bool(re.search(rf"^##\s*{heading}", text, re.MULTILINE)))

    ids = known_fact_ids(job)
    bad_rows = []
    for line in text.splitlines():
        if not re.match(r"^\|\s*[MNT]\d+\s*\|", line):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        evidence_column = 3 if cells[0].startswith("T") else 2
        evidence = cells[evidence_column] if len(cells) > evidence_column else ""
        cited = re.findall(r"F\d{2,}", evidence)
        if evidence.upper().startswith("GAP"):
            continue
        if not cited or any(fact_id not in ids for fact_id in cited):
            bad_rows.append(cells[0])
    report.add("analyst", "every requirement has real [F##] evidence or GAP", not bad_rows,
               f"bad rows: {', '.join(bad_rows)}" if bad_rows else "")
    keywords = [word for word in re.split(r",", section_text(text, "Keywords")) if word.strip()]
    report.add("analyst", "15-30 keywords", 15 <= len(keywords) <= 30, f"{len(keywords)} keywords")


def check_writer(job: Path, report: Report) -> None:
    folder = job / "outputs" / "writer"
    counts = load_counts(job)
    expected = ["resume.md", "cover_letter.md"]
    if counts.get("outreach"):
        expected.append("outreach.md")
    if counts.get("star_answers"):
        expected.append("star_answers.md")
    for name in expected:
        report.add("writer", f"{name} exists", (folder / name).exists())

    resume = folder / "resume.md"
    if resume.exists():
        words = word_count(resume.read_text(encoding="utf-8"))
        report.add("writer", f"resume <= {counts['resume_words_max']} words", words <= counts["resume_words_max"], f"{words} words")
    letter = folder / "cover_letter.md"
    if letter.exists():
        words = word_count(letter.read_text(encoding="utf-8"))
        report.add("writer", f"cover letter <= {counts['cover_letter_words_max']} words",
                   words <= counts["cover_letter_words_max"], f"{words} words")
    outreach = folder / "outreach.md"
    if counts.get("outreach") and outreach.exists():
        note = strip_citations.strip_text(section_text(outreach.read_text(encoding="utf-8"), "LinkedIn note")).strip()
        limit = counts["linkedin_note_chars_max"]
        report.add("writer", f"LinkedIn note 1-{limit} chars", 0 < len(note) <= limit, f"{len(note)} chars")
        report.add("writer", "outreach has a follow-up", bool(section_text(outreach.read_text(encoding="utf-8"), "Follow-up")))
    star = folder / "star_answers.md"
    if counts.get("star_answers") and star.exists():
        answers = re.findall(r"^##\s*Q\d+", star.read_text(encoding="utf-8"), flags=re.MULTILINE)
        report.add("writer", f"{counts['star_answers']} STAR answers", len(answers) == counts["star_answers"], f"{len(answers)} found")

    if folder.is_dir():
        result = check_citations.check(folder, known_fact_ids(job))
        report.add("writer", "every claim unit cited with a real ID", result["ok"],
                   f"{result['cited']}/{result['units']} cited, {len(result['unknown'])} unknown")


def run_pytest(folder: Path) -> tuple[bool, str]:
    result = subprocess.run(
        [common.python_bin(), "-m", "pytest", "-q", "-p", "no:cacheprovider", str(folder)],
        capture_output=True, text=True, timeout=600, cwd=folder,
    )
    lines = [line for line in result.stdout.strip().splitlines() if line.strip()]
    return result.returncode == 0, (lines[-1] if lines else result.stderr.strip()[:200])


def check_coach(job: Path, report: Report) -> None:
    folder = job / "outputs" / "coach"
    counts = load_counts(job)
    problems = sorted((folder / "problems").glob("p[0-9][0-9].md")) if (folder / "problems").is_dir() else []
    report.add("coach", f"{counts['problems']} problems", len(problems) == counts["problems"], f"{len(problems)} found")
    for problem in problems:
        name = problem.stem
        has_all = (folder / "solutions" / f"{name}.py").exists() and (folder / "tests" / f"test_{name}.py").exists()
        report.add("coach", f"{name} has statement, solution and tests", has_all)
    if counts.get("questions"):
        questions = folder / "questions.md"
        found = len(re.findall(r"^\s*\d+[.)]\s+", questions.read_text(encoding="utf-8"), re.MULTILINE)) if questions.exists() else 0
        report.add("coach", f"{counts['questions']} questions", found == counts["questions"], f"{found} found")
    if counts.get("cheat_sheet"):
        report.add("coach", "cheat_sheet.md exists", (folder / "cheat_sheet.md").exists())
    if (folder / "tests").is_dir():
        passed, summary = run_pytest(folder / "tests")
        report.add("coach", "the Coach's pytest passes", passed, summary)
    else:
        report.add("coach", "the Coach's pytest passes", False, "no tests/ folder")


def check_reviews(job: Path, report: Report, role: str, base: str) -> None:
    tasks = {task.task_id: task for task in task_lib.load_tasks(job.name)} if (job / "tasks").is_dir() and job.parent.name == "jobs" else {}
    review_ids = [task_id for task_id in tasks if task_id.startswith(base) and tasks[task_id].status == "done"]
    if not review_ids:
        review_ids = [path.stem[2:] for path in sorted((job / "reviews").glob(f"R-{base}*.md"))]
    report.add(role, "at least one review", bool(review_ids))
    for review_id in review_ids:
        path = job / "reviews" / task_lib.review_file_name(review_id)
        verdict, issues = task_lib.parse_review(path)
        report.add(role, f"{path.name} ends with a verdict line", verdict is not None, verdict or "missing")
        if verdict == "REVISE":
            report.add(role, f"{path.name} REVISE has numbered issues", bool(issues), f"{len(issues)} issues")
    if role == "code_qa":
        qa_tests = list((job / "reviews" / "qa_tests").glob("test_*.py")) if (job / "reviews" / "qa_tests").is_dir() else []
        report.add(role, "reviews/qa_tests/ holds QA tests", bool(qa_tests), f"{len(qa_tests)} files")


def check_manager(job: Path, report: Report) -> None:
    final = job / "final"
    report.add("manager", "final/ has .md and .docx", final.is_dir() and any(final.glob("*.md")) and any(final.glob("*.docx")))
    report.add("manager", "summary.md exists", (job / "summary.md").exists())
    leftover = [path.name for path in final.glob("*.md") if "[F" in path.read_text(encoding="utf-8")] if final.is_dir() else []
    report.add("manager", "final/ has no citations", not leftover, ", ".join(leftover))
    state = common.read_json(job / "job.json", {}) or {}
    report.add("manager", "job marked done", state.get("status") == "done", state.get("status", "no job.json"))


CHECKS = {
    "analyst": check_analyst,
    "writer": check_writer,
    "coach": check_coach,
    "hiring_manager": lambda job, report: check_reviews(job, report, "hiring_manager", "T04"),
    "code_qa": lambda job, report: check_reviews(job, report, "code_qa", "T05"),
    "manager": check_manager,
}


def validate(job: Path, roles: list[str]) -> Report:
    report = Report()
    for role in roles:
        CHECKS[role](job, report)
    return report


def resolve_job_path(value: str) -> Path:
    candidate = Path(value)
    if candidate.is_dir():
        return candidate.absolute()
    return common.job_dir(value)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a job's outputs against the contract.")
    parser.add_argument("job", help="job slug, or a folder laid out like a job")
    parser.add_argument("--role", choices=ROLE_CHOICES, help="check one role only (default: all)")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    args = parser.parse_args(argv)

    try:
        job = resolve_job_path(args.job)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    if not job.is_dir():
        print(f"error: {job} not found", file=sys.stderr)
        return 1

    report = validate(job, [args.role] if args.role else ROLE_CHOICES)
    if args.json:
        print(json.dumps({"ok": report.ok, "checks": report.checks}, indent=2))
    else:
        for check in report.checks:
            mark = "PASS" if check["ok"] else "FAIL"
            detail = f"  ({check['detail']})" if check["detail"] else ""
            print(f"{mark}  {check['role']:<14} {check['check']}{detail}")
        print("OK" if report.ok else "FAILED")
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
