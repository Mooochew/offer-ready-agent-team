"""Launch the team: one workspace, six agent panes and a status-board pane.

  launch.py                     every agent real (3 Claude Code + 3 Codex)
  launch.py --fake              every agent fake (no model calls)
  launch.py --real writer,coach those roles real, the rest fake
  launch.py --close             close the workspace and forget .herdr/panes.json

Layout (PLAN.md "Herdr workspace and launch"):
  manager | analyst  | hiring_manager
          | writer   |
  board   | coach    | code_qa

Refuses if the panes in .herdr/panes.json are still alive. Each pane gets REPO_ROOT and the
venv first on PATH, and starts its program so the pane closes if the program dies.
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import common  # noqa: E402
import herdr_client  # noqa: E402

WORKSPACE_LABEL = "offer-ready"

# (new pane, pane to split, direction), in order. The manager is the workspace's root pane.
LAYOUT = [
    ("analyst", "manager", "right"),
    ("hiring_manager", "analyst", "right"),
    ("board", "manager", "down"),
    ("writer", "analyst", "down"),
    ("coach", "writer", "down"),
    ("code_qa", "hiring_manager", "down"),
]


def pane_env() -> dict:
    venv_bin = Path(common.python_bin()).parent
    env = {
        "REPO_ROOT": str(common.repo_root()),
        "PATH": str(venv_bin) + os.pathsep + os.environ.get("PATH", ""),
        "PYTHONUNBUFFERED": "1",
        "PYTHONIOENCODING": "utf-8",
    }
    for key in ("OFFER_READY_FAKE_MODELS", "HERDR_BACKEND", "FAKE_AGENT_DELAY", "FAKE_AGENT_RESET_MENU", "NUDGE_IDLE_TIMEOUT", "NUDGE_RESET_TIMEOUT"):
        if os.environ.get(key):
            env[key] = os.environ[key]
    return env


# Allow rules for the Claude Code team agents only (the developer's own sessions don't get them).
# Agents write only inside jobs/, and run one `python scripts/...` or `pytest ...` command per call.
CLAUDE_AGENT_SHELL_COMMANDS = [
    "python scripts/*",
    ".venv/Scripts/python scripts/*",
    ".venv/Scripts/python.exe scripts/*",
    ".venv/bin/python scripts/*",
    "pytest *",
    "python -m pytest *",
    ".venv/Scripts/python -m pytest *",
    ".venv/Scripts/pytest *",
]
CLAUDE_AGENT_TOOLS = [
    "Read", "Glob", "Grep", "TodoWrite",
    "Edit(jobs/**)", "Write(jobs/**)", "MultiEdit(jobs/**)",
    *(f"Bash({command})" for command in CLAUDE_AGENT_SHELL_COMMANDS),
    *(f"PowerShell({command})" for command in CLAUDE_AGENT_SHELL_COMMANDS),
]


def agent_argv(role: str, kind: str) -> list[str]:
    python = common.python_bin()
    scripts = common.scripts_dir()
    if role == "board":
        return [python, str(scripts / "board.py"), "--watch"]
    if kind == "fake":
        if role == "manager":
            return [python, str(scripts / "fake_manager.py")]
        return [python, str(scripts / "fake_agent.py"), "--role", role]
    if common.ROLE_TOOLS[role] == "claude":
        model = os.environ.get("CLAUDE_MODEL")
        if not model:
            raise SystemExit("CLAUDE_MODEL is not set in .env; real Claude Code agents are pinned to it")
        # No MCP servers: the account's connectors are not team tools (showcase run: Code QA tried one).
        # dontAsk: anything outside CLAUDE_AGENT_TOOLS is refused, never prompted, so a run stays hands-off.
        # --allowedTools takes a variable-length list, so it must stay last.
        return ["claude", "--model", model, "--permission-mode", "dontAsk", "--strict-mcp-config",
                "--allowedTools", *CLAUDE_AGENT_TOOLS]
    return ["codex", "--profile", "offer-ready-worker"]


def alive_panes() -> list[str]:
    panes = herdr_client.load_panes()
    if not panes:
        return []
    try:
        known = {pane["pane_id"] for pane in herdr_client.list_panes()}
    except herdr_client.HerdrError:
        return []
    return [info["pane_id"] for info in panes.get("panes", {}).values() if info["pane_id"] in known]


def close() -> int:
    panes = herdr_client.load_panes()
    if not panes:
        print("nothing to close (.herdr/panes.json missing)")
        return 0
    herdr_client.close_workspace(panes["workspace_id"])
    still_alive = alive_panes()
    if still_alive:
        print(f"error: panes still alive after close ({', '.join(still_alive)}); keeping .herdr/panes.json", file=sys.stderr)
        return 1
    herdr_client.panes_file().unlink(missing_ok=True)
    status_dir = common.herdr_dir() / "status"
    if status_dir.exists():
        shutil.rmtree(status_dir)
    print(f"closed workspace {panes['workspace_id']}")
    return 0


def launch(real_roles: set[str]) -> int:
    backend = herdr_client.backend_name()
    common.load_env()

    alive = alive_panes()
    if alive:
        print(f"error: team panes are still alive ({', '.join(alive)}); run launch.py --close first", file=sys.stderr)
        return 1

    kinds = {role: ("real" if role in real_roles else "fake") for role in common.ROLES}
    if backend == "local" and any(kind == "real" for kind in kinds.values()):
        print("error: real agents need Herdr (HERDR_BACKEND=herdr); the local backend runs fake agents only",
              file=sys.stderr)
        return 1
    commands = {role: agent_argv(role, kinds.get(role, "fake")) for role in [*common.ROLES, "board"]}

    common.herdr_dir().mkdir(parents=True, exist_ok=True)
    status_dir = common.herdr_dir() / "status"
    if status_dir.exists():
        shutil.rmtree(status_dir)
    env = pane_env()
    root = common.repo_root()

    workspace_id, manager_pane = herdr_client.create_workspace(WORKSPACE_LABEL, root, env)
    pane_ids = {"manager": manager_pane}
    for new_role, parent_role, direction in LAYOUT:
        pane_ids[new_role] = herdr_client.split(pane_ids[parent_role], direction, root, env, backend=backend)

    panes = {
        "workspace_id": workspace_id,
        "backend": backend,
        "panes": {
            role: {"pane_id": pane_ids[role], "kind": kinds[role], "tool": common.ROLE_TOOLS[role]}
            for role in common.ROLES
        },
        "board": {"pane_id": pane_ids["board"]},
    }
    common.write_json(herdr_client.panes_file(), panes)

    for role, argv in commands.items():
        herdr_client.run(pane_ids[role], herdr_client.pane_command(argv, backend))

    summary = ", ".join(f"{role}={kinds[role]}" for role in common.ROLES)
    print(f"launched workspace {workspace_id} ({backend} backend): {summary}")
    if backend == "herdr":
        print("attach with: herdr")
    elif backend == "hc":
        print(f"open the Herdr app and pick the '{WORKSPACE_LABEL}' space")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Launch or close the Offer Ready team workspace.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--fake", action="store_true", help="every agent fake")
    group.add_argument("--real", help="comma-separated roles to run real; the rest are fake")
    group.add_argument("--close", action="store_true", help="close the workspace")
    args = parser.parse_args(argv)

    if args.close:
        return close()
    if args.fake:
        real_roles: set[str] = set()
    elif args.real:
        real_roles = {role.strip() for role in args.real.split(",") if role.strip()}
        unknown = real_roles - set(common.ROLES)
        if unknown:
            parser.error(f"unknown roles: {', '.join(sorted(unknown))}")
    else:
        real_roles = set(common.ROLES)
    try:
        return launch(real_roles)
    except herdr_client.HerdrError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
