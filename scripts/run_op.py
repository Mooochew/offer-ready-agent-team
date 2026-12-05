"""Run a slow script as a background op and record its status in tmp/ops/<id>.json.

  run_op.py <op_id> [--result FILE] -- <script> [args ...]

Used by the web app for fact drafting, keyword drafting and (later) baselines, so no request
waits on a model call. Status: running -> done | failed, with the last output lines. <script>
is a repo-relative path to a .py file under scripts/, eval/ or baseline/.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import common  # noqa: E402

OP_ID = re.compile(r"^[a-f0-9]{8,32}$")
ALLOWED_FOLDERS = ("scripts/", "eval/", "baseline/")
TAIL_LINES = 30


def op_path(op_id: str) -> Path:
    return common.tmp_dir() / "ops" / f"{op_id}.json"


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    # Split at "--" by hand: argparse.REMAINDER mis-parses it when --result comes first.
    split = argv.index("--") if "--" in argv else len(argv)
    own_args, command = argv[:split], argv[split + 1:]

    parser = argparse.ArgumentParser(description="Run a repo script as a background op with a status file.",
                                     usage="run_op.py <op_id> [--result FILE] -- <script> [args ...]")
    parser.add_argument("op_id")
    parser.add_argument("--result", help="repo-relative file the script writes, reported when done")
    args = parser.parse_args(own_args)

    if not OP_ID.match(args.op_id) or not command:
        parser.error("need a hex op id and -- <script> [args]")
    script = command[0].replace("\\", "/")
    if not script.startswith(ALLOWED_FOLDERS) or not script.endswith(".py") or ".." in script:
        common.write_json(op_path(args.op_id), {"id": args.op_id, "script": script, "status": "failed",
                                                "output": ["script must be a .py file under scripts/, eval/ or baseline/"]})
        parser.error(f"script must be a .py file under {', '.join(ALLOWED_FOLDERS)}")

    status = {"id": args.op_id, "script": script, "args": command[1:], "status": "running",
              "started": common.now_iso(), "pid": os.getpid(), "result": args.result}
    common.write_json(op_path(args.op_id), status)

    env = dict(os.environ)
    env["REPO_ROOT"] = str(common.repo_root())
    # The web app starts this runner detached, without a console. On Windows every console program
    # it starts (the script, then pytest, claude, ...) would pop up its own window, so give the
    # script a hidden console that its own children inherit.
    hidden_console = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        result = subprocess.run([common.python_bin(), str(common.code_root() / script), *command[1:]],
                                capture_output=True, text=True, env=env, cwd=common.repo_root(), timeout=3600,
                                creationflags=hidden_console)
        output = (result.stdout + result.stderr).strip().splitlines()
        status.update(status="done" if result.returncode == 0 else "failed", exit_code=result.returncode,
                      output=output[-TAIL_LINES:])
    except (OSError, subprocess.TimeoutExpired) as error:
        status.update(status="failed", exit_code=None, output=[str(error)])
    status["finished"] = common.now_iso()
    common.write_json(op_path(args.op_id), status)
    return 0 if status["status"] == "done" else 1


if __name__ == "__main__":
    sys.exit(main())
