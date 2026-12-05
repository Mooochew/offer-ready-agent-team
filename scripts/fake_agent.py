"""A fake team agent: reads lines from stdin like a TUI and follows the protocol with stub outputs.

  fake_agent.py --role <role> [--always-pass | --always-revise] [--delay SECONDS]

- "/clear" or "/new": prints "fresh session" and forgets everything.
- A dispatch line naming jobs/<slug>/tasks/<ID>-<role>.md: runs task.py start, writes stub
  outputs that satisfy the contract (counts from request.md, [F##] citations with real IDs
  from the job's fact bank, pytest files that pass), then runs task.py done.
- Reviewers return REVISE with two numbered issues in round 1 and PASS after that.
- FAKE_AGENT_RESET_MENU=1: "/new" first shows Codex's "Where should the new conversation run?"
  menu; an empty line (Enter) picks the current folder, any other line is swallowed by the menu.
Writes .herdr/status/<role> (idle | working) for the fake-pane status fallback.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import common  # noqa: E402
import herdr_client  # noqa: E402

DISPATCH = re.compile(r"jobs/([a-z0-9-]+)/tasks/(T0[1-5](?:r[2-9])?)-([a-z_]+)\.md")
FACT_ID = re.compile(r"^(F\d{2,})\s", re.MULTILINE)


def say(text: str) -> None:
    print(text, flush=True)


def run_task_cli(slug: str, *args: str) -> None:
    result = common.run_script("task.py", "--job", slug, *args)
    if result.returncode != 0:
        raise RuntimeError(f"task.py {' '.join(args)} failed: {result.stderr.strip()}")


def fact_ids_for(job: Path) -> list[str]:
    ids = FACT_ID.findall((job / "profile" / "fact_bank.md").read_text(encoding="utf-8"))
    if not ids:
        raise RuntimeError("the job's fact bank has no fact IDs")
    return ids


def cite(ids: list[str], index: int) -> str:
    return f"[{ids[index % len(ids)]}]"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


# ---------------------------------------------------------------- stub outputs per role

def analyst_outputs(job: Path, ids: list[str]) -> None:
    header = "| # | Requirement (posting's words) | Evidence | Note |\n| --- | --- | --- | --- |\n"
    must = "\n".join(f"| M{n} | Requirement {n} from the posting | {cite(ids, n + 4)} | stub |" for n in range(1, 5))
    keywords = ", ".join(f"keyword {n}" for n in range(1, 16))
    topics = "\n".join(f"| T{n} | Python topic {n} | \"posting phrase {n}\" | {cite(ids, n + 4)} |" for n in range(1, 5))
    write(
        job / "outputs/analyst/requirements_map.md",
        "# Requirements map: stub\n\n## Must-haves\n" + header + must + "\n| M5 | Requirement 5 from the posting | GAP | no fact |\n\n"
        "## Nice-to-haves\n" + header + f"| N1 | Bonus skill | {cite(ids, 5)} | stub |\n\n"
        f"## Keywords\n{keywords}\n\n"
        "## Interview topics\n| # | Topic | Why (posting's words) | Evidence |\n| --- | --- | --- | --- |\n" + topics + "\n\n"
        f"## Strongest matches\n- Fact {cite(ids, 5)}\n",
    )
    write(job / "outputs/analyst/changelog.md", "# Changelog\n\n- GAP: Requirement 5 from the posting (must-have with no fact)\n")


def writer_outputs(job: Path, ids: list[str], counts: dict, round_number: int) -> None:
    folder = job / "outputs/writer"
    bullets = "\n".join(f"- Delivered the work recorded in the fact bank {cite(ids, n)}" for n in range(5, 11))
    role_heading = f"### Software Engineering Intern, Example Employer | 2026 {cite(ids, 4)}"
    write(folder / "resume.md",
          f"# Candidate Name\n\ncandidate@example.com\n\n## Experience\n{role_heading}\n{bullets}\n\n## Skills\n- Python and SQL {cite(ids, 13)}\n")
    write(
        folder / "cover_letter.md",
        "Dear Hiring Manager,\n\n"
        f"I am applying for this role because my experience matches it {cite(ids, 5)}. "
        f"I built services like the ones the team runs {cite(ids, 6)}.\n\n"
        f"I also improved test coverage on a production codebase {cite(ids, 7)}.\n\n"
        "Sincerely,\nCandidate Name\n",
    )
    if counts.get("outreach"):
        write(
            folder / "outreach.md",
            f"## LinkedIn note\n\nHi Sam, I build Python data services {cite(ids, 5)}. I would love to connect about the role {cite(ids, 6)}.\n\n"
            f"## Follow-up\n\nHi Sam,\n\nThank you for connecting; my testing work fits your team {cite(ids, 7)}. I recently cut a batch job's runtime by more than half {cite(ids, 6)}.\n\nBest,\nCandidate\n",
        )
    if counts.get("star_answers"):
        answers = []
        for number in range(1, counts["star_answers"] + 1):
            answers.append(
                f"## Q{number}. Tell me about a time you solved a hard problem.\n\n"
                f"**Situation:** A job ran too slowly {cite(ids, number + 4)}.\n"
                f"**Task:** I owned the fix {cite(ids, number + 5)}.\n"
                f"**Action:** I rewrote the slow part {cite(ids, number + 6)}.\n"
                f"**Result:** It ran faster {cite(ids, number + 4)}.\n"
            )
        write(folder / "star_answers.md", "\n".join(answers))
    changelog = folder / "changelog.md"
    previous = changelog.read_text(encoding="utf-8") if changelog.exists() else "# Changelog\n\n"
    if round_number == 1:
        entry = "- round 1: first draft. GAP: Requirement 5 from the posting has no supporting fact.\n"
    else:
        entry = f"- round {round_number}, issue 1: fixed.\n- round {round_number}, issue 2: fixed.\n"
    write(changelog, previous + entry)


def coach_outputs(job: Path, counts: dict, round_number: int) -> None:
    folder = job / "outputs/coach"
    for number in range(1, counts.get("problems", 4) + 1):
        name = f"p{number:02d}"
        write(folder / "problems" / f"{name}.md", f"# Problem {number}: double the values\n\nReturn a list with every value doubled.\n")
        write(folder / "solutions" / f"{name}.py", "def solve(values):\n    return [value * 2 for value in values]\n")
        write(
            folder / "tests" / f"test_{name}.py",
            "import sys\nfrom pathlib import Path\n\n"
            "sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'solutions'))\n\n"
            f"from {name} import solve\n\n\n"
            "def test_basic():\n    assert solve([1, 2]) == [2, 4]\n\n\n"
            "def test_empty():\n    assert solve([]) == []\n",
        )
    if counts.get("questions"):
        write(folder / "questions.md", "# Questions to ask\n\n" + "\n".join(f"{n}. Question {n}?" for n in range(1, counts["questions"] + 1)) + "\n")
    if counts.get("cheat_sheet"):
        write(folder / "cheat_sheet.md", "# Cheat sheet\n\n- Python list comprehensions\n- SQL indexes\n")
    changelog = folder / "changelog.md"
    previous = changelog.read_text(encoding="utf-8") if changelog.exists() else "# Changelog\n\n"
    write(changelog, previous + (f"- round {round_number}: " + ("first version.\n" if round_number == 1 else "fixed issues 1 and 2.\n")))


def review_output(job: Path, task_id: str, round_number: int, mode: str, is_code_review: bool) -> None:
    if mode == "pass":
        verdict = "PASS"
    elif mode == "revise":
        verdict = "REVISE"
    else:
        verdict = "REVISE" if round_number == 1 else "PASS"
    subject = "prep pack" if is_code_review else "application materials"
    lines = [f"# Review {task_id} (round {round_number}) of the {subject}", "", "Fake review.", "", f"verdict: {verdict}"]
    if verdict == "REVISE":
        lines += [
            "1. Location: first file, line 1. Problem: stub issue one. Required fix: make it specific.",
            "2. Location: first file, line 2. Problem: stub issue two. Required fix: tighten the wording.",
        ]
    write(job / "reviews" / f"R-{task_id}.md", "\n".join(lines) + "\n")
    if is_code_review:
        write(job / "reviews" / "qa_tests" / f"test_qa_{task_id.lower()}.py", "def test_placeholder():\n    assert True\n")


# ---------------------------------------------------------------- agent loop

class FakeAgent:
    def __init__(self, role: str, review_mode: str, delay: float):
        self.role = role
        self.review_mode = review_mode
        self.delay = delay
        self.tasks_done_this_session = 0
        self.menu_open = False
        self.reset_menu = os.environ.get("FAKE_AGENT_RESET_MENU") == "1"

    def set_status(self, status: str) -> None:
        herdr_client.write_fake_status(self.role, status)

    def handle_task(self, slug: str, task_id: str) -> None:
        import task as task_lib

        job = common.job_dir(slug)
        task = task_lib.load_task(slug, task_id)
        counts = common.read_request(slug).get("counts", common.MODE_COUNTS["full"])
        run_task_cli(slug, "start", task_id)
        time.sleep(self.delay)
        if os.environ.get("FAKE_AGENT_SKIP_OUTPUTS") == "1":  # simulates an agent that writes nothing
            run_task_cli(slug, "done", task_id)
            return

        if self.role == "analyst":
            analyst_outputs(job, fact_ids_for(job))
        elif self.role == "writer":
            writer_outputs(job, fact_ids_for(job), counts, task.round)
        elif self.role == "coach":
            coach_outputs(job, counts, task.round)
        elif self.role in ("hiring_manager", "code_qa"):
            review_output(job, task_id, task.round, self.review_mode, self.role == "code_qa")
        else:
            raise RuntimeError(f"fake_agent has no behavior for role {self.role}")

        run_task_cli(slug, "done", task_id)

    def handle_line(self, line: str) -> None:
        text = line.strip()
        if self.menu_open:
            self.menu_open = False
            if text:
                say(f"(fake {self.role}) the /new menu swallowed the line: moved to a new worktree")
                return
            self.tasks_done_this_session = 0
            say("fresh session")
            return
        if not text:
            return
        if text == "/new" and self.reset_menu:
            self.menu_open = True
            say("Where should the new conversation run?\n> 1. Use current Git worktree\n  2. Create new Git worktree")
            return
        if text in ("/clear", "/new"):
            self.tasks_done_this_session = 0
            say("fresh session")
            return
        match = DISPATCH.search(text.replace("\\", "/"))
        if not match:
            say(f"(fake {self.role}) no task in that line; ignoring")
            return
        slug, task_id, role = match.groups()
        if role != self.role:
            say(f"(fake {self.role}) {task_id} is for {role}; ignoring")
            return

        self.set_status("working")
        say(f"(fake {self.role}) working on {task_id}")
        try:
            self.handle_task(slug, task_id)
            self.tasks_done_this_session += 1
            say(f"(fake {self.role}) {task_id} done")
        except Exception as error:  # a fake agent reports failure the way a real one would
            say(f"(fake {self.role}) failed: {error}")
            common.run_script("task.py", "--job", slug, "block", task_id, "--reason", f"fake agent error: {error}")
        finally:
            self.set_status("idle")

    def serve(self) -> int:
        self.set_status("idle")
        say(f"(fake {self.role}) ready")
        while True:
            line = sys.stdin.readline()
            if not line:
                return 0
            self.handle_line(line)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fake team agent for no-cost runs.")
    parser.add_argument("--role", required=True, choices=common.WORKER_ROLES)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--always-pass", action="store_true", help="reviewers always PASS")
    group.add_argument("--always-revise", action="store_true", help="reviewers always REVISE")
    parser.add_argument("--delay", type=float, default=float(os.environ.get("FAKE_AGENT_DELAY", "0.5")),
                        help="seconds of pretend work per task")
    args = parser.parse_args(argv)

    review_mode = "pass" if args.always_pass else "revise" if args.always_revise else "default"
    return FakeAgent(args.role, review_mode, args.delay).serve()


if __name__ == "__main__":
    sys.exit(main())
