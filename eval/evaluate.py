"""Score the team run and every baseline run of a job, and write eval_data/<slug>/metrics.json.

  evaluate.py --job <slug> [--timeout 120]

Runs are `team` (jobs/<slug>/) and every eval_data/<slug>/baseline-<backend>-<k>/ folder. For each:
contract (validate_outputs.py, writer and coach), citation coverage, keyword coverage against the
frozen eval_data/<slug>/keywords.json, limits, and the run's own tests per problem. The team also
gets process stats from tasks/, reviews/ and log.md. The shape is docs/EVAL_FORMAT.md "metrics.json".
Exits 1 if the job does not exist.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent.parent / "scripts"))

import check_citations  # noqa: E402
import common  # noqa: E402
import strip_citations  # noqa: E402
import task as task_lib  # noqa: E402
import validate_outputs  # noqa: E402

VALIDATED_ROLES = ["writer", "coach"]
KEYWORD_FILES = ["resume.md", "cover_letter.md", "outreach.md", "star_answers.md"]
BASELINE_FOLDER = re.compile(r"^baseline-([a-z]+)-(\d+)$")
BACKEND_ORDER = ["openai", "claude"]
DEFAULT_TEST_TIMEOUT = 120

LOG_TRANSITION = re.compile(r"^- (\S+) (T0[1-5](?:r[2-9])?) \S+: \S+ -> (in_progress|done)\b")
PYTEST_COUNT = re.compile(r"(\d+) (passed|failed|errors?)\b")


# ---------------------------------------------------------------- runs

def baseline_runs(slug: str) -> list[tuple[str, Path]]:
    """(run name, folder) for every baseline folder, openai first, then by backend and number."""
    folder = common.eval_dir(slug)
    if not folder.is_dir():
        return []
    found = []
    for path in folder.iterdir():
        match = BASELINE_FOLDER.match(path.name)
        if path.is_dir() and match:
            backend, number = match.group(1), int(match.group(2))
            backend_rank = BACKEND_ORDER.index(backend) if backend in BACKEND_ORDER else len(BACKEND_ORDER)
            found.append(((backend_rank, backend, number), path.name, path))
    return [(name, path) for _, name, path in sorted(found)]


def relative_folder(folder: Path) -> str:
    try:
        return folder.absolute().relative_to(common.repo_root()).as_posix()
    except ValueError:
        return folder.as_posix()


def load_keywords(slug: str) -> list[str]:
    data = common.read_json(common.eval_dir(slug) / "keywords.json", {}) or {}
    keywords = data.get("keywords", []) if isinstance(data, dict) else data
    return [" ".join(str(keyword).split()) for keyword in keywords if str(keyword).strip()]


# ---------------------------------------------------------------- contract

def contract_stats(folder: Path) -> dict:
    failed = []
    for role in VALIDATED_ROLES:
        result = common.run_script("validate_outputs.py", str(folder), "--role", role, "--json")
        try:
            report = json.loads(result.stdout)
        except json.JSONDecodeError:
            failed.append(f"{role}: validate_outputs.py did not run")
            continue
        failed += [f"{check['role']}: {check['check']}" for check in report.get("checks", []) if not check.get("ok")]
    return {"ok": not failed, "failed": failed}


# ---------------------------------------------------------------- citations

def citation_stats(folder: Path) -> dict:
    writer = folder / "outputs" / "writer"
    if not writer.is_dir():
        return {"units": 0, "cited": 0, "unknown_ids": 0, "coverage": 0.0}
    result = check_citations.check(writer, validate_outputs.known_fact_ids(folder))
    unknown_ids = sum(len(item["ids"]) for item in result["unknown"])
    coverage = result["cited"] / result["units"] if result["units"] else 0.0
    return {"units": result["units"], "cited": result["cited"], "unknown_ids": unknown_ids, "coverage": round(coverage, 4)}


# ---------------------------------------------------------------- keywords

def keyword_pattern(keyword: str) -> re.Pattern:
    """Whole phrase, any case, any whitespace between words; no letter or digit may touch either end."""
    words = [re.escape(word) for word in keyword.split()]
    return re.compile(r"(?<![A-Za-z0-9])" + r"\s+".join(words) + r"(?![A-Za-z0-9])", re.IGNORECASE)


def keyword_coverage(text: str, keywords: list[str]) -> dict:
    found = [keyword for keyword in keywords if keyword_pattern(keyword).search(text)]
    missing = [keyword for keyword in keywords if keyword not in found]
    coverage = len(found) / len(keywords) if keywords else 0.0
    return {"found": found, "missing": missing, "coverage": round(coverage, 4)}


def writer_text(folder: Path) -> str:
    """The run's writer deliverables, citations stripped, joined into one text."""
    parts = []
    for name in KEYWORD_FILES:
        path = folder / "outputs" / "writer" / name
        if path.exists():
            parts.append(strip_citations.strip_text(path.read_text(encoding="utf-8")))
    return "\n\n".join(parts)


# ---------------------------------------------------------------- limits

def max_limit(value: int | None, maximum: int) -> dict:
    return {"value": value, "max": maximum, "ok": value is not None and value <= maximum}


def exact_count(value: int | None, expected: int) -> dict:
    return {"value": value, "expected": expected, "ok": value is not None and value == expected}


def read_or_none(path: Path) -> str | None:
    return path.read_text(encoding="utf-8") if path.exists() else None


def limits_for(folder: Path, counts: dict) -> dict:
    writer = folder / "outputs" / "writer"
    coach = folder / "outputs" / "coach"
    limits: dict = {}

    resume = read_or_none(writer / "resume.md")
    limits["resume_words"] = max_limit(
        validate_outputs.word_count(resume) if resume is not None else None, counts["resume_words_max"])

    letter = read_or_none(writer / "cover_letter.md")
    limits["cover_letter_words"] = max_limit(
        validate_outputs.word_count(letter) if letter is not None else None, counts["cover_letter_words_max"])

    if counts.get("outreach"):
        outreach = read_or_none(writer / "outreach.md")
        note_chars = None
        if outreach is not None:
            note = validate_outputs.section_text(outreach, "LinkedIn note")
            note_chars = len(strip_citations.strip_text(note).strip())
        entry = max_limit(note_chars, counts["linkedin_note_chars_max"])
        entry["ok"] = entry["ok"] and note_chars > 0  # an empty note is a missing note
        limits["linkedin_note_chars"] = entry
    else:
        limits["linkedin_note_chars"] = None

    if counts.get("star_answers"):
        star = read_or_none(writer / "star_answers.md")
        answers = len(re.findall(r"^##\s*Q\d+", star, flags=re.MULTILINE)) if star is not None else None
        limits["star_answers"] = exact_count(answers, counts["star_answers"])
    else:
        limits["star_answers"] = None

    if counts.get("problems"):
        problems_folder = coach / "problems"
        problems = len(list(problems_folder.glob("p[0-9][0-9].md"))) if problems_folder.is_dir() else None
        limits["problems"] = exact_count(problems, counts["problems"])
    else:
        limits["problems"] = None

    if counts.get("questions"):
        questions = read_or_none(coach / "questions.md")
        found = len(re.findall(r"^\s*\d+[.)]\s+", questions, flags=re.MULTILINE)) if questions is not None else None
        limits["questions"] = exact_count(found, counts["questions"])
    else:
        limits["questions"] = None

    limits["all_ok"] = all(entry["ok"] for entry in limits.values() if entry is not None)
    return limits


# ---------------------------------------------------------------- the run's own tests

def run_problem_tests(folder: Path, test_file: Path, timeout: float) -> dict:
    if not test_file.exists():
        return {"passed": 0, "failed": 0, "ok": False}
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"  # leave no __pycache__ in the run folder
    try:
        result = subprocess.run(
            [common.python_bin(), "-m", "pytest", "-q", "-p", "no:cacheprovider", str(test_file)],
            cwd=folder, capture_output=True, text=True, timeout=timeout, env=env,
        )
    except subprocess.TimeoutExpired:
        return {"passed": 0, "failed": 0, "ok": False}

    lines = [line for line in result.stdout.strip().splitlines() if line.strip()]
    summary = lines[-1] if lines else ""
    passed = failed = 0
    for number, kind in PYTEST_COUNT.findall(summary):
        if kind == "passed":
            passed += int(number)
        else:
            failed += int(number)
    return {"passed": passed, "failed": failed, "ok": result.returncode == 0 and passed > 0 and failed == 0}


def own_test_stats(folder: Path, counts: dict, timeout: float = DEFAULT_TEST_TIMEOUT) -> dict:
    requested = int(counts.get("problems", 0) or 0)
    tests_folder = folder / "outputs" / "coach" / "tests"
    problems = {}
    for number in range(1, requested + 1):
        name = f"p{number:02d}"
        problems[name] = run_problem_tests(folder, tests_folder / f"test_{name}.py", timeout)
    passing = sum(1 for result in problems.values() if result["ok"])
    pass_rate = passing / requested if requested else 0.0
    return {"problems": problems, "pass_rate": round(pass_rate, 4)}


# ---------------------------------------------------------------- process (team only)

def log_duration(log_path: Path) -> int | None:
    """Seconds from the first task start to the last task done in log.md, or None."""
    if not log_path.exists():
        return None
    first_start = None
    last_done = None
    for line in log_path.read_text(encoding="utf-8").splitlines():
        match = LOG_TRANSITION.match(line)
        if not match:
            continue
        try:
            stamp = dt.datetime.fromisoformat(match.group(1))
        except ValueError:
            continue
        if match.group(3) == "in_progress" and (first_start is None or stamp < first_start):
            first_start = stamp
        if match.group(3) == "done" and (last_done is None or stamp > last_done):
            last_done = stamp
    if first_start is None or last_done is None:
        return None
    return int((last_done - first_start).total_seconds())


def process_stats(slug: str) -> dict:
    job = common.job_dir(slug)
    tasks = task_lib.load_tasks(slug)
    revision_rounds = sum(
        1 for task in tasks
        if task_lib.parse_task_id(task.task_id)[0] in task_lib.REVIEW_OF_AUTHOR and task.round > 1
    )

    review_ids = []
    reviews_folder = job / "reviews"
    if reviews_folder.is_dir():
        for path in reviews_folder.glob("R-*.md"):
            review_id = path.stem[2:]
            try:
                base, _ = task_lib.parse_task_id(review_id)
            except task_lib.TaskError:
                continue
            if base in task_lib.AUTHOR_OF_REVIEW:
                review_ids.append(review_id)
    reviews = []
    for review_id in sorted(review_ids, key=task_lib.task_sort_key):
        verdict, issues = task_lib.parse_review(reviews_folder / task_lib.review_file_name(review_id))
        reviews.append({"id": review_id, "verdict": verdict, "issues": len(issues)})

    return {
        "tasks": len(tasks),
        "revision_rounds": revision_rounds,
        "duration_s": log_duration(job / "log.md"),
        "reviews": reviews,
    }


# ---------------------------------------------------------------- one run, all runs

def evaluate_run(folder: Path, keywords: list[str], team_slug: str | None = None,
                 test_timeout: float = DEFAULT_TEST_TIMEOUT) -> dict:
    """Metrics for one run folder. team_slug is given only for the team run (adds process stats)."""
    counts = validate_outputs.load_counts(folder)
    return {
        "folder": relative_folder(folder),
        "contract": contract_stats(folder),
        "citations": citation_stats(folder),
        "keywords": keyword_coverage(writer_text(folder), keywords),
        "limits": limits_for(folder, counts),
        "tests": own_test_stats(folder, counts, test_timeout),
        "process": process_stats(team_slug) if team_slug else None,
    }


def evaluate_job(slug: str, test_timeout: float = DEFAULT_TEST_TIMEOUT) -> dict:
    keywords = load_keywords(slug)
    runs = {"team": evaluate_run(common.job_dir(slug), keywords, team_slug=slug, test_timeout=test_timeout)}
    for name, folder in baseline_runs(slug):
        runs[name] = evaluate_run(folder, keywords, test_timeout=test_timeout)
    return {"slug": slug, "generated_at": common.now_iso(), "keywords": keywords, "runs": runs}


# ---------------------------------------------------------------- output

def percent(value: float) -> str:
    return f"{round(value * 100)}%"


def print_table(metrics: dict) -> None:
    header = f"{'run':<20} {'contract':<9} {'citations':<14} {'keywords':<14} {'limits':<7} {'tests':<6}"
    print(header)
    print("-" * len(header))
    for name, run in metrics["runs"].items():
        citations = run["citations"]
        keywords = run["keywords"]
        found = len(keywords["found"])
        total = found + len(keywords["missing"])
        print(
            f"{name:<20} {'ok' if run['contract']['ok'] else 'FAIL':<9} "
            f"{citations['cited']}/{citations['units']} {percent(citations['coverage']):<8} "
            f"{found}/{total} {percent(keywords['coverage']):<8} "
            f"{'ok' if run['limits']['all_ok'] else 'FAIL':<7} {percent(run['tests']['pass_rate']):<6}"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Score the team run and every baseline run of a job; write metrics.json.")
    parser.add_argument("--job", required=True, help="job slug")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TEST_TIMEOUT,
                        help=f"seconds per pytest call on a run's own tests (default {DEFAULT_TEST_TIMEOUT})")
    args = parser.parse_args(argv)

    try:
        slug = common.validate_slug(args.job)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    if not common.job_dir(slug).is_dir():
        print(f"error: job {slug} not found", file=sys.stderr)
        return 1
    if not (common.eval_dir(slug) / "keywords.json").exists():
        print(f"warning: eval_data/{slug}/keywords.json not found; keyword coverage is 0", file=sys.stderr)

    metrics = evaluate_job(slug, args.timeout)
    output = common.eval_dir(slug) / "metrics.json"
    common.write_json(output, metrics)
    print_table(metrics)
    print(f"wrote {relative_folder(output)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
