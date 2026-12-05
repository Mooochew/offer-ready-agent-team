"""End to end: launch the fake team in a sandbox, submit, and let it run hands-off.

The `local` variant runs everywhere. The `herdr` variant (pytest -m herdr) uses the real Herdr
that is installed (the desktop app's `hc` backend, else the older `herdr` CLI) and is skipped
when there is none. It opens an "offer-ready" space in the Herdr window while it runs.
"""

from __future__ import annotations

import json
import time

import pytest

import herdr_client

EXPECTED_TASKS = ["T01", "T02", "T03", "T04", "T05", "T02r2", "T03r2", "T04r2", "T05r2"]


def task_statuses(sandbox, slug: str) -> dict[str, str]:
    listing = sandbox.run("scripts/task.py", "--job", slug, "list", "--json", check=True)
    return {task["id"]: task["status"] for task in json.loads(listing.stdout)}


def wait_until(predicate, timeout: float, poll: float = 1.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(poll)
    return False


@pytest.fixture
def launched(sandbox, request):
    backend = request.param
    if backend == "herdr":
        if not herdr_client.herdr_available():
            pytest.skip("Herdr is not installed")
        backend = "hc" if herdr_client.hc_bin() and herdr_client.herdr_app_bin() else "herdr"
    sandbox.env["HERDR_BACKEND"] = backend
    sandbox.env["FAKE_AGENT_DELAY"] = "0.3"
    sandbox.run("scripts/launch.py", "--fake", check=True)
    try:
        assert wait_until(lambda: json.loads(sandbox.run("scripts/team_status.py").stdout)["online"], 30, 0.5)
        yield sandbox
    finally:
        sandbox.run("scripts/launch.py", "--close")


def submit(sandbox) -> str:
    result = sandbox.run(
        "scripts/submit_job.py", "--posting", str(sandbox.path("postings/sample.md")),
        "--keywords", str(sandbox.path("tmp/sample_keywords.json")),
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.strip().splitlines()[-2].removeprefix("created jobs/")


def check_full_run(sandbox) -> None:
    slug = submit(sandbox)
    assert wait_until(lambda: not sandbox.path("jobs/ACTIVE").exists(), 300), "job did not finish in 5 minutes"

    statuses = task_statuses(sandbox, slug)
    assert sorted(statuses) == sorted(EXPECTED_TASKS)
    assert set(statuses.values()) == {"done"}

    job = sandbox.path(f"jobs/{slug}")
    for name in ("resume.md", "resume.docx", "cover_letter.md", "cover_letter.docx", "outreach.md", "star_answers.md"):
        assert (job / "final" / name).exists(), name
    for markdown in (job / "final").glob("*.md"):
        assert "[F" not in markdown.read_text(encoding="utf-8")
    assert (job / "reviews" / "R-T04.md").exists() and (job / "reviews" / "R-T04r2.md").exists()
    assert json.loads((job / "job.json").read_text(encoding="utf-8"))["status"] == "done"
    assert sandbox.run("scripts/check_citations.py", str(job / "outputs" / "writer")).returncode == 0
    log = (job / "log.md").read_text(encoding="utf-8")
    assert log.count("board pinged manager") == len(EXPECTED_TASKS)


@pytest.mark.integration
@pytest.mark.parametrize("launched", ["local"], indirect=True)
def test_fake_run_local(launched):
    check_full_run(launched)


@pytest.mark.herdr
@pytest.mark.parametrize("launched", ["herdr"], indirect=True)
def test_fake_run_herdr(launched):
    check_full_run(launched)


@pytest.mark.integration
@pytest.mark.parametrize("launched", ["local"], indirect=True)
def test_cancel_stops_dispatch(launched):
    sandbox = launched
    sandbox.run("scripts/launch.py", "--close", check=True)
    sandbox.env["FAKE_AGENT_DELAY"] = "3"
    sandbox.run("scripts/launch.py", "--fake", check=True)

    slug = submit(sandbox)
    assert wait_until(lambda: "T02" in task_statuses(sandbox, slug), 60, 0.3)
    sandbox.run("scripts/cancel_job.py", check=True)
    frozen = task_statuses(sandbox, slug)
    time.sleep(8)

    after = task_statuses(sandbox, slug)
    assert set(after) == set(frozen), "no new tasks may be created after cancel"
    assert "T04" not in after
    log = (sandbox.path(f"jobs/{slug}/log.md")).read_text(encoding="utf-8")
    after_cancel = log.split("job cancelled", 1)[1]
    assert "board pinged manager" not in after_cancel
    assert "dispatched" not in after_cancel


@pytest.mark.integration
def test_codex_reset_menu_is_answered(sandbox):
    """Codex 0.17x opens a menu on /new; the nudge must press Enter instead of typing the task into it."""
    sandbox.env["HERDR_BACKEND"] = "local"
    sandbox.env["FAKE_AGENT_DELAY"] = "0.3"
    sandbox.env["FAKE_AGENT_RESET_MENU"] = "1"
    sandbox.run("scripts/launch.py", "--fake", check=True)
    try:
        assert wait_until(lambda: json.loads(sandbox.run("scripts/team_status.py").stdout)["online"], 30, 0.5)
        check_full_run(sandbox)
        local_outputs = "".join(path.read_text(encoding="utf-8", errors="replace")
                                for path in sandbox.path(".herdr/local").glob("*.out"))
        assert "Where should the new conversation run?" in local_outputs  # the menu really appeared
        assert "swallowed the line" not in local_outputs
    finally:
        sandbox.run("scripts/launch.py", "--close")
