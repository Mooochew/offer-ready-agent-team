"""The one wrapper for `claude` in print mode: pinned model, no tools, run from a temp folder.

  claude_client.py --task NAME [--model-env CLAUDE_MODEL] < prompt.txt

Flags come from spike/RESULTS.md (Phase 0 check 8): `claude -p --model <m> --tools ""`, plus
`--strict-mcp-config` so the account's MCP connectors stay out of the call. The prompt
goes in on stdin (Windows caps a command line at about 32k characters). The temp working folder
keeps the repo's CLAUDE.md and settings out of the call.

With OFFER_READY_FAKE_MODELS=1 it makes no call: it returns the caller's fake reply, or the canned
text in tests/fixtures/model_outputs/<task>.txt (or OFFER_READY_FAKE_OUTPUTS/<task>.txt).
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).absolute().parent))

import common  # noqa: E402
from openai_client import ModelError, fake_outputs_dir  # noqa: E402

DEFAULT_TIMEOUT = 900


def canned_text(task: str) -> str:
    canned = fake_outputs_dir() / f"{task}.txt"
    if not canned.exists():
        raise ModelError(f"fake models on, but no canned output at {canned}")
    return canned.read_text(encoding="utf-8")


def claude_command(model: str) -> list[str]:
    binary = shutil.which("claude")
    if not binary:
        raise ModelError("the claude CLI is not on PATH")
    return [binary, "-p", "--model", model, "--tools", "", "--strict-mcp-config"]


def print_call(
    task: str,
    prompt: str,
    model_env: str = "CLAUDE_MODEL",
    fake: Callable[[], str] | None = None,
    timeout: float = DEFAULT_TIMEOUT,
) -> str:
    """Send one prompt to Claude with no tools and return its reply text."""
    common.load_env()

    if common.fake_models_enabled():
        return fake() if fake else canned_text(task)

    model = os.environ.get(model_env)
    if not model:
        raise ModelError(f"{model_env} is not set; add it to .env")

    with tempfile.TemporaryDirectory(prefix="offer-ready-claude-") as work_dir:
        try:
            result = subprocess.run(
                claude_command(model),
                input=prompt,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                cwd=work_dir,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired as error:
            raise ModelError(f"claude -p timed out after {timeout:.0f} s") from error

    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip().splitlines()[-1:] or ["no output"]
        raise ModelError(f"claude -p failed (exit {result.returncode}): {detail[0]}")
    return result.stdout


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Send stdin to Claude in print mode (no tools) and print the reply.")
    parser.add_argument("--task", required=True, help="name used for the canned reply in fake mode")
    parser.add_argument("--model-env", default="CLAUDE_MODEL", help="env var holding the model (default CLAUDE_MODEL)")
    args = parser.parse_args(argv)

    try:
        sys.stdout.write(print_call(args.task, sys.stdin.read(), model_env=args.model_env))
    except ModelError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
