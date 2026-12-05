"""Phase 6: the single-prompt baseline (prompt rendering, reply splitting, run folders, refusal)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

import common

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "baseline"))

import run_baseline  # noqa: E402

COUNTS = {"resume_words_max": 600, "cover_letter_words_max": 350, "outreach": True, "linkedin_note_chars_max": 300,
          "star_answers": 5, "problems": 2, "questions": 5, "cheat_sheet": True}


@pytest.fixture
def job(sandbox):
    result = sandbox.run(
        "scripts/submit_job.py", "--posting", str(sandbox.path("postings/sample.md")),
        "--keywords", str(sandbox.path("tmp/sample_keywords.json")), "--no-nudge",
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.strip().splitlines()[-1]


def test_expected_files_follow_counts():
    files = run_baseline.expected_files(COUNTS)
    assert "outputs/coach/tests/test_p02.py" in files and "outputs/coach/problems/p03.md" not in files
    lean = run_baseline.expected_files({**COUNTS, "outreach": False, "star_answers": 0, "questions": 0, "cheat_sheet": False})
    assert "outputs/writer/outreach.md" not in lean and "outputs/writer/star_answers.md" not in lean
    assert "outputs/coach/questions.md" not in lean and "outputs/coach/cheat_sheet.md" not in lean


def test_split_reply_keeps_allowed_and_reports_missing_and_extra():
    allowed = ["outputs/writer/resume.md", "outputs/writer/cover_letter.md", "outputs/coach/solutions/p01.py"]
    reply = (
        "Here you go!\n"
        "=== FILE: outputs/writer/resume.md ===\n# Jordan\n- Built it [F01]\n"
        "=== FILE: outputs/coach/solutions/p01.py ===\n```python\ndef f():\n    return 1\n```\n"
        "=== FILE: ../../escape.md ===\nnope\n"
        "=== FILE: outputs/writer/notes.md ===\nextra\n"
    )
    files, missing, unexpected = run_baseline.split_reply(reply, allowed)

    assert files["outputs/writer/resume.md"] == "# Jordan\n- Built it [F01]\n"
    assert files["outputs/coach/solutions/p01.py"] == "def f():\n    return 1\n"  # the code fence is unwrapped
    assert missing == ["outputs/writer/cover_letter.md"]
    assert unexpected == ["../../escape.md", "outputs/writer/notes.md"]


def test_split_reply_with_no_delimiters_misses_everything():
    files, missing, unexpected = run_baseline.split_reply("I can't do that.", ["outputs/writer/resume.md"])
    assert files == {} and missing == ["outputs/writer/resume.md"] and unexpected == []


def test_prompt_has_inputs_and_contract_but_never_the_team(job):
    prompt = run_baseline.render_prompt(job)
    job_folder = common.job_dir(job)

    assert "{{" not in prompt
    assert (job_folder / "posting.md").read_text(encoding="utf-8").strip()[:80] in prompt
    assert "=== FILE: outputs/writer/resume.md ===" in prompt
    # The template, not the rendered prompt: a posting may well say "team".
    template = (common.baseline_dir() / "prompt.md").read_text(encoding="utf-8").lower().replace("hiring team", "")
    for word in ("team", "agent", "evaluat", "baseline", "reviewer", "judge"):
        assert word not in template, word


def test_run_writes_layout_validates_and_refuses_overwrite(job, sandbox):
    first = sandbox.run("baseline/run_baseline.py", "--job", job, "--backend", "openai", "--n", "2")
    assert first.returncode == 0, first.stderr
    assert "baseline-openai-2" in first.stdout

    folder = common.eval_dir(job) / "baseline-openai-1"
    record = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    assert record["backend"] == "openai" and record["model"] == "fake"
    assert record["split"]["missing"] == [] and record["validation"]["ok"] is True
    assert (folder / "reply.md").exists() and (folder / "profile" / "fact_bank.md").exists()
    assert (folder / "outputs" / "writer" / "resume.md").exists()

    before = (folder / "reply.md").read_bytes()
    again = sandbox.run("baseline/run_baseline.py", "--job", job, "--backend", "openai", "--n", "1")
    assert again.returncode == 1 and "refusing to overwrite" in again.stderr
    assert (folder / "reply.md").read_bytes() == before


def test_broken_contract_is_recorded_not_retried(job, monkeypatch):
    monkeypatch.setattr(run_baseline, "ask_model", lambda backend, slug, prompt: "=== FILE: outputs/writer/resume.md ===\n# Name\n- Did a thing\n")
    record = run_baseline.run_once(job, "claude", 1, "prompt")

    assert record["validation"]["ok"] is False
    assert "outputs/writer/cover_letter.md" in record["split"]["missing"]
    assert (common.eval_dir(job) / "baseline-claude-1" / "run.json").exists()


def test_cli_usage_errors(job, sandbox):
    assert sandbox.run("baseline/run_baseline.py", "--job", job, "--backend", "gemini").returncode == 2
    assert sandbox.run("baseline/run_baseline.py", "--job", job, "--backend", "openai", "--n", "0").returncode == 2
    assert sandbox.run("baseline/run_baseline.py", "--job", "no-such-job", "--backend", "openai").returncode == 1
