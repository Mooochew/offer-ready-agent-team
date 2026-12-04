"""Phase 3: role linter, output validator, task template rendering and a fake-team dry run."""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path

import pytest

import common
import fake_agent
import lint_roles
import task as task_lib
import validate_outputs

REAL_REPO = Path(__file__).resolve().parent.parent


@pytest.fixture
def own_team(sandbox, monkeypatch):
    """A sandbox whose team/ is a real copy (not a junction), so tests can break role files."""
    team = sandbox.path("team")
    import make_sandbox

    make_sandbox.remove_link(team)
    shutil.copytree(REAL_REPO / "team", team)
    return sandbox


# ---------------------------------------------------------------- lint_roles

def test_real_role_files_pass_lint():
    errors, _ = lint_roles.lint_all()
    assert errors == []


def test_lint_catches_missing_heading_and_bad_paths(own_team):
    writer = own_team.path("team/roles/writer.md")
    text = writer.read_text(encoding="utf-8")
    text = text.replace("## Quality bar", "## Standards")
    text += "\nAlso read `eval_data/<slug>/keywords.json` and `../profile/resume.md` and `C:/Users/x/file.md`.\n"
    writer.write_text(text, encoding="utf-8")
    errors, _ = lint_roles.lint_all()
    joined = "\n".join(errors)
    assert "writer: missing heading '## Quality bar'" in joined
    assert "eval_data" in joined and "../" in joined and "absolute path" in joined


def test_lint_catches_missing_outputs_and_done_items(own_team):
    coach = own_team.path("team/roles/coach.md")
    text = coach.read_text(encoding="utf-8").replace("cheat_sheet.md", "notes.md")
    text = text.split("## Done checklist")[0] + "## Done checklist\n- [ ] Only one item.\n"
    coach.write_text(text, encoding="utf-8")
    joined = "\n".join(lint_roles.lint_all()[0])
    assert "coach: Outputs section doesn't name cheat_sheet.md" in joined
    assert "Done checklist has 1 items" in joined


def test_lint_catches_held_out_company(own_team):
    own_team.path("postings/companies.txt").write_text("Globex Orbital\n", encoding="utf-8")
    analyst = own_team.path("team/roles/analyst.md")
    analyst.write_text(analyst.read_text(encoding="utf-8") + "\nExample from globex orbital.\n", encoding="utf-8")
    assert any("held-out company" in error for error in lint_roles.lint_all()[0])


def test_lint_needs_techniques_comment(own_team):
    manager = own_team.path("team/roles/manager.md")
    manager.write_text(manager.read_text(encoding="utf-8").split("-->", 1)[1], encoding="utf-8")
    assert any("Techniques" in error for error in lint_roles.lint_all()[0])


def test_claim_unit_definition_is_identical_in_writer_and_hiring_manager():
    def definition(role: str) -> str:
        text = (REAL_REPO / "team" / "roles" / f"{role}.md").read_text(encoding="utf-8")
        start = text.index("every resume bullet")
        return text[start:text.index("STAR answer", start)]

    assert definition("writer") == definition("hiring_manager")


def test_manager_role_matches_fake_manager_ids_and_cap():
    manager = (REAL_REPO / "team" / "roles" / "manager.md").read_text(encoding="utf-8")
    for needle in ("T01 analyst", "T02 writer", "T03 coach", "N < 3", "N = 3", "finish_job.py", "task.py --job <slug> list",
                   "wait --until-any-done --timeout 100"):
        assert needle in manager
    assert common.MAX_ROUND == 3


# ---------------------------------------------------------------- task template

def test_task_body_uses_template(sandbox):
    slug = sandbox.run("scripts/submit_job.py", "--posting", str(sandbox.path("postings/sample.md")),
                       "--keywords", str(sandbox.path("tmp/sample_keywords.json")), "--no-nudge").stdout.split()[-1]
    task = task_lib.create_task(slug, "T01")
    assert f"python scripts/task.py --job {slug} start T01" in task.body
    assert f"jobs/{slug}/" in task.body and "{goal}" not in task.body


# ---------------------------------------------------------------- validate_outputs

@pytest.fixture
def finished_job(sandbox):
    slug = sandbox.run("scripts/submit_job.py", "--posting", str(sandbox.path("postings/sample.md")),
                       "--keywords", str(sandbox.path("tmp/sample_keywords.json")), "--no-nudge").stdout.split()[-1]
    job = common.job_dir(slug)
    ids = fake_agent.fact_ids_for(job)
    counts = common.MODE_COUNTS["full"]
    fake_agent.analyst_outputs(job, ids)
    fake_agent.writer_outputs(job, ids, counts, 1)
    fake_agent.coach_outputs(job, counts, 1)
    fake_agent.review_output(job, "T04", 1, "default", False)
    fake_agent.review_output(job, "T05", 1, "default", True)
    return slug


def failed_checks(slug: str, role: str) -> list[str]:
    report = validate_outputs.validate(common.job_dir(slug), [role])
    return [check["check"] for check in report.checks if not check["ok"]]


@pytest.mark.parametrize("role", ["analyst", "writer", "coach", "hiring_manager", "code_qa"])
def test_fake_outputs_validate(finished_job, role):
    assert failed_checks(finished_job, role) == []


def test_validate_catches_writer_problems(finished_job):
    folder = common.job_dir(finished_job) / "outputs" / "writer"
    (folder / "cover_letter.md").write_text("Dear Team,\n\n" + "word " * 400 + "[F01].\n\nSincerely,\nX\n", encoding="utf-8")
    (folder / "resume.md").write_text("## Experience\n- Invented a rocket\n", encoding="utf-8")
    (folder / "star_answers.md").write_text("## Q1. One\n**Situation:** x [F01].\n", encoding="utf-8")
    failed = failed_checks(finished_job, "writer")
    assert "cover letter <= 350 words" in failed
    assert "5 STAR answers" in failed
    assert "every claim unit cited with a real ID" in failed


def test_validate_catches_failing_coach_tests_and_counts(finished_job):
    folder = common.job_dir(finished_job) / "outputs" / "coach"
    (folder / "solutions" / "p01.py").write_text("def solve(values):\n    return values\n", encoding="utf-8")
    (folder / "problems" / "p04.md").unlink()
    failed = failed_checks(finished_job, "coach")
    assert "the Coach's pytest passes" in failed and "4 problems" in failed


def test_validate_catches_review_without_verdict(finished_job):
    (common.job_dir(finished_job) / "reviews" / "R-T04.md").write_text("# Review\nLooks fine.\n", encoding="utf-8")
    assert "R-T04.md ends with a verdict line" in failed_checks(finished_job, "hiring_manager")


def test_validate_catches_analyst_stretch(finished_job):
    path = common.job_dir(finished_job) / "outputs" / "analyst" / "requirements_map.md"
    path.write_text(path.read_text(encoding="utf-8").replace("| M5 | Requirement 5 from the posting | GAP |", "| M5 | Requirement 5 | [F99] |"),
                    encoding="utf-8")
    assert "every requirement has real [F##] evidence or GAP" in failed_checks(finished_job, "analyst")


def test_validate_cli(finished_job, sandbox):
    result = sandbox.run("scripts/validate_outputs.py", finished_job, "--role", "writer", "--json")
    assert result.returncode == 0 and json.loads(result.stdout)["ok"] is True
    assert sandbox.run("scripts/validate_outputs.py", finished_job, "--role", "manager").returncode == 1


# ---------------------------------------------------------------- dry run with a fake agent

@pytest.mark.integration
def test_dry_run_with_fake_agent(sandbox):
    sandbox.env["FAKE_AGENT_DELAY"] = "0.2"
    sandbox.run("scripts/launch.py", "--fake", check=True)
    try:
        slug = sandbox.run("scripts/submit_job.py", "--posting", str(sandbox.path("postings/sample.md")),
                           "--keywords", str(sandbox.path("tmp/sample_keywords.json")), check=True).stdout.split()[-1]
        deadline = time.monotonic() + 120
        while sandbox.path("jobs/ACTIVE").exists() and time.monotonic() < deadline:
            time.sleep(1)
        assert not sandbox.path("jobs/ACTIVE").exists()
        log_before = sandbox.path(f"jobs/{slug}/log.md").read_text(encoding="utf-8").count("board pinged")

        result = sandbox.run("scripts/dry_run.py", "writer", slug, "--timeout", "60")
        assert result.returncode == 0, result.stdout + result.stderr
        assert "writer: done; validate_outputs PASS" in result.stdout

        assert not sandbox.path("jobs/ACTIVE").exists()  # restored to empty
        assert not sandbox.path(".herdr/dry_run").exists()
        assert json.loads(sandbox.path(f"jobs/{slug}/job.json").read_text(encoding="utf-8"))["status"] == "done"
        logs = list(sandbox.path("tmp/dry_runs").glob("writer-*.md"))
        assert len(logs) == 1 and "permission prompts seen on screen: none" in logs[0].read_text(encoding="utf-8")
        time.sleep(3)  # the board must not have pinged the Manager for the dry run
        assert sandbox.path(f"jobs/{slug}/log.md").read_text(encoding="utf-8").count("board pinged") == log_before
    finally:
        sandbox.run("scripts/launch.py", "--close")


@pytest.mark.integration
def test_dry_run_fails_when_agent_writes_nothing(sandbox):
    sandbox.env["FAKE_AGENT_DELAY"] = "0.2"
    sandbox.run("scripts/launch.py", "--fake", check=True)
    try:
        slug = sandbox.run("scripts/submit_job.py", "--posting", str(sandbox.path("postings/sample.md")),
                           "--keywords", str(sandbox.path("tmp/sample_keywords.json")), check=True).stdout.split()[-1]
        deadline = time.monotonic() + 120
        while sandbox.path("jobs/ACTIVE").exists() and time.monotonic() < deadline:
            time.sleep(1)
        sandbox.run("scripts/launch.py", "--close", check=True)

        sandbox.env["FAKE_AGENT_SKIP_OUTPUTS"] = "1"
        sandbox.run("scripts/launch.py", "--fake", check=True)
        result = sandbox.run("scripts/dry_run.py", "writer", slug, "--timeout", "60")
        assert result.returncode == 1, result.stdout
        assert "writer: done; validate_outputs FAIL" in result.stdout
        stashed = list(sandbox.path("tmp/dry_runs").glob("writer-*-previous/outputs/writer/resume.md"))
        assert len(stashed) == 1  # the fake team's old resume was moved aside, not validated
    finally:
        sandbox.run("scripts/launch.py", "--close")
