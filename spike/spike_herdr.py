"""Phase 0 feasibility spike: prove Herdr can drive Claude Code, Codex and plain scripts.  [stateful]

  .venv/Scripts/python spike/spike_herdr.py [--skip-agents]

Runs checks 1-9 from docs/agent-plans/phase-0.md in a scratch workspace labelled `spike` (with the
installed Herdr: the desktop app's `hc` backend, else the older `herdr` CLI) and
writes spike/RESULTS.md (PASS/FAIL, evidence, and the fallback for each failure). It calls
real agents, so run it once. --skip-agents runs only the checks that need no Claude/Codex.
All Herdr calls go through scripts/herdr_client.py.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

import common  # noqa: E402
import herdr_client  # noqa: E402

# The real Herdr that is installed: the desktop app (hc) if present, else the older herdr CLI.
if os.environ.get("HERDR_BACKEND", "").lower() not in ("hc", "herdr"):
    os.environ["HERDR_BACKEND"] = "hc" if herdr_client.hc_bin() and herdr_client.herdr_app_bin() else "herdr"
BACKEND = os.environ["HERDR_BACKEND"]

FALLBACKS = {
    1: "Build the R1 worker_loop.py fallback in Phase 2 (claude -p per task).",
    2: "Build the R1 worker_loop.py fallback in Phase 2 (codex exec per task).",
    3: "Relaunch the team per job instead of /clear and /new.",
    4: "Read status with `herdr agent list` instead; adjust herdr_client._status_of.",
    5: "Agents can't run scripts in the Codex sandbox: loosen config/codex-worker.toml sandbox_mode.",
    6: "Close panes one by one with `herdr pane close`.",
    7: "Next.js routes call a Python wrapper (team_status.py) instead of herdr directly.",
    8: "Phase 6 uses the OpenAI API only for the baseline and the judge.",
    9: "Fake agents use the .herdr/status/<role> fallback (already built).",
}


class Spike:
    def __init__(self, skip_agents: bool):
        self.skip_agents = skip_agents
        self.results: dict[int, tuple[str, str, str]] = {}
        self.workspace_id: str | None = None
        self.panes: dict[str, str] = {}
        (REPO / "tmp").mkdir(exist_ok=True)

    def record(self, number: int, title: str, passed: bool | None, evidence: str) -> None:
        status = "PASS" if passed else "SKIP" if passed is None else "FAIL"
        self.results[number] = (status, title, evidence.strip()[:1500])
        print(f"check {number}: {status}  {title}")

    def wait_file(self, path: Path, timeout: float) -> bool:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if path.exists():
                return True
            time.sleep(1)
        return False

    def blocked_hint(self, pane_id: str) -> str:
        screen = herdr_client.read(pane_id, 30)
        if "trust" in screen.lower():
            return "\nPane is asking to trust the folder: answer it once by hand, then rerun the spike."
        return ""

    def start_agents(self) -> None:
        env = {"PATH": str(Path(common.python_bin()).parent) + os.pathsep + os.environ.get("PATH", "")}
        self.workspace_id, root_pane = herdr_client.create_workspace("spike", REPO, env)
        self.panes["claude"] = root_pane
        self.panes["codex"] = herdr_client.split(root_pane, "right", REPO, env)
        self.panes["plain"] = herdr_client.split(root_pane, "down", REPO, env)
        model = os.environ.get("CLAUDE_MODEL")
        claude_argv = ["claude", "--permission-mode", "acceptEdits"] + (["--model", model] if model else [])
        herdr_client.run(self.panes["claude"], " ".join(claude_argv))
        herdr_client.run(self.panes["codex"], "codex --profile offer-ready-worker")
        time.sleep(15)

    def check_write(self, number: int, tool: str) -> None:
        target = REPO / "tmp" / f"spike_{tool}.txt"
        target.unlink(missing_ok=True)
        herdr_client.run(self.panes[tool], f"Create the file tmp/spike_{tool}.txt containing the word ok. Do nothing else.")
        ok = self.wait_file(target, 180)
        evidence = (f"{target.name}: {target.read_text(encoding='utf-8')!r}" if ok else "file not created") + self.blocked_hint(self.panes[tool])
        self.record(number, f"`herdr pane run` makes {tool} create a file", ok, evidence)

    def check_reset(self) -> None:
        evidence = []
        passed = True
        for tool, reset in (("claude", "/clear"), ("codex", "/new")):
            pane = self.panes[tool]
            herdr_client.wait_status(pane, "idle", 120)
            herdr_client.run(pane, reset)
            idle = herdr_client.wait_status(pane, "idle", 30)
            herdr_client.run(pane, "What file did you create earlier in this session? Answer in one short line.")
            herdr_client.wait_status(pane, "idle", 120)
            screen = herdr_client.read(pane, 15)
            forgot = f"spike_{tool}.txt" not in screen.split(reset)[-1]
            passed = passed and idle and forgot
            evidence.append(f"{tool}: idle after {reset}={idle}; forgot the file={forgot}\n{screen[-400:]}")
        self.record(3, "/clear and /new reset context; idle wait returns", passed, "\n\n".join(evidence))

    def check_list(self) -> None:
        panes = herdr_client.list_panes()
        ours = [pane for pane in panes if pane["pane_id"] in self.panes.values()]
        ok = len(ours) == len(self.panes) and all(pane["status"] != "unknown" for pane in ours if pane["pane_id"] != self.panes["plain"])
        self.record(4, "`herdr pane list` gives pane IDs and agent status", ok, json.dumps(ours, indent=1))

    def check_sandbox(self) -> None:
        target = REPO / "tmp" / "spike_sandbox.txt"
        target.unlink(missing_ok=True)
        python = Path(common.python_bin()).relative_to(REPO).as_posix()
        herdr_client.run(self.panes["codex"], f"Run this exact command: {python} -c \"open('tmp/spike_sandbox.txt','w').write('ok')\"")
        ok = self.wait_file(target, 120)
        self.record(5, "Codex sandbox can run the venv Python", ok, ("created" if ok else "not created") + self.blocked_hint(self.panes["codex"]))

    def check_node(self) -> None:
        node = shutil.which("node")
        script = REPO / "spike" / "node_herdr_check.mjs"
        if not node:
            self.record(7, "Node execFile reaches Herdr", False, "node not found")
            return
        program = [herdr_client.hc_bin(), "ls", "--json"] if BACKEND == "hc" else ["herdr", "pane", "list"]
        result = subprocess.run([node, str(script), *program], capture_output=True, text=True, timeout=60)
        self.record(7, "Node execFile reaches Herdr", result.returncode == 0, result.stdout + result.stderr)

    def check_flags(self) -> None:
        evidence = []
        ok = True
        claude = shutil.which("claude")
        if claude:
            command = [claude, "-p", "Reply with the single word pong.", "--tools", ""]
            if os.environ.get("CLAUDE_MODEL"):
                command += ["--model", os.environ["CLAUDE_MODEL"]]
            result = subprocess.run(command, capture_output=True, text=True, timeout=180, cwd=Path(os.environ.get("TEMP", "/tmp")))
            ok = ok and "pong" in result.stdout.lower()
            evidence.append(f"claude {' '.join(command[1:])}\n-> rc {result.returncode}: {result.stdout.strip()[:200]} {result.stderr.strip()[:200]}")
        codex = shutil.which("codex")
        if codex:
            result = subprocess.run([codex, "exec", "--profile", "offer-ready-worker", "Reply with the single word pong."],
                                    capture_output=True, text=True, timeout=300)
            ok = ok and "pong" in result.stdout.lower()
            evidence.append(f"codex exec -> rc {result.returncode}: {result.stdout.strip()[-200:]}")
        self.record(8, "claude print mode / no tools / model pin; codex exec", ok and bool(claude and codex), "\n".join(evidence) or "claude/codex missing")

    def check_plain_process(self) -> None:
        pane = self.panes.get("plain")
        if not pane:
            env = {}
            self.workspace_id, pane = herdr_client.create_workspace("spike", REPO, env)
            self.panes["plain"] = pane
        herdr_client.run(pane, herdr_client.pane_command([common.python_bin(), "-c", "import sys; [print('got', l.strip(), flush=True) for l in sys.stdin]"], BACKEND))
        time.sleep(3)
        listed = [p for p in herdr_client.list_panes() if p["pane_id"] == pane]
        waited = herdr_client.wait_status(pane, "idle", 5)
        status = listed[0]["status"] if listed else "missing"
        self.record(9, "What Herdr reports for a plain Python process", True,
                    f"pane list status: {status}; agent wait idle returned: {waited}. "
                    + ("Herdr gives no idle/working state: Phase 2 uses the status-file fallback (already built)."
                       if status in ("unknown", "missing") or not waited else "Herdr reports a state; the fallback is still used for fake panes."))

    def close(self) -> None:
        if self.workspace_id:
            herdr_client.close_workspace(self.workspace_id)
            remaining = [p for p in herdr_client.list_panes() if p.get("workspace_id") == self.workspace_id]
            self.record(6, "`herdr workspace close <id>` closes the spike workspace", not remaining,
                        f"herdr workspace close {self.workspace_id}; panes left: {len(remaining)}")

    def write_results(self) -> None:
        lines = ["# Phase 0 spike results", "", f"Run {common.now_iso()} on {sys.platform}, Herdr backend `{BACKEND}`.", ""]
        for number in sorted(self.results):
            status, title, evidence = self.results[number]
            lines += [f"## Check {number}: {status} - {title}", "", "```", evidence, "```", ""]
            if status == "FAIL":
                lines += [f"**Fallback:** {FALLBACKS[number]}", ""]
        lines += ["## Browser check", "", "Not yet recorded: run a local server and open http://localhost:3000.", ""]
        (REPO / "spike" / "RESULTS.md").write_text("\n".join(lines), encoding="utf-8")
        print("wrote spike/RESULTS.md")

    def run(self) -> int:
        if not herdr_client.herdr_available():
            print("error: herdr is not installed; see docs/DEVIATIONS.md D-2", file=sys.stderr)
            return 1
        common.load_env()
        try:
            if self.skip_agents:
                for number in (1, 2, 3, 4, 5, 8):
                    self.record(number, "needs real agents", None, "skipped with --skip-agents")
            else:
                self.start_agents()
                self.check_write(1, "claude")
                self.check_write(2, "codex")
                self.check_reset()
                self.check_list()
                self.check_sandbox()
            self.check_plain_process()
            self.check_node()
            if not self.skip_agents:
                self.check_flags()
        finally:
            self.close()
            self.write_results()
        return 0 if all(status != "FAIL" for status, _, _ in self.results.values()) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Phase 0 Herdr feasibility spike (calls real agents; run once).")
    parser.add_argument("--skip-agents", action="store_true", help="only checks that need no Claude/Codex")
    args = parser.parse_args(argv)
    return Spike(args.skip_agents).run()


if __name__ == "__main__":
    sys.exit(main())
