"""The only module that talks to Herdr (or to its local stand-in).

Functions: create_workspace, split, run, read, pane_status, wait_status, list_panes,
close_workspace, pane_command, panes_file, load_panes.

Backends (HERDR_BACKEND=hc|herdr|local; default: the first one installed, in that order):
- hc: the Herdr desktop app (herdr-core `hc` 0.1.x plus `herdr-app`). herdr-app builds the
  visible space and splits; hc types, reads and reports status. Pane IDs are hc terminal IDs.
- herdr: the older Herdr terminal CLI (v0.9.5 syntax). JSON is parsed where Herdr returns it.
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

def find_program(name: str, env_var: str, install_folder: str) -> str | None:
    """A Herdr program from its env override, PATH, or the desktop app's per-user install folder."""
    configured = os.environ.get(env_var, "").strip()
    if configured:
        return configured if Path(configured).exists() else None
    found = shutil.which(name)
    if found:
        return found
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        candidate = Path(local_app_data) / "Programs" / install_folder / f"{name}.exe"
        if candidate.exists():
            return str(candidate)
    return None


def hc_bin() -> str | None:
    return find_program("hc", "HC_BIN", "herdr-core")


def herdr_app_bin() -> str | None:
    return find_program("herdr-app", "HERDR_APP_BIN", "herdr-app")


def backend_name() -> str:
    chosen = os.environ.get("HERDR_BACKEND", "").strip().lower()
    if chosen in ("hc", "herdr", "local"):
        return chosen
    if hc_bin() and herdr_app_bin():
        return "hc"
    return "herdr" if shutil.which("herdr") else "local"


def herdr_available() -> bool:
    """True when a real Herdr (desktop app or the older CLI) is installed."""
    return bool(hc_bin() and herdr_app_bin()) or shutil.which("herdr") is not None


def backend_for(name: str):
    if name == "local":
        return LocalBackend()
    if name == "hc":
        return HcBackend()
    return HerdrCliBackend()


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
    return backend_for(load_panes().get("backend") or backend_name())


# ---------------------------------------------------------------- public API

def create_workspace(label: str, cwd: Path, env: dict | None = None) -> tuple[str, str]:
    """(workspace_id, root_pane_id)."""
    return backend_for(backend_name()).create_workspace(label, cwd, env or {})


def split(pane_id: str, direction: str, cwd: Path, env: dict | None = None, backend: str | None = None) -> str:
    return backend_for(backend or backend_name()).split(pane_id, direction, cwd, env or {})


def run(pane_id: str, text: str) -> None:
    """Type one line into a pane and press Enter."""
    if "\n" in text:
        raise HerdrError("run() sends one line; multi-line input is not reliable in a TUI")
    _backend().run(pane_id, text)


def keys(pane_id: str, *names: str) -> None:
    """Press keys in a pane (e.g. "enter", "esc"), for answering a TUI menu without typing text."""
    _backend().keys(pane_id, list(names))


def read(pane_id: str, lines: int = 40) -> str:
    return _backend().read(pane_id, lines)


def screen(pane_id: str) -> str:
    """What the pane shows right now (no scrollback where the backend can tell them apart)."""
    return _backend().screen(pane_id)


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
    backend = _backend()
    if fake_role_for(pane_id) is None and isinstance(backend, HerdrCliBackend):
        return backend.wait_agent(pane_id, sorted(wanted), timeout)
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

    def keys(self, pane_id: str, names: list[str]) -> None:
        if any(name != "enter" for name in names):
            raise HerdrError("the herdr CLI backend can only press enter")
        for _ in names:
            self._call("pane", "run", pane_id, "")

    def screen(self, pane_id: str) -> str:
        return self.read(pane_id, 40)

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


# ---------------------------------------------------------------- Herdr desktop app (hc + herdr-app)

def powershell_literal(value: str) -> str:
    return "'" + str(value).replace("'", "''") + "'"


class HcBackend:
    """hc runs the terminals; herdr-app only arranges what the person sees."""

    SHELL_READY_SECONDS = 30

    def _hc(self, *args: str, timeout: float = 60, check: bool = True) -> subprocess.CompletedProcess:
        executable = hc_bin()
        if not executable:
            raise HerdrError("hc (herdr-core) not found; install the Herdr app or set HC_BIN")
        result = subprocess.run([executable, *args], capture_output=True, text=True, encoding="utf-8",
                                errors="replace", timeout=timeout)
        if check and result.returncode != 0:
            raise HerdrError(f"hc {' '.join(args[:2])} failed: {result.stderr.strip() or result.stdout.strip()}")
        return result

    def _hc_json(self, *args: str) -> dict:
        output = self._hc(*args, "--json").stdout.strip()
        try:
            return json.loads(output) if output else {}
        except json.JSONDecodeError as error:
            raise HerdrError(f"hc {args[0]} returned non-JSON: {output[:200]}") from error

    def _app(self, *args: str) -> dict:
        executable = herdr_app_bin()
        if not executable:
            raise HerdrError("herdr-app not found; install the Herdr app or set HERDR_APP_BIN")
        result = subprocess.run([executable, *args], capture_output=True, text=True, encoding="utf-8",
                                errors="replace", timeout=60)
        output = result.stdout.strip()
        try:
            data = json.loads(output) if output else {}
        except json.JSONDecodeError:
            data = {}
        if result.returncode != 0 or (isinstance(data, dict) and data.get("error")):
            message = data.get("error") if isinstance(data, dict) and data.get("error") else (result.stderr.strip() or output)
            raise HerdrError(f"herdr-app {' '.join(args[:2])} failed: {message}")
        return data

    def _do(self, command: str, arguments: dict) -> dict:
        return self._app("do", command, json.dumps(arguments))

    @staticmethod
    def shell_argv(cwd: Path, env: dict) -> list[str]:
        """A PowerShell that starts in `cwd` with `env` set; launch.py then types the program into it.

        herdr-app has no per-terminal environment, so the shell sets it before its first prompt.
        """
        setup = [f"$env:{key} = {powershell_literal(value)}" for key, value in env.items()]
        setup.append(f"Set-Location -LiteralPath {powershell_literal(str(cwd))}")
        return ["powershell.exe", "-NoLogo", "-NoProfile", "-NoExit", "-Command", "; ".join(setup)]

    def _wait_for_prompt(self, terminal: str) -> None:
        """A line sent to a shell that is still booting can be dropped, so wait for its prompt."""
        deadline = time.monotonic() + self.SHELL_READY_SECONDS
        while time.monotonic() < deadline:
            screen = self._hc("read", terminal, "--lines", "0", check=False).stdout
            if "PS " in screen and ">" in screen:
                return
            time.sleep(0.3)
        raise HerdrError(f"terminal {terminal} never showed a PowerShell prompt")

    def _layout(self) -> list[dict]:
        """[{"space", "terminal", "pane"}] for every terminal shown in the Herdr window."""
        entries = []
        for space in self._app("ls").get("spaces", []):
            for tab in space.get("tabs", []):
                for terminal in tab.get("terminals", []):
                    entries.append({"space": space.get("id"), "terminal": terminal.get("terminal"), "pane": terminal.get("pane")})
        return entries

    def create_workspace(self, label: str, cwd: Path, env: dict) -> tuple[str, str]:
        data = self._do("space.new", {"name": label, "folder": str(cwd), "focus": False, "argv": self.shell_argv(cwd, env)})
        space, terminal = data.get("space"), data.get("terminal")
        if not space or not terminal:
            raise HerdrError(f"herdr-app space.new returned {data}")
        self._wait_for_prompt(terminal)
        return space, terminal

    def split(self, pane_id: str, direction: str, cwd: Path, env: dict) -> str:
        app_pane = next((entry["pane"] for entry in self._layout() if entry["terminal"] == pane_id), None)
        if not app_pane:
            raise HerdrError(f"terminal {pane_id} is not shown in the Herdr window, so it can't be split")
        data = self._do("pane.split", {"direction": direction, "pane": app_pane, "argv": self.shell_argv(cwd, env)})
        terminal = data.get("terminal")
        if not terminal:
            raise HerdrError(f"herdr-app pane.split returned {data}")
        self._wait_for_prompt(terminal)
        return terminal

    def run(self, pane_id: str, text: str) -> None:
        # hc refuses to type into a `blocked` agent (a permission or question is open); that surfaces as an error.
        before = self._get(pane_id) or {}
        self._hc("send", pane_id, text, "--json")
        if before.get("status") is None or text.startswith("/"):
            return  # a plain program, or a slash command (/clear, /new): no turn to confirm
        if self._turn_started(pane_id, before):
            return
        # A freshly reset agent can take the paste but drop its Enter; the line then sits in the input box.
        self.keys(pane_id, ["enter"])
        if not self._turn_started(pane_id, before):
            raise HerdrError(f"{pane_id}: the line was typed but the agent never started working on it")

    SUBMIT_SECONDS = 8

    def _turn_started(self, pane_id: str, before: dict) -> bool:
        status_before = self._status_of(before)
        deadline = time.monotonic() + self.SUBMIT_SECONDS
        while time.monotonic() < deadline:
            entry = self._get(pane_id) or {}
            status = self._status_of(entry)
            if entry.get("turn", 0) > before.get("turn", 0) or status in ("working", "blocked"):
                return True
            if status == "done" and status_before != "done":  # a turn so short it finished between polls
                return True
            time.sleep(0.3)
        return False

    def keys(self, pane_id: str, names: list[str]) -> None:
        self._hc("keys", pane_id, *names, "--json")

    def screen(self, pane_id: str) -> str:
        return self._hc("read", pane_id, "--lines", "0").stdout

    def read(self, pane_id: str, lines: int) -> str:
        return self._hc("read", pane_id, "--lines", str(lines)).stdout

    def _get(self, pane_id: str) -> dict | None:
        result = self._hc("get", pane_id, "--json", check=False)
        if result.returncode != 0:
            return None
        try:
            return json.loads(result.stdout)
        except json.JSONDecodeError:
            return None

    @staticmethod
    def _status_of(entry: dict) -> str:
        status = entry.get("status")
        if isinstance(status, dict):
            status = status.get("state")
        return status.lower() if isinstance(status, str) and status else "unknown"

    def is_alive(self, pane_id: str) -> bool:
        entry = self._get(pane_id)
        return bool(entry) and entry.get("state") == "live"

    def agent_status(self, pane_id: str) -> str:
        entry = self._get(pane_id)
        if not entry or entry.get("state") != "live":
            return "closed"
        return self._status_of(entry)

    def list_panes(self) -> list[dict]:
        try:
            spaces = {entry["terminal"]: entry["space"] for entry in self._layout()}
        except HerdrError:
            spaces = {}  # the window is closed; hc keeps the terminals running regardless
        return [
            {"pane_id": entry["address"], "workspace_id": spaces.get(entry["address"]), "alive": True,
             "status": self._status_of(entry)}
            for entry in self._hc_json("ls").get("terminals", [])
            if entry.get("state") == "live"
        ]

    def close_workspace(self, workspace_id: str) -> None:
        terminals = [entry["terminal"] for entry in self._layout() if entry["space"] == workspace_id]
        terminals += [info["pane_id"] for info in load_panes().get("panes", {}).values()]
        board = load_panes().get("board", {}).get("pane_id")
        if board:
            terminals.append(board)
        try:
            self._do("space.close", {"id": workspace_id, "confirmed": True})
        except HerdrError:
            pass  # the window may be closed; end the terminals directly below
        deadline = time.monotonic() + 10
        for terminal in set(terminals):
            while self.is_alive(terminal) and time.monotonic() < deadline:
                self._hc("kill", terminal, "--json", check=False)
                time.sleep(0.3)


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

    def keys(self, pane_id: str, names: list[str]) -> None:
        if any(name != "enter" for name in names):
            raise HerdrError("the local backend can only press enter")
        for _ in names:
            self.run(pane_id, "")

    def screen(self, pane_id: str) -> str:
        return self.read(pane_id, 40)  # a plain output log: earlier lines stay visible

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
