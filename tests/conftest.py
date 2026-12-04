"""Shared test fixtures. Every test that touches repo state runs in a make_sandbox.py root."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

REAL_REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REAL_REPO / "scripts"))

import make_sandbox  # noqa: E402


def pytest_configure(config):
    config.addinivalue_line("markers", "herdr: needs a real Herdr install (skipped otherwise)")
    config.addinivalue_line("markers", "integration: end-to-end run with the fake team (slower)")


class Sandbox:
    def __init__(self, root: Path, env: dict):
        self.root = root
        self.env = env

    def run(self, script: str, *args: str, check: bool = False, timeout: float = 120) -> subprocess.CompletedProcess:
        """Run a repo script (path relative to the sandbox, e.g. scripts/facts.py) as a subprocess."""
        result = subprocess.run(
            [sys.executable, str(self.root / script), *args],
            env=self.env,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=self.root,
        )
        if check and result.returncode != 0:
            raise AssertionError(f"{script} {args} failed:\n{result.stdout}\n{result.stderr}")
        return result

    def path(self, relative: str) -> Path:
        return self.root / relative


@pytest.fixture
def sandbox(monkeypatch):
    base = Path(tempfile.mkdtemp(prefix="offer-ready-test-"))
    root = base / "root"
    make_sandbox.build(root)

    env = dict(os.environ)
    env.update(
        {
            "REPO_ROOT": str(root),
            "OFFER_READY_FAKE_MODELS": "1",
            "HERDR_BACKEND": "local",
            "PYTHONIOENCODING": "utf-8",
        }
    )
    for key, value in env.items():
        if key in ("REPO_ROOT", "OFFER_READY_FAKE_MODELS", "HERDR_BACKEND"):
            monkeypatch.setenv(key, value)

    yield Sandbox(root, env)

    make_sandbox.safe_rmtree(base)
    assert (REAL_REPO / "scripts" / "common.py").exists(), "sandbox cleanup touched the real repo"
