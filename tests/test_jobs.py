"""Phase 1: slugs, submit refusals and job folder contents, cancel, and --help on every CLI."""

from __future__ import annotations

import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import pytest

import common

REAL_REPO = Path(__file__).resolve().parent.parent


def submit(sandbox, *extra: str) -> subprocess.CompletedProcess:
    return sandbox.run(
        "scripts/submit_job.py",
        "--posting", str(sandbox.path("postings/sample.md")),
        "--keywords", str(sandbox.path("tmp/sample_keywords.json")),
        "--no-nudge",
        *extra,
    )


# ---------------------------------------------------------------- slugs

@pytest.mark.parametrize("slug", ["acme-junior-swe-20261204", "a", "x1-2"])
def test_valid_slugs(slug):
    assert common.validate_slug(slug) == slug


@pytest.mark.parametrize("slug", ["", "Acme", "a_b", "../x", "a/b", "-a", "a-", "a b", "é"])
def test_invalid_slugs(slug):
    with pytest.raises(ValueError):
        common.validate_slug(slug)


def test_make_slug_is_unique(sandbox):
    date = dt.date(2026, 12, 4)
    first = common.make_slug("Acme Robotics, Inc.", "Junior Software Engineer (Fleet)", date)
    assert first == "acme-robotics-inc-junior-software-engineer-fleet-20261204"
    (sandbox.path("jobs") / first).mkdir()
    second = common.make_slug("Acme Robotics, Inc.", "Junior Software Engineer (Fleet)", date)
    assert second == first + "-2"
    (sandbox.path("eval_data") / second).mkdir()
    assert common.make_slug("Acme Robotics, Inc.", "Junior Software Engineer (Fleet)", date) == first + "-3"


def test_job_dir_rejects_traversal():
    with pytest.raises(ValueError):
        common.job_dir("../profile")


# ---------------------------------------------------------------- submit

def test_submit_creates_job_folder(sandbox):
    result = submit(sandbox, "--url", "https://example.com/job/1")
    assert result.returncode == 0, result.stderr
    slug = result.stdout.strip().splitlines()[-1]
    assert slug.startswith("acme-robotics-junior-software-engineer-")

    job = sandbox.path(f"jobs/{slug}")
    for name in ("posting.md", "company_notes.md", "request.md", "profile/resume.md", "profile/fact_bank.md", "log.md", "job.json"):
        assert (job / name).exists(), name
    for folder in ("tasks", "outputs/writer", "outputs/coach", "outputs/analyst", "reviews", "final"):
        assert (job / folder).is_dir(), folder

    request, body = common.parse_front_matter((job / "request.md").read_text(encoding="utf-8"))
    assert request["mode"] == "full"
    assert request["team_hash"] == "untracked"
    assert request["counts"]["star_answers"] == 5 and request["counts"]["problems"] == 4
    assert "https://example.com/job/1" in body

    assert (job / "profile/fact_bank.md").read_text(encoding="utf-8") == sandbox.path("profile/fact_bank.md").read_text(encoding="utf-8")

    keywords = json.loads(sandbox.path(f"eval_data/{slug}/keywords.json").read_text(encoding="utf-8"))
    assert "Python" in keywords["keywords"] and keywords["frozen_at"]
    meta = json.loads(sandbox.path(f"eval_data/{slug}/meta.json").read_text(encoding="utf-8"))
    assert meta["showcase"] is False and meta["origin"] == "cli"

    # Keywords and flags never land in the job folder the team reads.
    job_text = " ".join(path.read_text(encoding="utf-8") for path in job.rglob("*") if path.is_file())
    assert "keywords.json" not in job_text and "showcase" not in job_text

    assert sandbox.path("jobs/ACTIVE").read_text(encoding="utf-8").strip() == slug
    log = (job / "log.md").read_text(encoding="utf-8")
    assert "job submitted (origin: cli, mode: full)" in log


def test_submit_origin_ui_and_short_mode(sandbox):
    result = sandbox.run(
        "scripts/submit_job.py", "--posting", str(sandbox.path("postings/sample.md")),
        "--mode", "short", "--origin", "ui", "--no-nudge",
    )
    assert result.returncode == 0, result.stderr
    slug = result.stdout.strip().splitlines()[-1]
    request = common.parse_front_matter(sandbox.path(f"jobs/{slug}/request.md").read_text(encoding="utf-8"))[0]
    assert request["mode"] == "short" and request["counts"]["problems"] == 2 and request["counts"]["star_answers"] == 0
    assert "origin: ui" in sandbox.path(f"jobs/{slug}/log.md").read_text(encoding="utf-8")


def test_submit_refuses_without_approval(sandbox):
    sandbox.path("profile/approved.json").unlink()
    result = submit(sandbox)
    assert result.returncode == 1 and "not approved" in result.stderr
    assert not list(sandbox.path("jobs").glob("acme*"))


def test_submit_refuses_after_unapproved_edit(sandbox):
    sandbox.run("scripts/facts.py", "edit", "F06", "Built a reconciliation service.", check=True)
    result = submit(sandbox)
    assert result.returncode == 1 and "not approved" in result.stderr


def test_submit_refuses_when_hash_mismatch(sandbox):
    resume = sandbox.path("profile/resume.md")
    resume.write_text(resume.read_text(encoding="utf-8") + "\nExtra line\n", encoding="utf-8")
    result = submit(sandbox)
    assert result.returncode == 1 and "resume.md changed since approval" in result.stderr


def test_submit_refuses_while_active(sandbox):
    assert submit(sandbox).returncode == 0
    result = submit(sandbox)
    assert result.returncode == 1 and "is active" in result.stderr


def test_submit_full_mode_needs_keywords(sandbox):
    result = sandbox.run("scripts/submit_job.py", "--posting", str(sandbox.path("postings/sample.md")), "--no-nudge")
    assert result.returncode == 1 and "--keywords" in result.stderr


def test_submit_refuses_missing_posting(sandbox):
    result = sandbox.run(
        "scripts/submit_job.py", "--posting", "nope.md",
        "--keywords", str(sandbox.path("tmp/sample_keywords.json")), "--no-nudge",
    )
    assert result.returncode == 1 and "not found" in result.stderr


def test_submit_refuses_bad_keywords_file(sandbox):
    bad = sandbox.path("tmp/bad.json")
    bad.write_text("[]", encoding="utf-8")
    result = sandbox.run(
        "scripts/submit_job.py", "--posting", str(sandbox.path("postings/sample.md")), "--keywords", str(bad), "--no-nudge"
    )
    assert result.returncode == 1


def test_submit_without_no_nudge_and_no_team_fails_cleanly(sandbox):
    result = sandbox.run(
        "scripts/submit_job.py", "--posting", str(sandbox.path("postings/sample.md")),
        "--keywords", str(sandbox.path("tmp/sample_keywords.json")),
    )
    assert result.returncode == 1
    assert "could not be nudged" in result.stderr


# ---------------------------------------------------------------- cancel

def test_cancel_clears_active(sandbox):
    slug = submit(sandbox).stdout.strip().splitlines()[-1]
    sandbox.run("scripts/cancel_job.py", check=True)
    assert not sandbox.path("jobs/ACTIVE").exists()
    state = json.loads(sandbox.path(f"jobs/{slug}/job.json").read_text(encoding="utf-8"))
    assert state["status"] == "cancelled"
    assert "job cancelled" in sandbox.path(f"jobs/{slug}/log.md").read_text(encoding="utf-8")
    assert submit(sandbox).returncode == 0  # a new job is allowed again


def test_cancel_without_job(sandbox):
    assert sandbox.run("scripts/cancel_job.py").returncode == 1
    assert sandbox.run("scripts/cancel_job.py", "../etc").returncode == 1


# ---------------------------------------------------------------- --help everywhere

CLIS = sorted(
    [path.relative_to(REAL_REPO).as_posix() for path in (REAL_REPO / "scripts").glob("*.py")]
    + [path.relative_to(REAL_REPO).as_posix() for path in (REAL_REPO / "eval").glob("*.py")]
)
LIBRARIES = {"scripts/common.py", "scripts/openai_client.py", "scripts/profile_lib.py", "scripts/herdr_client.py"}


@pytest.mark.parametrize("cli", [cli for cli in CLIS if cli not in LIBRARIES])
def test_every_cli_has_help(cli):
    result = subprocess.run([sys.executable, str(REAL_REPO / cli), "--help"], capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    assert "usage" in result.stdout.lower()
