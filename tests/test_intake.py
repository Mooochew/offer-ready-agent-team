"""Phase 1: resume parsing, fact drafting with the quote check, fact edits and approval."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

import profile_lib

FIXTURES = Path(__file__).resolve().parent / "fixtures"


# ---------------------------------------------------------------- quote check

def test_quote_check_exact_match():
    resume = "- Built a Python service that reconciles 40,000 daily records\n"
    assert profile_lib.quote_in_resume("Built a Python service that reconciles 40,000 daily records", resume)


def test_quote_check_whitespace_only_difference_passes():
    resume = "TrailMap (React)\n- Built a hiking-trail web app with a team of 4 students\n"
    assert profile_lib.quote_in_resume("TrailMap (React)\n-   Built a hiking-trail   web app", resume)


def test_quote_check_missing_quote_fails():
    resume = "- Led weekly lab sections of 30 students\n"
    assert not profile_lib.quote_in_resume("Led a team of 30 engineers", resume)


def test_quote_check_is_not_case_or_punctuation_insensitive():
    resume = "Cut runtime from 95 minutes to 22 minutes\n"
    assert not profile_lib.quote_in_resume("cut runtime from 95 minutes to 22 minutes", resume)
    assert not profile_lib.quote_in_resume("Cut runtime from 95 minutes to 22 minutes.", resume)
    assert not profile_lib.quote_in_resume("   ", resume)


# ---------------------------------------------------------------- parse_resume

@pytest.mark.parametrize("fixture", ["resume_sample.pdf", "resume_sample.docx", "resume_sample.md"])
def test_parse_resume_formats(sandbox, fixture):
    result = sandbox.run("scripts/parse_resume.py", str(FIXTURES / fixture), check=True)
    assert "wrote profile/resume.md" in result.stdout.replace("\\", "/")
    text = sandbox.path("profile/resume.md").read_text(encoding="utf-8")
    assert "Built a Python service that reconciles 40,000 daily shipment records against carrier invoices" in text
    assert "Cut nightly batch runtime from 95 minutes to 22 minutes" in text
    assert "\n\n\n" not in text
    assert "  " not in text


def test_parse_resume_docx_keeps_headings(sandbox):
    sandbox.run("scripts/parse_resume.py", str(FIXTURES / "resume_sample.docx"), check=True)
    text = sandbox.path("profile/resume.md").read_text(encoding="utf-8")
    assert "## Experience" in text
    assert "- Built a hiking-trail web app with a team of 4 students" in text


def test_parse_resume_pasted_text(sandbox, tmp_path):
    pasted = tmp_path / "pasted.txt"
    pasted.write_text("Jordan   Rivera\n\n\n\nSkills:\tPython,   SQL and many other things worth listing here\n", encoding="utf-8")
    sandbox.run("scripts/parse_resume.py", "--text", str(pasted), check=True)
    assert sandbox.path("profile/resume.md").read_text(encoding="utf-8") == (
        "Jordan Rivera\n\nSkills: Python, SQL and many other things worth listing here\n"
    )


def test_parse_resume_needs_exactly_one_input(sandbox):
    assert sandbox.run("scripts/parse_resume.py").returncode == 2


# ---------------------------------------------------------------- draft_facts

def test_draft_facts_refuses_existing_bank_without_force(sandbox):
    result = sandbox.run("scripts/draft_facts.py")
    assert result.returncode == 1
    assert "--force" in result.stderr


def test_draft_facts_force_backs_up_and_flags_unverified(sandbox):
    old = sandbox.path("profile/fact_bank.json").read_text(encoding="utf-8")
    result = sandbox.run("scripts/draft_facts.py", "--force", check=True)

    backups = list(sandbox.path("profile").glob("fact_bank.*.bak.json"))
    assert len(backups) == 1
    assert backups[0].read_text(encoding="utf-8") == old

    bank = json.loads(sandbox.path("profile/fact_bank.json").read_text(encoding="utf-8"))
    by_text = {fact["text"]: fact for fact in bank["facts"]}
    inflated = by_text["As a TA, led a team of 30 engineers."]
    assert inflated["verified"] is False and inflated["status"] == "unverified"
    whitespace_only = next(fact for fact in bank["facts"] if fact["text"].startswith("TrailMap project"))
    assert whitespace_only["verified"] is True
    assert "1 unverified" in result.stdout
    assert [fact["id"] for fact in bank["facts"]][:3] == ["F01", "F02", "F03"]
    assert not sandbox.path("profile/approved.json").exists()


def test_draft_facts_without_resume(sandbox):
    sandbox.path("profile/resume.md").unlink()
    assert sandbox.run("scripts/draft_facts.py", "--force").returncode == 1


# ---------------------------------------------------------------- facts.py

def load_bank(sandbox) -> dict:
    return json.loads(sandbox.path("profile/fact_bank.json").read_text(encoding="utf-8"))


def test_ids_are_never_reused_across_delete_and_add(sandbox):
    before = load_bank(sandbox)
    last_id = before["facts"][-1]["id"]

    sandbox.run("scripts/facts.py", "delete", last_id, check=True)
    sandbox.run("scripts/facts.py", "delete", "F03", check=True)
    sandbox.run("scripts/facts.py", "add", "Won the Cascade State hackathon in 2025.", check=True)

    after = load_bank(sandbox)
    ids = [fact["id"] for fact in after["facts"]]
    assert "F03" not in ids
    assert last_id not in ids
    added = after["facts"][-1]
    assert added["id"] == f"F{before['next_id']:02d}"
    assert added["source"] == "added by you" and added["status"] == "added" and added["verified"] is True


def test_edit_keeps_source_and_resets_approval(sandbox):
    assert sandbox.run("scripts/approve_profile.py", "--check").returncode == 0
    source_before = load_bank(sandbox)["facts"][5]["source"]

    sandbox.run("scripts/facts.py", "edit", "F06", "Built a Python reconciliation service.", check=True)

    fact = load_bank(sandbox)["facts"][5]
    assert fact["text"] == "Built a Python reconciliation service."
    assert fact["source"] == source_before
    assert sandbox.run("scripts/approve_profile.py", "--check").returncode == 1
    assert "F06  Built a Python reconciliation service." in sandbox.path("profile/fact_bank.md").read_text(encoding="utf-8")


def test_hash_mismatch_detected_after_manual_change(sandbox):
    bank_path = sandbox.path("profile/fact_bank.json")
    bank = load_bank(sandbox)
    bank["facts"][0]["text"] = "Name: Someone Else."
    bank_path.write_text(json.dumps(bank), encoding="utf-8")
    result = sandbox.run("scripts/approve_profile.py", "--check")
    assert result.returncode == 1
    assert "fact_bank.json changed since approval" in result.stdout


def test_accept_unverified_then_approve(sandbox):
    sandbox.run("scripts/draft_facts.py", "--force", check=True)
    unverified = [fact for fact in load_bank(sandbox)["facts"] if fact["status"] == "unverified"]
    assert len(unverified) == 1
    fact_id = unverified[0]["id"]

    refused = sandbox.run("scripts/approve_profile.py")
    assert refused.returncode == 1 and fact_id in refused.stderr

    assert sandbox.run("scripts/facts.py", "accept", "F01").returncode == 1  # already verified
    sandbox.run("scripts/facts.py", "accept", fact_id, check=True)
    assert [f for f in load_bank(sandbox)["facts"] if f["id"] == fact_id][0]["status"] == "accepted_unverified"

    sandbox.run("scripts/approve_profile.py", check=True)
    assert sandbox.run("scripts/approve_profile.py", "--check").returncode == 0


def test_render_writes_agent_format(sandbox):
    sandbox.path("profile/fact_bank.md").unlink()
    sandbox.run("scripts/facts.py", "render", check=True)
    text = sandbox.path("profile/fact_bank.md").read_text(encoding="utf-8")
    assert "F06  At Northwind, built a Python service" in text
    assert '     source: "Built a Python service that reconciles' in text
    assert "     source: added by you" in text


def test_bad_fact_id(sandbox):
    assert sandbox.run("scripts/facts.py", "delete", "F999").returncode != 0
    assert sandbox.run("scripts/facts.py", "edit", "X1", "text").returncode != 0


def test_list_shows_status(sandbox):
    result = sandbox.run("scripts/facts.py", "list", check=True)
    assert "F01" in result.stdout and "0 unverified" in result.stdout


def test_approve_writes_hashes(sandbox):
    sandbox.path("profile/approved.json").unlink()
    sandbox.run("scripts/approve_profile.py", check=True)
    approval = json.loads(sandbox.path("profile/approved.json").read_text(encoding="utf-8"))
    assert set(approval["sha256"]) == {"fact_bank.json", "fact_bank.md", "resume.md"}
    assert approval["approved_at"]


def test_draft_keywords_fake_model(sandbox):
    out = sandbox.path("tmp/kw.json")
    sandbox.run("eval/draft_keywords.py", "--posting", str(sandbox.path("postings/sample.md")), "--out", str(out), check=True)
    keywords = json.loads(out.read_text(encoding="utf-8"))["keywords"]
    assert 15 <= len(keywords) <= 30
    assert len({keyword.lower() for keyword in keywords}) == len(keywords)


def test_real_profile_untouched_by_sandbox(sandbox):
    assert sandbox.path("profile").resolve() != (Path(__file__).resolve().parent.parent / "profile").resolve()


def test_make_sandbox_refuses_existing_dir(sandbox, tmp_path):
    target = sandbox.root.parent / "second"
    target.mkdir()
    (target / "keep.txt").write_text("x", encoding="utf-8")
    assert sandbox.run("scripts/make_sandbox.py", str(target)).returncode == 1
    assert sandbox.run("scripts/make_sandbox.py", str(target), "--force").returncode == 1  # not a sandbox
    shutil.rmtree(target)

    sandbox.run("scripts/make_sandbox.py", str(target), check=True)
    sandbox.run("scripts/make_sandbox.py", str(target), "--force", check=True)
    assert (target / "profile" / "approved.json").exists()
    real_scripts = Path(__file__).resolve().parent.parent / "scripts" / "common.py"
    assert real_scripts.exists()
