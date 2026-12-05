"""Shared paths, slugs, environment and job-state helpers for every Offer Ready script.

All repo paths go through this module. The repo root is REPO_ROOT if set, otherwise the
folder above scripts/ as the script was invoked (not resolved), so a sandbox whose scripts/
is a junction to the real repo still resolves to the sandbox.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SLUG_PATTERN = re.compile(r"^[a-z0-9-]+$")

ROLES = ["manager", "analyst", "writer", "coach", "hiring_manager", "code_qa"]
WORKER_ROLES = ROLES[1:]

ROLE_TOOLS = {
    "manager": "claude",
    "analyst": "codex",
    "writer": "claude",
    "coach": "codex",
    "hiring_manager": "codex",
    "code_qa": "claude",
}

ROLE_TITLES = {
    "manager": "Career Manager",
    "analyst": "Job Analyst",
    "writer": "Application Writer",
    "coach": "Interview Coach",
    "hiring_manager": "Hiring Manager",
    "code_qa": "Code QA",
}

RESET_COMMANDS = {"claude": "/clear", "codex": "/new"}

# Fixed task IDs (PLAN.md "Handoff protocol"). Rounds add a suffix: T02r2, T04r2.
TASK_ROLES = {
    "T01": "analyst",
    "T02": "writer",
    "T03": "coach",
    "T04": "hiring_manager",
    "T05": "code_qa",
}
TASK_ID_PATTERN = re.compile(r"^(T0[1-5])(?:r([2-9]))?$")
MAX_ROUND = 3  # round 1 plus 2 revision rounds per author

MODE_COUNTS = {
    "full": {
        "resume_words_max": 600,
        "cover_letter_words_max": 350,
        "outreach": True,
        "linkedin_note_chars_max": 300,
        "star_answers": 5,
        "problems": 4,
        "questions": 5,
        "cheat_sheet": True,
    },
    "short": {
        "resume_words_max": 600,
        "cover_letter_words_max": 350,
        "outreach": False,
        "linkedin_note_chars_max": 300,
        "star_answers": 0,
        "problems": 2,
        "questions": 0,
        "cheat_sheet": False,
    },
}


# ---------------------------------------------------------------- paths

def repo_root() -> Path:
    override = os.environ.get("REPO_ROOT")
    if override:
        return Path(override).absolute()
    return Path(__file__).absolute().parent.parent


def code_root() -> Path:
    """The real repo that holds the code, even when called through a sandbox junction."""
    return Path(__file__).resolve().parent.parent


def profile_dir() -> Path:
    return repo_root() / "profile"


def jobs_dir() -> Path:
    return repo_root() / "jobs"


def job_dir(slug: str) -> Path:
    validate_slug(slug)
    return jobs_dir() / slug


def eval_dir(slug: str) -> Path:
    validate_slug(slug)
    return repo_root() / "eval_data" / slug


def baseline_dir() -> Path:
    return repo_root() / "baseline"


def herdr_dir() -> Path:
    return repo_root() / ".herdr"


def tmp_dir() -> Path:
    return repo_root() / "tmp"


def team_dir() -> Path:
    return repo_root() / "team"


def scripts_dir() -> Path:
    return repo_root() / "scripts"


def active_file() -> Path:
    return jobs_dir() / "ACTIVE"


def python_bin() -> str:
    """The venv interpreter of the real repo, so subprocesses see the same packages."""
    configured = os.environ.get("PYTHON_BIN")
    if configured:
        candidate = Path(configured)
        if not candidate.is_absolute():
            candidate = code_root() / candidate
        if candidate.exists():
            return str(candidate)
    for relative in (".venv/Scripts/python.exe", ".venv/bin/python"):
        candidate = code_root() / relative
        if candidate.exists():
            return str(candidate)
    return sys.executable


def script_path(name: str) -> Path:
    return scripts_dir() / name


def is_inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


# ---------------------------------------------------------------- slugs

def validate_slug(slug: str) -> str:
    if not isinstance(slug, str) or not SLUG_PATTERN.match(slug) or slug.strip("-") != slug:
        raise ValueError(f"invalid slug {slug!r}: use lowercase letters, digits and dashes")
    return slug


def slugify(text: str) -> str:
    lowered = text.lower().replace("&", " and ")
    dashed = re.sub(r"[^a-z0-9]+", "-", lowered).strip("-")
    return re.sub(r"-{2,}", "-", dashed)


def make_slug(company: str, role: str, date: _dt.date | None = None) -> str:
    """<company>-<role>-<yyyymmdd>, with -2, -3 ... appended until unused in jobs/ and eval_data/."""
    date = date or _dt.date.today()
    company_part = slugify(company)[:30].strip("-") or "company"
    role_part = slugify(role)[:40].strip("-") or "role"
    base = f"{company_part}-{role_part}-{date:%Y%m%d}"
    candidate = base
    counter = 2
    while (jobs_dir() / candidate).exists() or (repo_root() / "eval_data" / candidate).exists():
        candidate = f"{base}-{counter}"
        counter += 1
    return validate_slug(candidate)


# ---------------------------------------------------------------- env

def load_env() -> None:
    """Load repo .env without overriding variables already set (tests and sandboxes win)."""
    env_path = repo_root() / ".env"
    if not env_path.exists():
        return
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv(env_path, override=False)


def fake_models_enabled() -> bool:
    return os.environ.get("OFFER_READY_FAKE_MODELS", "") == "1"


# ---------------------------------------------------------------- active job and logs

def read_active() -> str | None:
    path = active_file()
    if not path.exists():
        return None
    slug = path.read_text(encoding="utf-8").strip()
    return slug or None


def write_active(slug: str) -> None:
    validate_slug(slug)
    jobs_dir().mkdir(parents=True, exist_ok=True)
    active_file().write_text(slug + "\n", encoding="utf-8")


def clear_active() -> None:
    path = active_file()
    if path.exists():
        path.unlink()


def resolve_job(slug: str | None) -> str:
    """The given slug, or ACTIVE. Raises SystemExit with a message when neither exists."""
    chosen = slug or read_active()
    if not chosen:
        raise SystemExit("no job given and jobs/ACTIVE is empty")
    validate_slug(chosen)
    if not job_dir(chosen).is_dir():
        raise SystemExit(f"job folder not found: jobs/{chosen}")
    return chosen


def now_iso() -> str:
    return _dt.datetime.now().replace(microsecond=0).isoformat()


def append_log(slug: str, line: str) -> None:
    log_path = job_dir(slug) / "log.md"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    clean = " ".join(line.split())
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(f"- {now_iso()} {clean}\n")


AGENT_TEXT_SUFFIXES = {".md", ".py", ".txt", ".json"}


def normalize_to_utf8(path: Path) -> bool:
    """Rewrite an agent-written text file as UTF-8 without a BOM. True if it changed.

    Agents on Windows sometimes write through PowerShell 5.1, whose Set-Content uses the ANSI
    codepage (cp1252 curly quotes), and Codex adds a UTF-8 BOM. Every reader here expects plain UTF-8.
    """
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", errors="replace")
    clean = text.encode("utf-8")
    if clean == raw:
        return False
    path.write_bytes(clean)
    return True


def read_job_state(slug: str) -> dict:
    path = job_dir(slug) / "job.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def write_job_state(slug: str, state: dict) -> None:
    write_json(job_dir(slug) / "job.json", state)


# ---------------------------------------------------------------- files

def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temp, path)


def read_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize_whitespace(text: str) -> str:
    return " ".join(text.split())


def team_hash() -> str:
    """Tree hash of team/ at HEAD, or 'untracked' while team/ isn't committed."""
    git = shutil.which("git")
    if not git:
        return "untracked"
    result = subprocess.run(
        [git, "rev-parse", "HEAD:team"],
        cwd=repo_root(),
        capture_output=True,
        text=True,
    )
    value = result.stdout.strip()
    if result.returncode != 0 or not re.fullmatch(r"[0-9a-f]{40}", value):
        return "untracked"
    return value


def run_script(name: str, *args: str, check: bool = False, capture: bool = True) -> subprocess.CompletedProcess:
    """Run another repo script with the venv interpreter and the same REPO_ROOT."""
    env = dict(os.environ)
    env["REPO_ROOT"] = str(repo_root())
    return subprocess.run(
        [python_bin(), str(script_path(name)), *args],
        env=env,
        capture_output=capture,
        text=True,
        check=check,
    )


# ---------------------------------------------------------------- request.md

def parse_front_matter(text: str) -> tuple[dict, str]:
    import yaml

    if not text.startswith("---"):
        return {}, text
    parts = text.split("\n---", 1)
    if len(parts) < 2:
        return {}, text
    header = parts[0][3:]
    body = parts[1]
    if body.startswith("\n"):
        body = body[1:]
    data = yaml.safe_load(header) or {}
    return data, body


def dump_front_matter(data: dict, body: str) -> str:
    import yaml

    header = yaml.safe_dump(data, sort_keys=False, allow_unicode=True, default_flow_style=None)
    return f"---\n{header}---\n{body}"


def read_request(slug: str) -> dict:
    path = job_dir(slug) / "request.md"
    data, _ = parse_front_matter(path.read_text(encoding="utf-8"))
    return data
