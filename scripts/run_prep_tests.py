"""Run the Coach's pytest files for a job, one problem at a time, and print JSON results.

  run_prep_tests.py <slug>

Uses final/prep/tests/ when the job is finished, otherwise outputs/coach/tests/.
Prints {"folder", "problems": [{"problem", "passed", "summary"}], "pass_rate"}.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import common  # noqa: E402


def run_tests(slug: str) -> dict:
    job = common.job_dir(slug)
    folder = job / "final" / "prep" / "tests"
    if not folder.is_dir():
        folder = job / "outputs" / "coach" / "tests"
    problems = []
    for test_file in sorted(folder.glob("test_p*.py")) if folder.is_dir() else []:
        result = subprocess.run(
            [common.python_bin(), "-m", "pytest", "-q", "-p", "no:cacheprovider", test_file.name],
            capture_output=True, text=True, timeout=300, cwd=folder,
        )
        lines = [line for line in result.stdout.splitlines() if line.strip()]
        problems.append({
            "problem": test_file.stem.removeprefix("test_"),
            "passed": result.returncode == 0,
            "summary": lines[-1] if lines else result.stderr.strip()[:200],
        })
    passed = sum(1 for problem in problems if problem["passed"])
    return {
        "folder": folder.relative_to(job).as_posix() if folder.is_dir() else None,
        "problems": problems,
        "pass_rate": (passed / len(problems)) if problems else None,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run each practice problem's pytest file and print JSON.")
    parser.add_argument("slug")
    args = parser.parse_args(argv)
    try:
        common.validate_slug(args.slug)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    if not common.job_dir(args.slug).is_dir():
        print("error: job not found", file=sys.stderr)
        return 1
    print(json.dumps(run_tests(args.slug)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
