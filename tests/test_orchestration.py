"""Phase 2 unit tests: task state machine, IDs, board pings, nudge order, status fallback, citations, decisions."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import board
import check_citations
import common
import fake_manager
import herdr_client
import nudge
import strip_citations
import task as task_lib


@pytest.fixture
def job(sandbox):
    result = sandbox.run(
        "scripts/submit_job.py", "--posting", str(sandbox.path("postings/sample.md")),
        "--keywords", str(sandbox.path("tmp/sample_keywords.json")), "--no-nudge",
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.strip().splitlines()[-1]


def write_review(slug: str, review_id: str, verdict: str, issues: int = 2) -> None:
    lines = ["# Review", "", "Some notes.", "", f"verdict: {verdict}"]
    lines += [f"{n}. Location: resume.md bullet {n}. Problem: issue {n}. Required fix: fix {n}." for n in range(1, issues + 1)]
    path = common.job_dir(slug) / "reviews" / task_lib.review_file_name(review_id)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def finish_task(slug: str, task_id: str) -> None:
    if not task_lib.task_path(slug, task_id).exists():
        task_lib.create_task(slug, task_id)
    task_lib.transition(slug, task_id, "start")
    task_lib.transition(slug, task_id, "done")


# ---------------------------------------------------------------- IDs and the state machine

@pytest.mark.parametrize("task_id,expected", [("T01", ("T01", 1)), ("T02r2", ("T02", 2)), ("T05r3", ("T05", 3))])
def test_task_ids(task_id, expected):
    assert task_lib.parse_task_id(task_id) == expected


@pytest.mark.parametrize("task_id", ["T06", "T00", "T01r2", "T02r4", "T02r1", "t02", "T2", "T02-r2", ""])
def test_bad_task_ids(task_id):
    with pytest.raises(task_lib.TaskError):
        task_lib.parse_task_id(task_id)


def test_review_file_naming():
    assert task_lib.review_file_name("T04") == "R-T04.md"
    assert task_lib.review_file_name("T04r2") == "R-T04r2.md"
    assert task_lib.task_id_for("T02", 1) == "T02" and task_lib.task_id_for("T02", 3) == "T02r3"


def test_state_machine(job):
    task_lib.create_task(job, "T01")
    with pytest.raises(task_lib.TaskError):
        task_lib.transition(job, "T01", "done")  # todo -> done is not allowed
    task_lib.transition(job, "T01", "start")
    task_lib.transition(job, "T01", "block", "stuck")
    task_lib.transition(job, "T01", "start")  # blocked -> in_progress
    finished = task_lib.transition(job, "T01", "done")
    assert finished.status == "done" and finished.meta["started"] and finished.meta["finished"]
    for action in ("start", "block", "cancel", "done"):
        with pytest.raises(task_lib.TaskError):
            task_lib.transition(job, "T01", action)
    log = (common.job_dir(job) / "log.md").read_text(encoding="utf-8")
    assert "T01 analyst: todo -> in_progress" in log and "T01 analyst: in_progress -> done" in log


def test_task_file_contract(job):
    task = task_lib.create_task(job, "T04")
    assert task.path.name == "T04-hiring_manager.md"
    meta, body = common.parse_front_matter(task.path.read_text(encoding="utf-8"))
    for key in ("id", "role", "title", "status", "round", "depends_on", "inputs", "outputs", "review_by", "created", "started", "finished"):
        assert key in meta
    assert meta["depends_on"] == ["T02"] and meta["outputs"] == ["reviews/R-T04.md"]
    for heading in ("## Goal", "## Instructions", "## Acceptance criteria", "## Revision notes"):
        assert heading in body


def test_duplicate_guard(job, sandbox):
    sandbox.run("scripts/task.py", "new", "T01", check=True)
    result = sandbox.run("scripts/task.py", "new", "T01")
    assert result.returncode == 1 and "already exists" in result.stderr


def test_revision_needs_revise_review(job):
    finish_task(job, "T01")
    finish_task(job, "T02")
    finish_task(job, "T04")
    with pytest.raises(task_lib.TaskError):
        task_lib.create_task(job, "T02r2")  # no review file yet
    write_review(job, "T04", "PASS", issues=0)
    with pytest.raises(task_lib.TaskError):
        task_lib.create_task(job, "T02r2")
    write_review(job, "T04", "REVISE")
    revision = task_lib.create_task(job, "T02r2")
    assert revision.meta["round"] == 2 and revision.meta["depends_on"] == ["T04"]
    assert "reviews/R-T04.md" in revision.meta["inputs"] and revision.meta["review_by"] == "T04r2"
    assert "1. Location: resume.md bullet 1" in revision.body and "2. Location" in revision.body
    rereview = task_lib.create_task(job, "T04r2")
    assert rereview.meta["outputs"] == ["reviews/R-T04r2.md"] and "reviews/R-T04.md" in rereview.meta["inputs"]


def test_cli_list_and_wait(job, sandbox):
    sandbox.run("scripts/task.py", "new", "T01", check=True)
    listing = sandbox.run("scripts/task.py", "list", check=True).stdout
    assert "T01" in listing and "todo" in listing
    waited = sandbox.run("scripts/task.py", "wait", "--until-any-done", "--timeout", "1", check=True)
    assert "no task finished" in waited.stdout


def test_wait_sees_a_finish(job):
    import threading

    task_lib.create_task(job, "T01")
    task_lib.transition(job, "T01", "start")
    timer = threading.Timer(1.0, lambda: task_lib.transition(job, "T01", "done"))
    timer.start()
    assert task_lib.wait_for_change(job, timeout=10, poll=0.2) == ["T01 done"]


def test_parse_review_variants(tmp_path):
    review = tmp_path / "R-T04.md"
    review.write_text("Notes mention verdict: maybe\n\n**Verdict:** REVISE\n1. First issue\n   continues here\n2) Second issue\n", encoding="utf-8")
    assert task_lib.parse_review(review) == ("REVISE", ["First issue continues here", "Second issue"])
    review.write_text("verdict: PASS\n", encoding="utf-8")
    assert task_lib.parse_review(review) == ("PASS", [])
    review.write_text("no verdict here\n", encoding="utf-8")
    assert task_lib.parse_review(review) == (None, [])


def test_done_reencodes_outputs_as_utf8(job):
    # Hiring Manager dry run 1: Codex wrote its review through PowerShell 5.1 in cp1252.
    finish_task(job, "T01")
    finish_task(job, "T02")
    task_lib.create_task(job, "T04")
    task_lib.transition(job, "T04", "start")
    review = common.job_dir(job) / "reviews" / "R-T04.md"
    review.write_bytes("Quote: “Spring 2026”\n\nverdict: REVISE\n1. Fix it.\n".encode("cp1252"))
    bom_file = common.job_dir(job) / "outputs" / "writer" / "resume.md"
    bom_file.parent.mkdir(parents=True, exist_ok=True)
    bom_file.write_bytes("﻿# Resume\n".encode("utf-8"))

    task_lib.transition(job, "T04", "done")

    assert review.read_text(encoding="utf-8").startswith("Quote: “Spring 2026”")
    assert task_lib.parse_review(review) == ("REVISE", ["Fix it."])
    assert bom_file.read_bytes() == b"\xef\xbb\xbf# Resume\n"  # not T04's output, so untouched
    assert "re-encoded as UTF-8: R-T04.md" in (common.job_dir(job) / "log.md").read_text(encoding="utf-8")


def test_new_job_line_carries_the_manager_role():
    # Manager dry run 2: a bare "New client job" line left a fresh session acting as a dev session.
    line = nudge.new_job_text("acme-swe-20260101")
    assert line.startswith("You are the Career Manager. Read team/PROTOCOL.md and team/roles/manager.md.")
    assert fake_manager.NEW_JOB.search(line).group(1) == "acme-swe-20260101"


def test_normalize_to_utf8_strips_bom_and_keeps_utf8(tmp_path):
    path = tmp_path / "a.md"
    path.write_bytes("﻿café\n".encode("utf-8"))
    assert common.normalize_to_utf8(path) is True and path.read_bytes() == "café\n".encode("utf-8")
    assert common.normalize_to_utf8(path) is False


# ---------------------------------------------------------------- board

def test_board_transition_dedup():
    state = {"jobs": {}}
    assert board.find_transitions(state, "j", {"T01": ("in_progress", "analyst")}) == []
    assert board.find_transitions(state, "j", {"T01": ("done", "analyst")}) == [("T01", "done", "analyst")]
    assert board.find_transitions(state, "j", {"T01": ("done", "analyst")}) == []


def test_board_pings_two_reviewers_finishing_together(job):
    for task_id in ("T01", "T02", "T03"):
        finish_task(job, task_id)
    for task_id in ("T04", "T05"):
        task_lib.create_task(job, task_id)
        task_lib.transition(job, task_id, "start")
    sent: list[str] = []
    state = {"jobs": {}}
    board.tick(state, sender=lambda text: sent.append(text) or True)
    sent.clear()
    task_lib.transition(job, "T04", "done")
    task_lib.transition(job, "T05", "done")
    board.tick(state, sender=lambda text: sent.append(text) or True)
    assert sent == ["[auto] T04 done (hiring_manager)", "[auto] T05 done (code_qa)"]
    board.tick(state, sender=lambda text: sent.append(text) or True)
    assert len(sent) == 2  # no repeats


def test_board_silent_during_dry_run_and_for_cancelled_job(job, sandbox):
    sent: list[str] = []
    sender = lambda text: sent.append(text) or True  # noqa: E731
    state = {"jobs": {}}
    task_lib.create_task(job, "T01")
    board.tick(state, sender=sender)

    (sandbox.path(".herdr") / "dry_run").write_text("", encoding="utf-8")
    task_lib.transition(job, "T01", "start")
    task_lib.transition(job, "T01", "done")
    board.tick(state, sender=sender)
    assert sent == []
    (sandbox.path(".herdr") / "dry_run").unlink()
    board.tick(state, sender=sender)
    assert sent == []  # recorded while silent, never replayed

    task_lib.create_task(job, "T02")
    board.tick(state, sender=sender)
    state_data = common.read_job_state(job)
    state_data["status"] = "cancelled"
    common.write_job_state(job, state_data)
    task_lib.set_status(job, "T02", "cancelled")
    board.tick(state, sender=sender)
    assert sent == []


def test_board_primes_existing_job_silently(job):
    finish_task(job, "T01")
    state = {"jobs": {}}
    board.prime_state(state)
    sent: list[str] = []
    board.tick(state, sender=lambda text: sent.append(text) or True)
    assert sent == []


def test_board_pings_job_first_seen_after_start(job):
    finish_task(job, "T01")  # finished before the board ever looked
    sent: list[str] = []
    board.tick({"jobs": {}}, sender=lambda text: sent.append(text) or True)
    assert sent == ["[auto] T01 done (analyst)"]


# ---------------------------------------------------------------- nudge

class RecordingHerdr:
    def __init__(self, idle: bool = True, confirm: bool = True, menu: bool = False):
        self.calls: list[tuple] = []
        self.idle = idle
        self.confirm = confirm
        self.menu = menu  # imitate Codex 0.17x: /new opens a menu that Enter answers
        self.text = "old screen"

    def wait_status(self, pane_id, status, timeout):
        self.calls.append(("wait_status", pane_id, status))
        return self.idle

    def run(self, pane_id, text):
        self.calls.append(("run", pane_id, text))
        if text in ("/clear", "/new") and self.confirm:
            if self.menu and text == "/new":
                self.text += "\nWhere should the new conversation run?\n> 1. Use current Git worktree"
            else:
                self.text += "\nfresh session"

    def keys(self, pane_id, *names):
        self.calls.append(("keys", pane_id, *names))
        if self.menu and "Where should the new conversation run?" in self.text:
            self.text += "\n> \nfresh session"

    def read(self, pane_id, lines=40):
        self.calls.append(("read", pane_id))
        return self.text

    def screen(self, pane_id):
        self.calls.append(("read", pane_id))
        return self.text


@pytest.fixture
def recording_herdr(monkeypatch, sandbox):
    recorder = RecordingHerdr()
    for name in ("wait_status", "run", "read", "screen", "keys"):
        monkeypatch.setattr(herdr_client, name, getattr(recorder, name))
    common.write_json(herdr_client.panes_file(), {
        "workspace_id": "1", "backend": "local",
        "panes": {role: {"pane_id": f"1-{n}", "kind": "fake", "tool": common.ROLE_TOOLS[role]}
                  for n, role in enumerate(common.ROLES, start=1)},
    })
    monkeypatch.setenv("NUDGE_RESET_TIMEOUT", "1")
    return recorder


def test_nudge_sequence_order(job, recording_herdr):
    task_lib.create_task(job, "T02")
    nudge.dispatch_task("writer", "T02", job)
    calls = [call for call in recording_herdr.calls if call[0] != "read"]
    assert calls == [
        ("wait_status", "1-3", "idle"),
        ("run", "1-3", "/clear"),  # writer is Claude Code
        ("wait_status", "1-3", "idle"),
        ("run", "1-3", f"You are the Application Writer. Read team/PROTOCOL.md and team/roles/writer.md, then do jobs/{job}/tasks/T02-writer.md."),
    ]


def test_nudge_uses_new_for_codex(job, recording_herdr):
    task_lib.create_task(job, "T01")
    nudge.dispatch_task("analyst", "T01", job)
    assert ("run", "1-2", "/new") in recording_herdr.calls


def test_nudge_answers_the_codex_reset_menu(job, recording_herdr):
    recording_herdr.menu = True
    task_lib.create_task(job, "T01")
    nudge.dispatch_task("analyst", "T01", job)
    calls = [call for call in recording_herdr.calls if call[0] in ("run", "keys")]
    assert calls[0] == ("run", "1-2", "/new")
    assert calls[1] == ("keys", "1-2", "enter")  # Enter answers the menu before anything is typed
    assert calls[2][0] == "run" and "tasks/T01-analyst.md" in calls[2][2]
    assert len(calls) == 3


def test_nudge_timeout_blocks_task(job, recording_herdr):
    recording_herdr.idle = False
    task_lib.create_task(job, "T01")
    with pytest.raises(nudge.NudgeError):
        nudge.dispatch_task("analyst", "T01", job)
    assert task_lib.load_task(job, "T01").status == "blocked"
    assert not [call for call in recording_herdr.calls if call[0] == "run"]


def test_nudge_unconfirmed_reset_blocks_task(job, recording_herdr):
    recording_herdr.confirm = False
    task_lib.create_task(job, "T01")
    with pytest.raises(nudge.NudgeError, match="reset was not confirmed"):
        nudge.dispatch_task("analyst", "T01", job)
    assert task_lib.load_task(job, "T01").status == "blocked"
    sent = [call[2] for call in recording_herdr.calls if call[0] == "run"]
    assert sent == ["/new"]  # the task line is never sent after a failed reset


def test_nudge_refuses_wrong_role(job, recording_herdr):
    task_lib.create_task(job, "T01")
    with pytest.raises(nudge.NudgeError):
        nudge.dispatch_task("writer", "T01", job)


# ---------------------------------------------------------------- fake-pane status fallback

def test_fake_pane_status_reads_status_file(sandbox, monkeypatch):
    common.write_json(herdr_client.panes_file(), {
        "workspace_id": "9", "backend": "local",
        "panes": {"writer": {"pane_id": "9-1", "kind": "fake", "tool": "claude"},
                  "code_qa": {"pane_id": "9-2", "kind": "real", "tool": "claude"}},
    })
    monkeypatch.setattr(herdr_client.LocalBackend, "is_alive", lambda self, pane_id: True)
    herdr_client.write_fake_status("writer", "working")
    assert herdr_client.pane_status("9-1") == "working"
    herdr_client.write_fake_status("writer", "idle")
    assert herdr_client.wait_status("9-1", "idle", timeout=1)
    assert herdr_client.pane_status("9-2") == "unknown"  # real panes never read status files


def test_pane_command_forms():
    assert herdr_client.pane_command(["python", "a b.py"], backend="local") == "exec python 'a b.py'"
    if herdr_client.os.name == "nt":
        assert herdr_client.pane_command(["C:\\py\\python.exe", "x"], backend="herdr") == "& 'C:/py/python.exe' 'x'; exit $LASTEXITCODE"


# ---------------------------------------------------------------- citations

FACT_BANK = "# Fact bank\n\nF01  One.\n     source: \"One\"\nF02  Two.\n     source: added by you\n"


def make_outputs(tmp_path: Path, files: dict[str, str]) -> Path:
    (tmp_path / "profile").mkdir()
    (tmp_path / "profile" / "fact_bank.md").write_text(FACT_BANK, encoding="utf-8")
    folder = tmp_path / "outputs" / "writer"
    folder.mkdir(parents=True)
    for name, text in files.items():
        (folder / name).write_text(text, encoding="utf-8")
    return folder


GOOD = {
    "resume.md": "# Jordan\n\njordan@example.com\n\n## Experience\n- Built a service [F01]\n* Wrote tests [F01][F02]\n",
    "cover_letter.md": "Dear Hiring Manager,\n\nI built a service [F01]. I also wrote tests. [F02]\n\nI like it here [F02].\n\nSincerely,\nJordan\n",
    "outreach.md": "## LinkedIn note\n\nHi Sam, I build services [F01]. Happy to connect [F02].\n\n## Follow-up\n\nHi Sam,\n\nThanks for connecting; I test code [F02].\n\nBest,\nJordan\n",
    "star_answers.md": "## Q1. A hard problem?\n\n**Situation:** A job was slow [F01].\n**Task:** I owned it [F02].\n**Action:** I fixed it [F01].\n**Result:** It got fast [F01].\n",
}


def test_citations_good(tmp_path):
    folder = make_outputs(tmp_path, GOOD)
    report = check_citations.check(folder, check_citations.fact_ids(tmp_path / "profile" / "fact_bank.md"))
    assert report["ok"], report
    assert report["units"] == 2 + 3 + 3 + 4


def test_citations_bad(tmp_path):
    bad = dict(GOOD)
    bad["resume.md"] = "## Experience\n- Built a service\n- Led 40 engineers [F09]\n"
    bad["cover_letter.md"] = "Dear Hiring Manager,\n\nI built a service [F01]. I am the best engineer alive.\n\nSincerely,\nJordan\n"
    folder = make_outputs(tmp_path, bad)
    report = check_citations.check(folder, {"F01", "F02"})
    assert not report["ok"]
    missing = {(item["file"], item["text"]) for item in report["missing"]}
    assert ("resume.md", "Built a service") in missing
    assert ("cover_letter.md", "I am the best engineer alive.") in missing
    assert report["unknown"][0]["ids"] == ["F09"]


def test_resume_role_heading_is_a_claim_unit(tmp_path):
    resume = tmp_path / "resume.md"
    resume.write_text("# Jordan\n\n## Experience\n### Data Intern, Acme | 2025 [F01]\n- Built a service [F01]\n"
                      "### Senior Engineer, Acme | 2019\n## Skills\n", encoding="utf-8")
    units = check_citations.claim_units(resume)
    assert [unit.text for unit in units] == ["Data Intern, Acme | 2025 [F01]", "Built a service [F01]", "Senior Engineer, Acme | 2019"]
    assert units[2].citations == []


def test_citations_cli_exit_codes(tmp_path, sandbox):
    folder = make_outputs(tmp_path, GOOD)
    assert sandbox.run("scripts/check_citations.py", str(folder)).returncode == 0
    (folder / "resume.md").write_text("- Uncited bullet\n", encoding="utf-8")
    result = sandbox.run("scripts/check_citations.py", str(folder))
    assert result.returncode == 1 and "NO CITATION" in result.stdout


def test_strip_citations():
    text = "- Built a service [F01][F02]\nI did it [F01]. Then more. [F02]\n"
    assert strip_citations.strip_text(text) == "- Built a service\nI did it. Then more.\n"


# ---------------------------------------------------------------- fake manager decision table

def test_manager_decisions_full_path(job):
    assert fake_manager.next_actions(job) == [("dispatch", "T01")]
    task_lib.create_task(job, "T01")
    assert fake_manager.next_actions(job) == []
    finish_task(job, "T01")
    assert fake_manager.next_actions(job) == [("dispatch", "T02"), ("dispatch", "T03")]

    finish_task(job, "T02")
    task_lib.create_task(job, "T03")
    assert fake_manager.next_actions(job) == [("dispatch", "T04")]
    finish_task(job, "T04")
    write_review(job, "T04", "REVISE")
    finish_task(job, "T03")
    assert fake_manager.next_actions(job) == [("dispatch", "T02r2"), ("dispatch", "T05")]

    finish_task(job, "T05")
    write_review(job, "T05", "PASS", issues=0)
    finish_task(job, "T02r2")
    assert fake_manager.next_actions(job) == [("dispatch", "T04r2")]
    finish_task(job, "T04r2")
    write_review(job, "T04r2", "PASS", issues=0)
    assert fake_manager.next_actions(job) == [("finish", job)]


def test_manager_applies_two_revision_cap(job):
    finish_task(job, "T01")
    finish_task(job, "T03")
    finish_task(job, "T05")
    write_review(job, "T05", "PASS", issues=0)
    for round_number in (1, 2, 3):
        author = task_lib.task_id_for("T02", round_number)
        review = task_lib.task_id_for("T04", round_number)
        finish_task(job, author)
        finish_task(job, review)
        write_review(job, review, "REVISE")
    assert fake_manager.next_actions(job) == [("finish", job)]  # no T02r4


def test_manager_closes_track_on_blocked_task(job):
    finish_task(job, "T01")
    task_lib.create_task(job, "T02")
    task_lib.transition(job, "T02", "block")
    finish_task(job, "T03")
    assert fake_manager.next_actions(job) == [("dispatch", "T05")]  # the code track goes on
    finish_task(job, "T05")
    write_review(job, "T05", "PASS", issues=0)
    assert fake_manager.next_actions(job) == [("finish", job)]  # no human needed


def test_manager_finishes_when_t01_is_blocked(job):
    task_lib.create_task(job, "T01")
    task_lib.transition(job, "T01", "block")
    assert fake_manager.next_actions(job) == [("finish", job)]


def test_block_reason_is_kept_and_cleared_on_restart(job):
    task_lib.create_task(job, "T01")
    task_lib.transition(job, "T01", "block", "command refused")
    assert task_lib.load_task(job, "T01").meta["stop_reason"] == "command refused"
    task_lib.transition(job, "T01", "start")
    assert "stop_reason" not in task_lib.load_task(job, "T01").meta


def test_finish_job_lists_blocked_task_as_known_issue(job, sandbox):
    finish_task(job, "T01")
    task_lib.create_task(job, "T02")
    task_lib.transition(job, "T02", "block", "fact bank lacks the posting's must-have")
    finish_task(job, "T03")
    finish_task(job, "T05")
    write_review(job, "T05", "PASS", issues=0)
    sandbox.run("scripts/finish_job.py", job, check=True)
    summary = (common.job_dir(job) / "summary.md").read_text(encoding="utf-8")
    assert "Writing: no verdict after 0 round(s) (closed early by a stopped task" in summary
    assert "- Writing: T02 (writer) blocked: fact bank lacks the posting's must-have" in summary


def test_manager_ignores_cancelled_job(job, sandbox):
    sandbox.run("scripts/cancel_job.py", check=True)
    assert fake_manager.next_actions(job) == []


def test_cancel_marks_open_tasks(job, sandbox):
    finish_task(job, "T01")
    task_lib.create_task(job, "T02")
    task_lib.create_task(job, "T03")
    task_lib.transition(job, "T03", "start")
    sandbox.run("scripts/cancel_job.py", check=True)
    statuses = {task.task_id: task.status for task in task_lib.load_tasks(job)}
    assert statuses == {"T01": "done", "T02": "cancelled", "T03": "cancelled"}


def test_finish_job_assembles(job, sandbox):
    import fake_agent

    job_path = common.job_dir(job)
    ids = fake_agent.fact_ids_for(job_path)
    fake_agent.writer_outputs(job_path, ids, common.MODE_COUNTS["full"], 1)
    fake_agent.coach_outputs(job_path, common.MODE_COUNTS["full"], 1)
    assert check_citations.check(job_path / "outputs/writer", set(ids))["ok"]
    sandbox.run("scripts/finish_job.py", job, check=True)
    final = job_path / "final"
    for name in ("resume.md", "resume.docx", "cover_letter.docx", "prep/tests/test_p01.py"):
        assert (final / name).exists(), name
    assert "[F" not in (final / "resume.md").read_text(encoding="utf-8")
    assert json.loads((job_path / "job.json").read_text(encoding="utf-8"))["status"] == "done"
    assert not sandbox.path("jobs/ACTIVE").exists()
    assert "GAP" in (job_path / "summary.md").read_text(encoding="utf-8")


def test_nudge_refuses_started_task_without_blocking_it(job, recording_herdr):
    task_lib.create_task(job, "T01")
    task_lib.transition(job, "T01", "start")
    with pytest.raises(nudge.NudgeError, match="only todo"):
        nudge.dispatch_task("analyst", "T01", job)
    assert task_lib.load_task(job, "T01").status == "in_progress"
    assert recording_herdr.calls == []


def test_no_new_tasks_for_cancelled_job(job, sandbox):
    sandbox.run("scripts/cancel_job.py", check=True)
    with pytest.raises(task_lib.TaskError, match="cancelled"):
        task_lib.create_task(job, "T01")


# ---------------------------------------------------------------- hc backend (Herdr desktop app), no Herdr needed

def test_hc_shell_sets_env_and_folder_before_the_first_prompt(tmp_path):
    argv = herdr_client.HcBackend.shell_argv(tmp_path / "it's here", {"REPO_ROOT": "C:/x/o'brien", "PATH": "a;b"})
    assert argv[:5] == ["powershell.exe", "-NoLogo", "-NoProfile", "-NoExit", "-Command"]
    script = argv[5]
    assert "$env:REPO_ROOT = 'C:/x/o''brien'" in script and "$env:PATH = 'a;b'" in script
    assert script.endswith("Set-Location -LiteralPath '" + str(tmp_path / "it''s here") + "'")


def test_hc_status_parsing():
    status_of = herdr_client.HcBackend._status_of
    assert status_of({"status": {"app": "claude-code", "state": "idle"}}) == "idle"
    assert status_of({"status": "Working"}) == "working"
    assert status_of({"status": None}) == "unknown"
    assert status_of({}) == "unknown"


def test_backend_choice_honors_env(monkeypatch):
    for name in ("hc", "herdr", "local"):
        monkeypatch.setenv("HERDR_BACKEND", name)
        assert herdr_client.backend_name() == name
        assert type(herdr_client.backend_for(name)).__name__ == {"hc": "HcBackend", "herdr": "HerdrCliBackend", "local": "LocalBackend"}[name]
    monkeypatch.setenv("HC_BIN", "C:/definitely/missing/hc.exe")
    assert herdr_client.hc_bin() is None


def test_hc_presses_enter_when_a_typed_line_is_not_submitted(monkeypatch):
    backend = herdr_client.HcBackend()
    backend.SUBMIT_SECONDS = 0.5
    calls = []
    state = {"status": {"app": "codex", "state": "idle"}, "turn": 0}

    def fake_hc(*args, **kwargs):
        calls.append(args[:2])
        if args[0] == "keys":  # Enter submits the line that sat in the input box
            state["status"] = {"app": "codex", "state": "working"}

    monkeypatch.setattr(backend, "_hc", fake_hc)
    monkeypatch.setattr(backend, "_get", lambda pane_id: dict(state))
    backend.run("t1", "You are the Job Analyst. Do the task.")
    assert calls == [("send", "t1"), ("keys", "t1")]

    calls.clear()
    backend.run("t1", "/new")  # slash commands start no turn: never re-pressed
    assert calls == [("send", "t1")]


def test_hc_reports_a_line_that_never_starts(monkeypatch):
    backend = herdr_client.HcBackend()
    backend.SUBMIT_SECONDS = 0.3
    monkeypatch.setattr(backend, "_hc", lambda *args, **kwargs: None)
    monkeypatch.setattr(backend, "_get", lambda pane_id: {"status": {"app": "codex", "state": "done"}, "turn": 3})
    with pytest.raises(herdr_client.HerdrError, match="never started"):
        backend.run("t1", "Do the task.")
