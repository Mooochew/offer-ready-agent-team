"""Phase 4: the Python helpers behind the web app (background ops and prep-test results)."""

from __future__ import annotations

import json


def test_run_op_with_result_file(sandbox):
    posting = sandbox.path("postings/sample.md")
    result = sandbox.run("scripts/run_op.py", "0123456789abcdef", "--result", "tmp/keywords/k.json", "--",
                         "eval/draft_keywords.py", "--posting", str(posting), "--out", str(sandbox.path("tmp/keywords/k.json")))
    assert result.returncode == 0, result.stderr
    status = json.loads(sandbox.path("tmp/ops/0123456789abcdef.json").read_text(encoding="utf-8"))
    assert status["status"] == "done" and status["result"] == "tmp/keywords/k.json"
    assert 15 <= len(json.loads(sandbox.path("tmp/keywords/k.json").read_text(encoding="utf-8"))["keywords"]) <= 30


def test_run_op_records_failure_and_refuses_outside_scripts(sandbox):
    failed = sandbox.run("scripts/run_op.py", "aaaaaaaaaaaaaaaa", "--", "scripts/facts.py", "delete", "F99")
    assert failed.returncode == 1
    assert json.loads(sandbox.path("tmp/ops/aaaaaaaaaaaaaaaa.json").read_text(encoding="utf-8"))["status"] == "failed"

    refused = sandbox.run("scripts/run_op.py", "bbbbbbbbbbbbbbbb", "--", "../evil.py")
    assert refused.returncode == 2
    assert json.loads(sandbox.path("tmp/ops/bbbbbbbbbbbbbbbb.json").read_text(encoding="utf-8"))["status"] == "failed"
    assert sandbox.run("scripts/run_op.py", "not-hex", "--", "scripts/facts.py", "list").returncode == 2


def test_run_prep_tests_reports_each_problem(sandbox):
    import common
    import fake_agent

    slug = sandbox.run("scripts/submit_job.py", "--posting", str(sandbox.path("postings/sample.md")),
                       "--keywords", str(sandbox.path("tmp/sample_keywords.json")), "--no-nudge", check=True).stdout.split()[-1]
    fake_agent.coach_outputs(common.job_dir(slug), common.MODE_COUNTS["full"], 1)
    solution = common.job_dir(slug) / "outputs" / "coach" / "solutions" / "p02.py"
    solution.write_text("def solve(values):\n    return values\n", encoding="utf-8")

    result = sandbox.run("scripts/run_prep_tests.py", slug)
    report = json.loads(result.stdout)
    passed = {problem["problem"]: problem["passed"] for problem in report["problems"]}
    assert passed == {"p01": True, "p02": False, "p03": True, "p04": True}
    assert sandbox.run("scripts/run_prep_tests.py", "Bad_Slug").returncode != 0
