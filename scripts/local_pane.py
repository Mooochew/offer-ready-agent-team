"""Local pane host: a stand-in for a Herdr pane, used by herdr_client's `local` backend.

  local_pane.py host --pane-id ID --state-dir DIR [--cwd DIR]

Not meant to be run by hand. Each pane is one detached host process:
- lines appended to <state>/<pane>.in are "typed" into the pane;
- the first typed line starts the pane's program, like a shell would ("exec <cmd>" closes
  the pane when the program exits);
- later lines go to the program's stdin;
- everything the program prints goes to <state>/<pane>.out;
- the host touches <state>/<pane>.heartbeat while alive and exits when <pane>.close appears.
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

POLL_SECONDS = 0.05
HEARTBEAT_SECONDS = 0.5


class PaneHost:
    def __init__(self, pane_id: str, state_dir: Path, cwd: Path):
        self.pane_id = pane_id
        self.state_dir = state_dir
        self.cwd = cwd
        self.input_path = state_dir / f"{pane_id}.in"
        self.output_path = state_dir / f"{pane_id}.out"
        self.heartbeat_path = state_dir / f"{pane_id}.heartbeat"
        self.close_path = state_dir / f"{pane_id}.close"
        self.meta_path = state_dir / f"{pane_id}.json"
        self.input_offset = 0
        self.child: subprocess.Popen | None = None
        self.exec_mode = False
        self.output_handle = self.output_path.open("ab", buffering=0)

    def write_output(self, text: str) -> None:
        self.output_handle.write(text.encode("utf-8", errors="replace"))

    def read_new_lines(self) -> list[str]:
        if not self.input_path.exists():
            return []
        with self.input_path.open("rb") as handle:
            handle.seek(self.input_offset)
            data = handle.read()
        complete = data.rfind(b"\n")
        if complete < 0:
            return []
        self.input_offset += complete + 1
        return data[: complete + 1].decode("utf-8", errors="replace").splitlines()

    def child_env(self) -> dict:
        meta = json.loads(self.meta_path.read_text(encoding="utf-8")) if self.meta_path.exists() else {}
        env = dict(os.environ)
        env.update(meta.get("env", {}))
        env["PYTHONUNBUFFERED"] = "1"
        env["OFFER_READY_PANE_ID"] = self.pane_id
        return env

    def start_program(self, command_line: str) -> None:
        self.exec_mode = command_line.startswith("exec ")
        if self.exec_mode:
            command_line = command_line[len("exec "):]
        argv = shlex.split(command_line, posix=True)
        self.write_output(f"$ {command_line}\n")
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self.child = subprocess.Popen(
            argv,
            cwd=self.cwd,
            env=self.child_env(),
            stdin=subprocess.PIPE,
            stdout=self.output_handle,
            stderr=subprocess.STDOUT,
            creationflags=flags,
        )

    def type_line(self, line: str) -> None:
        if self.child is None or self.child.poll() is not None:
            if line.strip():
                try:
                    self.start_program(line.strip())
                except (OSError, ValueError) as error:
                    self.write_output(f"error: {error}\n")
            return
        self.write_output(f"> {line}\n")
        try:
            self.child.stdin.write((line + "\n").encode("utf-8"))
            self.child.stdin.flush()
        except OSError:
            pass

    def serve(self) -> int:
        last_heartbeat = 0.0
        try:
            while not self.close_path.exists():
                now = time.monotonic()
                if now - last_heartbeat >= HEARTBEAT_SECONDS:
                    self.heartbeat_path.write_text(str(time.time()), encoding="utf-8")
                    last_heartbeat = now

                for line in self.read_new_lines():
                    self.type_line(line)

                if self.child is not None and self.child.poll() is not None:
                    self.write_output(f"[process exited with code {self.child.returncode}]\n")
                    self.child = None
                    if self.exec_mode:
                        break
                time.sleep(POLL_SECONDS)
        finally:
            if self.child is not None and self.child.poll() is None:
                self.child.terminate()
                try:
                    self.child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.child.kill()
            if self.heartbeat_path.exists():
                self.heartbeat_path.unlink()
            self.output_handle.close()
        return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Host one local pane (used by herdr_client's local backend).")
    commands = parser.add_subparsers(dest="command", required=True)
    host = commands.add_parser("host", help="run the pane host loop")
    host.add_argument("--pane-id", required=True)
    host.add_argument("--state-dir", required=True)
    host.add_argument("--cwd", default=".")
    args = parser.parse_args(argv)

    pane_host = PaneHost(args.pane_id, Path(args.state_dir), Path(args.cwd))
    return pane_host.serve()


if __name__ == "__main__":
    sys.exit(main())
