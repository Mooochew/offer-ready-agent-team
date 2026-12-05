"""Phase 6 tests: eval/evaluate.py metric functions on fixtures, and an end-to-end run in a sandbox."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

import common
import fake_agent
import task as task_lib

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "eval"))

import evaluate  # noqa: E402

FACT_BANK = "# Fact bank\n\nF01 Built a Python service.\nF02 Wrote SQL reports.\nF03 Led a migration.\n"


def make_run(root: Path, files: dict[str, str]) -> Path:
    """A run folder with the fake fact bank plus the given files (paths relative to the run)."""
    (root / "profile").mkdir(parents=True, exist_ok=True)
    (root / "profile" / "fact_bank.md").write_text(FACT_BANK, encoding="utf-8")
    for relative, text in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return root


@pytest.fixture
def job(sandbox):
    result = sandbox.run(
        "scripts/submit_job.py", "--posting", str(sandbox.path("postings/sample.md")),
        "--keywords", str(sandbox.path("tmp/sample_keywords.json")), "--no-nudge",
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.strip().splitlines()[-1]


def write_review(slug: str, review_id: str, verdict: str, issues: int = 2) -> None:
    lines = ["# Review", "", f"verdict: {verdict}"]
    lines += [f"{n}. Location: line {n}. Problem: issue {n}. Required fix: fix {n}." for n in range(1, issues + 1)]
    path = common.job_dir(slug) / "reviews" / task_lib.review_file_name(review_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def finish_task(slug: str, task_id: str) -> None:
    if not task_lib.task_path(slug, task_id).exists():
        task_lib.create_task(slug, task_id)
    task_lib.transition(slug, task_id, "start")
    task_lib.transition(slug, task_id, "done")


def run_fake_team(slug: str) -> None:
    """The fake team's full path: both tracks revised once, then passed (9 tasks)."""
    job_path = common.job_dir(slug)
    counts = common.read_request(slug)["counts"]
    ids = fake_agent.fact_ids_for(job_path)
    finish_task(slug, "T01")
    fake_agent.writer_outputs(job_path, ids, counts, 1)
    finish_task(slug, "T02")
    fake_agent.coach_outputs(job_path, counts, 1)
    finish_task(slug, "T03")
    finish_task(slug, "T04")
    write_review(slug, "T04", "REVISE", issues=3)
    finish_task(slug, "T05")
    write_review(slug, "T05", "REVISE", issues=2)
    finish_task(slug, "T02r2")
    finish_task(slug, "T03r2")
    finish_task(slug, "T04r2")
    write_review(slug, "T04r2", "PASS", issues=0)
    finish_task(slug, "T05r2")
    write_review(slug, "T05r2", "PASS", issues=0)


# ---------------------------------------------------------------- keywords

def test_keyword_match_is_case_insensitive_and_whole_phrase():
    text = "I write python daily and design REST\nAPIs. I know JavaScript and PostgreSQL, and C++ too."
    result = evaluate.keyword_coverage(text, ["Python", "REST APIs", "Java", "SQL", "C++", "Kafka"])
    assert result["found"] == ["Python", "REST APIs", "C++"]
    assert result["missing"] == ["Java", "SQL", "Kafka"]
    assert result["coverage"] == 0.5


def test_keyword_coverage_with_no_keywords_is_zero():
    assert evaluate.keyword_coverage("anything", []) == {"found": [], "missing": [], "coverage": 0.0}


def test_keyword_text_strips_citations_and_skips_changelog(tmp_path):
    run = make_run(tmp_path, {
        "outputs/writer/resume.md": "- Built Python[F01] services\n",
        "outputs/writer/changelog.md": "Kafka was a gap.\n",
    })
    result = evaluate.keyword_coverage(evaluate.writer_text(run), ["Python services", "Kafka"])
    assert result["found"] == ["Python services"] and result["missing"] == ["Kafka"]


# ---------------------------------------------------------------- citations

def test_citation_stats(tmp_path):
    run = make_run(tmp_path, {
        "outputs/writer/resume.md": "# Name\n\n- Built a service [F01]\n- Wrote reports\n- Led things [F99][F98]\n- Did more [F02]\n",
    })
    stats = evaluate.citation_stats(run)
    assert stats == {"units": 4, "cited": 3, "unknown_ids": 2, "coverage": 0.75}


def test_citation_stats_without_units_is_zero(tmp_path):
    run = make_run(tmp_path, {})
    assert evaluate.citation_stats(run) == {"units": 0, "cited": 0, "unknown_ids": 0, "coverage": 0.0}


# ---------------------------------------------------------------- limits

def test_limits_full_mode_with_missing_files(tmp_path):
    long_resume = "# Name\n\n" + "- " + " ".join(["word"] * 700) + " [F01]\n"
    run = make_run(tmp_path, {
        "outputs/writer/resume.md": long_resume,
        "outputs/writer/outreach.md": "## LinkedIn note\n\nHi, I build Python services [F01].\n\n## Follow-up\n\nThanks.\n",
        "outputs/coach/questions.md": "1. One?\n2. Two?\n3. Three?\n4. Four?\n5. Five?\n",
    })
    limits = evaluate.limits_for(run, common.MODE_COUNTS["full"])
    assert limits["resume_words"] == {"value": 701, "max": 600, "ok": False}  # the heading counts too
    assert limits["cover_letter_words"] == {"value": None, "max": 350, "ok": False}
    assert limits["linkedin_note_chars"] == {"value": len("Hi, I build Python services."), "max": 300, "ok": True}
    assert limits["star_answers"] == {"value": None, "expected": 5, "ok": False}
    assert limits["problems"] == {"value": None, "expected": 4, "ok": False}
    assert limits["questions"] == {"value": 5, "expected": 5, "ok": True}
    assert limits["all_ok"] is False


def test_limits_short_mode_marks_unrequested_deliverables_null(tmp_path):
    run = make_run(tmp_path, {
        "outputs/writer/resume.md": "- Built a service [F01]\n",
        "outputs/writer/cover_letter.md": "Dear Team,\n\nI built a service [F01].\n\nBest,\nMe\n",
        "outputs/coach/problems/p01.md": "# P1\n",
        "outputs/coach/problems/p02.md": "# P2\n",
    })
    limits = evaluate.limits_for(run, common.MODE_COUNTS["short"])
    assert limits["linkedin_note_chars"] is None
    assert limits["star_answers"] is None
    assert limits["questions"] is None
    assert limits["problems"] == {"value": 2, "expected": 2, "ok": True}
    assert limits["resume_words"]["ok"] and limits["cover_letter_words"]["ok"]
    assert limits["all_ok"] is True


def test_limits_star_answers_counted(tmp_path):
    ids = ["F01", "F02", "F03"]
    run = make_run(tmp_path, {})
    fake_agent.writer_outputs(run, ids, common.MODE_COUNTS["full"], 1)
    fake_agent.coach_outputs(run, common.MODE_COUNTS["full"], 1)
    limits = evaluate.limits_for(run, common.MODE_COUNTS["full"])
    assert limits["star_answers"] == {"value": 5, "expected": 5, "ok": True}
    assert limits["all_ok"] is True


# ---------------------------------------------------------------- own tests

def test_own_tests_with_one_failing_problem(tmp_path):
    counts = dict(common.MODE_COUNTS["short"], problems=3)
    run = make_run(tmp_path, {})
    fake_agent.coach_outputs(run, counts, 1)
    (run / "outputs/coach/solutions/p02.py").write_text("def solve(values):\n    return values\n", encoding="utf-8")
    (run / "outputs/coach/tests/test_p03.py").unlink()

    stats = evaluate.own_test_stats(run, counts, timeout=60)
    assert stats["problems"]["p01"] == {"passed": 2, "failed": 0, "ok": True}
    assert stats["problems"]["p02"]["ok"] is False and stats["problems"]["p02"]["failed"] == 1
    assert stats["problems"]["p03"] == {"passed": 0, "failed": 0, "ok": False}
    assert stats["pass_rate"] == round(1 / 3, 4)
    assert not list(run.rglob("__pycache__"))


# ---------------------------------------------------------------- process stats

def test_log_duration(tmp_path):
    log = tmp_path / "log.md"
    log.write_text(
        "- 2026-12-04T10:00:00 job submitted (origin: cli, mode: full)\n"
        "- 2026-12-04T10:01:00 T01 analyst: todo -> in_progress\n"
        "- 2026-12-04T10:05:00 T01 analyst: in_progress -> done\n"
        "- 2026-12-04T10:30:00 T04 hiring_manager: in_progress -> done\n"
        "- 2026-12-04T10:40:00 job finished: final/ assembled\n",
        encoding="utf-8",
    )
    assert evaluate.log_duration(log) == 29 * 60
    assert evaluate.log_duration(tmp_path / "missing.md") is None


def test_process_stats_from_fake_team(job):
    run_fake_team(job)
    stats = evaluate.process_stats(job)
    assert stats["tasks"] == 9
    assert stats["revision_rounds"] == 2
    assert isinstance(stats["duration_s"], int) and stats["duration_s"] >= 0
    assert stats["reviews"] == [
        {"id": "T04", "verdict": "REVISE", "issues": 3},
        {"id": "T05", "verdict": "REVISE", "issues": 2},
        {"id": "T04r2", "verdict": "PASS", "issues": 0},
        {"id": "T05r2", "verdict": "PASS", "issues": 0},
    ]


def test_baseline_run_order(job):
    for name in ("baseline-claude-1", "baseline-openai-10", "baseline-openai-2", "baseline-openai-1", "judge-cache"):
        (common.eval_dir(job) / name).mkdir(parents=True)
    names = [name for name, _ in evaluate.baseline_runs(job)]
    assert names == ["baseline-openai-1", "baseline-openai-2", "baseline-openai-10", "baseline-claude-1"]


# ---------------------------------------------------------------- end to end

def test_evaluate_cli_end_to_end(job, sandbox):
    run_fake_team(job)
    baseline = sandbox.run("baseline/run_baseline.py", "--job", job, "--backend", "openai", timeout=300)
    assert baseline.returncode == 0, baseline.stderr

    result = sandbox.run("eval/evaluate.py", "--job", job, timeout=600)
    assert result.returncode == 0, result.stderr
    assert "team" in result.stdout and "baseline-openai-1" in result.stdout

    metrics = json.loads(sandbox.path(f"eval_data/{job}/metrics.json").read_text(encoding="utf-8"))
    assert set(metrics) == {"slug", "generated_at", "keywords", "runs"}
    assert metrics["slug"] == job
    frozen = json.loads(sandbox.path(f"eval_data/{job}/keywords.json").read_text(encoding="utf-8"))["keywords"]
    assert metrics["keywords"] == frozen
    assert list(metrics["runs"]) == ["team", "baseline-openai-1"]

    team = metrics["runs"]["team"]
    base = metrics["runs"]["baseline-openai-1"]
    assert team["folder"] == f"jobs/{job}"
    assert base["folder"] == f"eval_data/{job}/baseline-openai-1"
    for run in (team, base):
        assert set(run) == {"folder", "contract", "citations", "keywords", "limits", "tests", "process"}
        assert run["contract"] == {"ok": True, "failed": []}
        assert run["citations"]["coverage"] == 1.0 and run["citations"]["unknown_ids"] == 0
        assert sorted(run["keywords"]["found"] + run["keywords"]["missing"]) == sorted(frozen)
        assert run["limits"]["all_ok"] is True
        assert set(run["tests"]["problems"]) == {"p01", "p02", "p03", "p04"}
        assert run["tests"]["pass_rate"] == 1.0
    assert team["process"]["tasks"] == 9 and team["process"]["revision_rounds"] == 2
    assert base["process"] is None


def test_evaluate_cli_missing_job(sandbox):
    result = sandbox.run("eval/evaluate.py", "--job", "no-such-job")
    assert result.returncode == 1 and "not found" in result.stderr
