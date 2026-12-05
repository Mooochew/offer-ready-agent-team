"""Phase 6 redaction tests: redact_job.py on an invented job in a sandbox."""

from __future__ import annotations

import json
import shutil
import subprocess

import pytest

import common
import export_docx
import redact_job

SLUG = "demo-job"
EMAIL = "jordan.avery@example.com"
PHONES = ["(555) 014-2290", "555-014-2290", "555.014.2290", "+1 555 014 2290"]
ADDRESS = "1420 Harbor View Rd, Apt 3B"
CONTACT = f"Jordan Avery | {EMAIL} | {PHONES[0]} | {PHONES[1]} | {PHONES[2]} | {PHONES[3]} | {ADDRESS}"

# Must survive redaction untouched.
KEEP = ["2025", "85 pytest unit tests", "40 minutes to 12 minutes", "[F12]"]
BODY = (
    "## Experience\n"
    "- Wrote 85 pytest unit tests for the shipment service in 2025 [F12]\n"
    "- Cut the nightly build from 40 minutes to 12 minutes [F13]\n"
)
MARKDOWN = f"# Jordan Avery\n{CONTACT}\n\n{BODY}"


def write(path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def docx_text(path) -> str:
    return redact_job.docx_text(path)


@pytest.fixture
def fixture_job(sandbox):
    job = common.job_dir(SLUG)
    evaluation = common.eval_dir(SLUG)

    write(job / "job.json", json.dumps({"slug": SLUG, "status": "done", "contact": EMAIL}, indent=2))
    write(job / "profile" / "resume.md", MARKDOWN)
    write(job / "profile" / "fact_bank.md", f"- [F01] Contact: {EMAIL}, {PHONES[3]}, {ADDRESS}\n- [F12] Wrote 85 pytest unit tests (2025)\n")
    write(job / "outputs" / "writer" / "resume.md", MARKDOWN)
    write(job / "outputs" / "coach" / "solutions" / "p01.py", f"# Author: {EMAIL}\ndef add(a, b):\n    return a + b\n")
    write(job / "outputs" / "coach" / "__pycache__" / "p01.cpython-312.pyc", "junk")
    write(job / "final" / "resume.md", MARKDOWN)
    export_docx.export(job / "final" / "resume.md", job / "final" / "resume.docx")
    shutil.copy2(job / "final" / "resume.docx", job / "final" / "orphan.docx")
    shutil.copy2(sandbox.path("profile/uploads/resume_sample.pdf"), job / "profile" / "resume.pdf")

    judge = {
        "judge": "openai",
        "units": [
            {"id": "team/resume.md#1", "text": f"Contact\n{EMAIL}\n{PHONES[1]}", "cites": ["F01"], "verdict": "SUPPORTED",
             "reason": f"F01 lists {PHONES[2]} and {ADDRESS}."},
            {"id": "team/resume.md#2", "text": "Wrote 85 pytest unit tests in 2025", "cites": ["F12"], "verdict": "SUPPORTED", "reason": "ok"},
        ],
        "summary": {"team": {"units": 2, "unsupported_rate": 0.0}},
    }
    write(evaluation / "judge-openai.json", json.dumps(judge, indent=2))
    write(evaluation / "baseline-openai-1" / "reply.md", f"===FILE outputs/writer/resume.md===\n{MARKDOWN}")
    write(evaluation / "baseline-openai-1" / "outputs" / "writer" / "resume.md", MARKDOWN)

    shutil.copy2(common.code_root() / ".gitignore", sandbox.path(".gitignore"))
    return sandbox


def public_files(sandbox):
    folders = [sandbox.path(f"jobs/{SLUG}-public"), sandbox.path(f"eval_data/{SLUG}-public")]
    return [path for folder in folders for path in folder.rglob("*") if path.is_file()]


def all_public_text(sandbox) -> str:
    texts = []
    for path in public_files(sandbox):
        texts.append(docx_text(path) if path.suffix == ".docx" else path.read_text(encoding="utf-8"))
    return "\n".join(texts)


# ---------------------------------------------------------------- patterns

@pytest.mark.parametrize("phone", PHONES + ["(555)014-2290", "1-555-014-2290"])
def test_phone_formats_are_redacted(phone):
    counts = {"address": 0, "email": 0, "phone": 0}
    assert redact_job.redact_text(f"call {phone} today", counts) == "call [phone] today"


@pytest.mark.parametrize("address", ["1420 Harbor View Rd", "1420 Harbor View Rd, Apt 3B", "77 Main Street",
                                     "9 Elm St., Springfield, OR 97477", "200 W 42nd St", "PO Box 12"])
def test_address_formats_are_redacted(address):
    counts = {"address": 0, "email": 0, "phone": 0}
    assert redact_job.redact_text(f"at {address} now", counts) == "at [address] now"


@pytest.mark.parametrize("text", KEEP + ["2026-12-04T18:30:00", "raised coverage from 41% to 87%", "40,000 daily records",
                                         "CS 162 Data Structures", "sha 3f2a9c", "June 2026 - September 2026"])
def test_ordinary_text_is_kept(text):
    counts = {"address": 0, "email": 0, "phone": 0}
    assert redact_job.redact_text(text, counts) == text
    assert not any(counts.values())


# ---------------------------------------------------------------- the script

def test_public_copies_hold_no_contact_details(fixture_job):
    result = fixture_job.run("scripts/redact_job.py", SLUG)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "self-check: ok" in result.stdout

    text = all_public_text(fixture_job)
    for secret in [EMAIL, "Harbor View", *PHONES, "014-2290", "014 2290", "014.2290"]:
        assert secret not in text, secret
    for kept in KEEP:
        assert kept in text, kept
    assert "[email]" in text and "[phone]" in text and "[address]" in text

    # Every JSON file still parses, including the judge file with an email after "\n".
    for path in public_files(fixture_job):
        if path.suffix == ".json":
            json.loads(path.read_text(encoding="utf-8"))
    judge = json.loads(fixture_job.path(f"eval_data/{SLUG}-public/judge-openai.json").read_text(encoding="utf-8"))
    assert judge["units"][0]["text"] == "Contact\n[email]\n[phone]"

    # The originals are untouched.
    assert EMAIL in common.job_dir(SLUG).joinpath("profile/resume.md").read_text(encoding="utf-8")


def test_docx_is_rebuilt_and_orphans_and_binaries_dropped(fixture_job):
    result = fixture_job.run("scripts/redact_job.py", SLUG)
    assert result.returncode == 0, result.stdout + result.stderr

    original = common.job_dir(SLUG) / "final" / "resume.docx"
    rebuilt = fixture_job.path(f"jobs/{SLUG}-public/final/resume.docx")
    assert rebuilt.exists()
    assert rebuilt.read_bytes() != original.read_bytes()
    assert EMAIL in docx_text(original)
    rebuilt_text = docx_text(rebuilt)
    assert EMAIL not in rebuilt_text and "014-2290" not in rebuilt_text and "Harbor View" not in rebuilt_text
    assert "[email]" in rebuilt_text and "85 pytest unit tests" in rebuilt_text

    public = fixture_job.path(f"jobs/{SLUG}-public")
    assert not (public / "final" / "orphan.docx").exists()
    assert not (public / "profile" / "resume.pdf").exists()
    assert "orphan.docx (no markdown source)" in result.stdout
    assert "resume.pdf (binary, cannot redact)" in result.stdout
    assert not (public / "outputs" / "coach" / "__pycache__").exists()
    assert "[email]" in (public / "outputs" / "coach" / "solutions" / "p01.py").read_text(encoding="utf-8")


def test_refuses_existing_public_copy_without_force(fixture_job):
    assert fixture_job.run("scripts/redact_job.py", SLUG).returncode == 0
    marker = fixture_job.path(f"jobs/{SLUG}-public/marker.txt")
    marker.write_text("keep me", encoding="utf-8")

    refused = fixture_job.run("scripts/redact_job.py", SLUG)
    assert refused.returncode == 1
    assert "--force" in refused.stderr
    assert marker.exists()

    forced = fixture_job.run("scripts/redact_job.py", SLUG, "--force")
    assert forced.returncode == 0, forced.stdout + forced.stderr
    assert not marker.exists()


def test_usage_errors(fixture_job):
    assert fixture_job.run("scripts/redact_job.py", "Bad Slug").returncode == 2
    assert fixture_job.run("scripts/redact_job.py").returncode == 2
    assert fixture_job.run("scripts/redact_job.py", "no-such-job").returncode == 1
    assert fixture_job.run("scripts/redact_job.py", f"{SLUG}-public").returncode == 1


def test_gitignore_exceptions_added_once_and_unignore(fixture_job):
    gitignore = fixture_job.path(".gitignore")
    expected = [f"!/jobs/{SLUG}-public/", f"!/eval_data/{SLUG}-public/"]

    fixture_job.run("scripts/redact_job.py", SLUG, check=True)
    first = gitignore.read_text(encoding="utf-8")
    for line in expected:
        assert first.splitlines().count(line) == 1, line

    second_run = fixture_job.run("scripts/redact_job.py", SLUG, "--force", check=True)
    assert "exceptions already present" in second_run.stdout
    assert gitignore.read_text(encoding="utf-8") == first

    git = shutil.which("git")
    if not git:
        pytest.skip("git not installed")
    root = fixture_job.root
    subprocess.run([git, "init", "-q"], cwd=root, check=True)

    def ignored(relative: str) -> bool:
        return subprocess.run([git, "check-ignore", "-q", relative], cwd=root).returncode == 0

    assert not ignored(f"jobs/{SLUG}-public/final/resume.md")
    assert not ignored(f"eval_data/{SLUG}-public/judge-openai.json")
    assert ignored(f"jobs/{SLUG}/final/resume.md")
    assert ignored(f"eval_data/{SLUG}/judge-openai.json")
    assert ignored("jobs/other-job-public/x.md")


def test_self_check_fails_on_leftovers(tmp_path):
    write(tmp_path / "notes.md", f"reach me at {EMAIL}\n")
    write(tmp_path / "clean.md", "nothing here, 85 pytest unit tests\n")
    leftovers = redact_job.scan_for_leftovers(tmp_path)
    assert len(leftovers) == 1 and "notes.md:1: email or phone" in leftovers[0]
    assert EMAIL not in leftovers[0]
