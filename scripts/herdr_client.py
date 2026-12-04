"""The only module that talks to Herdr (or to its local stand-in).

Functions: create_workspace, split, run, read, pane_status, wait_status, list_panes,
close_workspace, pane_command, panes_file, load_panes.

Backends (HERDR_BACKEND, default: `herdr` if it is on PATH, otherwise `local`):
- herdr: the real Herdr CLI (v0.9.5 syntax). JSON is parsed where Herdr returns it.
- local: scripts/local_pane.py processes, for machines without Herdr and for tests.

Fake-pane fallback: for panes that .herdr/panes.json marks "kind": "fake", status comes from
.herdr/status/<role> (idle|working), which fake_agent.py and fake_manager.py write. Real panes
always use Herdr's own agent detection.
"""

from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import common  # noqa: E402

READY_STATUSES = {"idle", "done"}
ALIVE_SECONDS = 3.0


class HerdrError(RuntimeError):
    pass


# ---------------------------------------------------------------- backend choice and panes.json

def backend_name() -> str:
    chosen = os.environ.get("HERDR_BACKEND", "").strip().lower()
    if chosen in ("herdr", "local"):
        return chosen
    return "herdr" if shutil.which("herdr") else "local"


def herdr_available() -> bool:
    return shutil.which("herdr") is not None


def panes_file() -> Path:
    return common.herdr_dir() / "panes.json"


def load_panes() -> dict:
    """{"workspace_id", "backend", "panes": {role: {"pane_id", "kind", "tool"}}} or {}."""
    return common.read_json(panes_file(), default={}) or {}


def status_file(role: str) -> Path:
    return common.herdr_dir() / "status" / role


def write_fake_status(role: str, status: str) -> None:
    path = status_file(role)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(status + "\n", encoding="utf-8")


def fake_role_for(pane_id: str) -> str | None:
    for role, info in load_panes().get("panes", {}).items():
        if info.get("pane_id") == pane_id and info.get("kind") == "fake":
            return role
    return None


def _backend():
    name = load_panes().get("backend") or backend_name()
    return LocalBackend() if name == "local" else HerdrCliBackend()


# ---------------------------------------------------------------- public API

def create_workspace(label: str, cwd: Path, env: dict | None = None) -> tuple[str, str]:
    """(workspace_id, root_pane_id)."""
    backend = LocalBackend() if backend_name() == "local" else HerdrCliBackend()
    return backend.create_workspace(label, cwd, env or {})


def split(pane_id: str, direction: str, cwd: Path, env: dict | None = None, backend: str | None = None) -> str:
    chosen = LocalBackend() if (backend or backend_name()) == "local" else HerdrCliBackend()
    return chosen.split(pane_id, direction, cwd, env or {})


def run(pane_id: str, text: str) -> None:
    """Type one line into a pane and press Enter."""
    if "\n" in text:
        raise HerdrError("run() sends one line; multi-line input is not reliable in a TUI")
    _backend().run(pane_id, text)


def read(pane_id: str, lines: int = 40) -> str:
    return _backend().read(pane_id, lines)


def pane_status(pane_id: str) -> str:
    """idle | working | blocked | done | unknown | closed."""
    role = fake_role_for(pane_id)
    backend = _backend()
    if not backend.is_alive(pane_id):
        return "closed"
    if role:
        path = status_file(role)
        return path.read_text(encoding="utf-8").strip() if path.exists() else "unknown"
    return backend.agent_status(pane_id)


def wait_status(pane_id: str, status: str = "idle", timeout: float = 30) -> bool:
    """True once the pane reaches `status` (idle also accepts Herdr's `done`), False on timeout."""
    wanted = READY_STATUSES if status == "idle" else {status}
    if fake_role_for(pane_id) is None and isinstance(_backend(), HerdrCliBackend):
        return HerdrCliBackend().wait_agent(pane_id, sorted(wanted), timeout)
    deadline = time.monotonic() + timeout
    while True:
        current = pane_status(pane_id)
        if current in wanted:
            return True
        if current == "closed" or time.monotonic() >= deadline:
            return False
        time.sleep(0.2)


def list_panes() -> list[dict]:
    """[{"pane_id", "workspace_id", "alive", "status"}] for every pane the backend knows."""
    return _backend().list_panes()


def close_workspace(workspace_id: str) -> None:
    _backend().close_workspace(workspace_id)


def pane_command(argv: list[str], backend: str | None = None) -> str:
    """The line to type into a fresh pane so `argv` replaces its shell (pane closes on exit)."""
    chosen = backend or backend_name()
    parts = [str(part).replace("\\", "/") for part in argv]
    if chosen == "local" or os.name != "nt":
        return "exec " + " ".join(shlex.quote(part) for part in parts)
    shell = os.environ.get("HERDR_PANE_SHELL", "powershell").lower()
    if shell == "cmd":
        return " ".join(f'"{part}"' for part in parts) + " & exit"
    quoted = " ".join("'" + part.replace("'", "''") + "'" for part in parts)
    return f"& {quoted}; exit $LASTEXITCODE"


# ---------------------------------------------------------------- real Herdr CLI

class HerdrCliBackend:
    def _call(self, *args: str, timeout: float = 30, check: bool = True) -> subprocess.CompletedProcess:
        executable = shutil.which("herdr")
        if not executable:
            raise HerdrError("herdr is not installed or not on PATH (see docs/DEVIATIONS.md D-2)")
        result = subprocess.run([executable, *args], capture_output=True, text=True, timeout=timeout)
        if check and result.returncode != 0:
            raise HerdrError(f"herdr {' '.join(args[:3])} failed: {result.stderr.strip() or result.stdout.strip()}")
        return result

    def _json(self, *args: str) -> dict:
        output = self._call(*args).stdout.strip()
        try:
            return json.loads(output) if output else {}
        except json.JSONDecodeError as error:
            raise HerdrError(f"herdr {' '.join(args[:2])} returned non-JSON: {output[:200]}") from error

    def ensure_server(self) -> None:
        if self._call("status", "server", check=False).returncode == 0:
            return
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        subprocess.Popen(
            [shutil.which("herdr"), "server"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=flags, start_new_session=(os.name != "nt"),
        )
        for _ in range(50):
            time.sleep(0.2)
            if self._call("status", "server", check=False).returncode == 0:
                return
        raise HerdrError("could not start `herdr server`")

    @staticmethod
    def _env_args(env: dict) -> list[str]:
        args = []
        for key, value in env.items():
            args += ["--env", f"{key}={value}"]
        return args

    def create_workspace(self, label: str, cwd: Path, env: dict) -> tuple[str, str]:
        self.ensure_server()
        data = self._json("workspace", "create", "--cwd", str(cwd), "--label", label, "--no-focus", *self._env_args(env))
        result = data.get("result", data)
        return result["workspace"]["workspace_id"], result["root_pane"]["pane_id"]

    def split(self, pane_id: str, direction: str, cwd: Path, env: dict) -> str:
        data = self._json("pane", "split", pane_id, "--direction", direction, "--cwd", str(cwd), "--no-focus",
                          *self._env_args(env))
        return data.get("result", data)["pane"]["pane_id"]

    def run(self, pane_id: str, text: str) -> None:
        self._call("pane", "run", pane_id, text)

    def read(self, pane_id: str, lines: int) -> str:
        return self._call("pane", "read", pane_id, "--source", "recent", "--lines", str(lines)).stdout

    def wait_agent(self, pane_id: str, statuses: list[str], timeout: float) -> bool:
        args = ["agent", "wait", pane_id]
        for status in statuses:
            args += ["--until", status]
        args += ["--timeout", str(int(timeout * 1000))]
        result = self._call(*args, timeout=timeout + 10, check=False)
        return result.returncode == 0

    def _pane_entries(self) -> list[dict]:
        data = self._json("pane", "list")
        found: list[dict] = []

        def collect(node):
            if isinstance(node, dict):
                if "pane_id" in node:
                    found.append(node)
                    return
                for value in node.values():
                    collect(value)
            elif isinstance(node, list):
                for item in node:
                    collect(item)

        collect(data)
        return found

    @staticmethod
    def _status_of(entry: dict) -> str:
        for key in ("agent_status", "status"):
            if isinstance(entry.get(key), str):
                return entry[key].lower()
        agent = entry.get("agent") or entry.get("agent_session") or {}
        if isinstance(agent, dict) and isinstance(agent.get("status"), str):
            return agent["status"].lower()
        return "unknown"

    def list_panes(self) -> list[dict]:
        return [
            {
                "pane_id": entry["pane_id"],
                "workspace_id": entry.get("workspace_id"),
                "alive": True,
                "status": self._status_of(entry),
            }
            for entry in self._pane_entries()
        ]

    def is_alive(self, pane_id: str) -> bool:
        try:
            return any(entry["pane_id"] == pane_id for entry in self._pane_entries())
        except HerdrError:
            return False

    def agent_status(self, pane_id: str) -> str:
        for entry in self._pane_entries():
            if entry["pane_id"] == pane_id:
                return self._status_of(entry)
        return "closed"

    def close_workspace(self, workspace_id: str) -> None:
        self._call("workspace", "close", workspace_id, check=False)


# ---------------------------------------------------------------- local stand-in

class LocalBackend:
    def state_dir(self) -> Path:
        path = common.herdr_dir() / "local"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _meta_path(self, pane_id: str) -> Path:
        return self.state_dir() / f"{pane_id}.json"

    def _next_workspace_number(self) -> int:
        numbers = [int(path.stem.split("-")[0]) for path in self.state_dir().glob("*-*.json") if path.stem.split("-")[0].isdigit()]
        return max(numbers, default=0) + 1

    def _start_host(self, pane_id: str, workspace_id: str, cwd: Path, env: dict) -> str:
        state = self.state_dir()
        for suffix in (".in", ".out", ".close", ".heartbeat"):
            leftover = state / f"{pane_id}{suffix}"
            if leftover.exists():
                leftover.unlink()
        common.write_json(self._meta_path(pane_id), {"pane_id": pane_id, "workspace_id": workspace_id, "cwd": str(cwd), "env": env})
        (state / f"{pane_id}.in").write_bytes(b"")

        host_env = dict(os.environ)
        host_env["REPO_ROOT"] = str(common.repo_root())
        flags = 0
        if os.name == "nt":
            flags = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
        command = [common.python_bin(), str(common.code_root() / "scripts" / "local_pane.py"), "host",
                   "--pane-id", pane_id, "--state-dir", str(state), "--cwd", str(cwd)]
        popen_args = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                          env=host_env, close_fds=True)
        if os.name == "nt":
            breakaway = 0x01000000  # CREATE_BREAKAWAY_FROM_JOB: survive the launching shell's job object
            try:
                subprocess.Popen(command, creationflags=flags | breakaway, **popen_args)
            except OSError:
                subprocess.Popen(command, creationflags=flags, **popen_args)
        else:
            subprocess.Popen(command, start_new_session=True, **popen_args)

        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            if self.is_alive(pane_id):
                return pane_id
            time.sleep(0.1)
        raise HerdrError(f"local pane {pane_id} did not start")

    def create_workspace(self, label: str, cwd: Path, env: dict) -> tuple[str, str]:
        workspace_id = str(self._next_workspace_number())
        pane_id = f"{workspace_id}-1"
        self._start_host(pane_id, workspace_id, cwd, env)
        common.write_json(self.state_dir() / f"workspace-{workspace_id}.label", {"label": label})
        return workspace_id, pane_id

    def split(self, pane_id: str, direction: str, cwd: Path, env: dict) -> str:
        workspace_id = pane_id.split("-")[0]
        existing = [int(path.stem.split("-")[1]) for path in self.state_dir().glob(f"{workspace_id}-*.json")]
        new_pane = f"{workspace_id}-{max(existing, default=0) + 1}"
        return self._start_host(new_pane, workspace_id, cwd, env)

    def run(self, pane_id: str, text: str) -> None:
        if not self.is_alive(pane_id):
            raise HerdrError(f"pane {pane_id} is not running")
        with (self.state_dir() / f"{pane_id}.in").open("ab") as handle:
            handle.write((text + "\n").encode("utf-8"))

    def read(self, pane_id: str, lines: int) -> str:
        path = self.state_dir() / f"{pane_id}.out"
        if not path.exists():
            return ""
        content = path.read_text(encoding="utf-8", errors="replace").splitlines()
        return "\n".join(content[-lines:]) + "\n"

    def is_alive(self, pane_id: str) -> bool:
        heartbeat = self.state_dir() / f"{pane_id}.heartbeat"
        try:
            return time.time() - heartbeat.stat().st_mtime < ALIVE_SECONDS
        except FileNotFoundError:
            return False

    def agent_status(self, pane_id: str) -> str:
        return "unknown"  # the local backend has no agent detection; fake panes use status files

    def list_panes(self) -> list[dict]:
        panes = []
        for meta_path in sorted(self.state_dir().glob("*-*.json")):
            meta = common.read_json(meta_path, {})
            pane_id = meta.get("pane_id")
            if not pane_id or not self.is_alive(pane_id):
                continue
            panes.append({"pane_id": pane_id, "workspace_id": meta.get("workspace_id"), "alive": True,
                          "status": pane_status(pane_id)})
        return panes

    def close_workspace(self, workspace_id: str) -> None:
        pane_ids = [common.read_json(path, {}).get("pane_id") for path in self.state_dir().glob(f"{workspace_id}-*.json")]
        for pane_id in pane_ids:
            (self.state_dir() / f"{pane_id}.close").write_text("close\n", encoding="utf-8")
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and any(self.is_alive(pane_id) for pane_id in pane_ids):
            time.sleep(0.1)
        for pane_id in pane_ids:
            self._meta_path(pane_id).unlink(missing_ok=True)
