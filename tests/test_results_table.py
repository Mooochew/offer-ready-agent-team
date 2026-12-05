"""Phase 7: the README results table is generated from the evaluation files, never retyped."""

from __future__ import annotations

import common
import results_table

METRICS = {
    "runs": {
        "team": {
            "contract": {"ok": True}, "citations": {"units": 62, "cited": 62, "coverage": 1.0},
            "keywords": {"coverage": 0.8}, "limits": {"all_ok": True}, "tests": {"pass_rate": 1.0},
            "process": {"revision_rounds": 2, "duration_s": 1800},
        },
        "baseline-openai-1": {
            "contract": {"ok": False}, "citations": {"units": 57, "cited": 56, "coverage": 0.9825},
            "keywords": {"coverage": 0.5}, "limits": {"all_ok": True}, "tests": {"pass_rate": 0.75}, "process": None,
        },
    }
}
JUDGES = {
    "openai": {"summary": {"team": {"units": 62, "not_supported": 1, "unsupported_rate": 0.0161},
                           "baseline-openai-1": {"units": 57, "not_supported": 6, "unsupported_rate": 0.1053}}},
    "claude": None,
}
RUBRIC = {"mean": {"team": {"tailoring": 4.5, "specificity": 4.0, "tone": 4.0, "prep_usefulness": 5.0},
                   "baseline-openai-1": {"tailoring": 3.0, "specificity": 3.0, "tone": 4.0, "prep_usefulness": 3.0}}}
HUMAN = {"agreement": {"openai": {"compared": 20, "agree": 18, "rate": 0.9}, "claude": {"compared": 0, "agree": 0, "rate": None}}}


def test_table_has_every_run_and_metric():
    table = results_table.render(METRICS, JUDGES, RUBRIC, HUMAN)
    lines = table.splitlines()

    assert lines[0] == "| Metric | Team | Baseline OpenAI #1 |"
    assert "| Claim units cited | 100% (62/62) | 98% (56/57) |" in lines
    assert "| Unsupported claims, OpenAI judge | 2% (1/62) | 11% (6/57) |" in lines
    assert "| Unsupported claims, Claude judge | n/a | n/a |" in lines  # missing judge file
    assert "| Contract followed (files, counts, limits) | yes | no |" in lines
    assert "| Rubric: prep usefulness (1-5, blind) | 5.0 | 3.0 |" in lines
    assert "| Revision rounds | 2 | - |" in lines and "| Wall-clock time | 30 min | - |" in lines
    assert "OpenAI judge 90% (18/20); Claude judge n/a (0/0)" in table


def test_no_human_check_yet():
    assert "Human check: not done yet." in results_table.render(METRICS, {}, None, None)


def test_cli_prints_table_and_refuses_without_metrics(sandbox):
    slug = "acme-swe-20260101-public"
    missing = sandbox.run("scripts/results_table.py", "--job", slug)
    assert missing.returncode == 1 and "metrics.json" in missing.stderr

    common.write_json(common.eval_dir(slug) / "metrics.json", METRICS)
    result = sandbox.run("scripts/results_table.py", "--job", slug)
    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("| Metric | Team | Baseline OpenAI #1 |")

    assert sandbox.run("scripts/results_table.py", "--job", "Bad Slug").returncode == 2
