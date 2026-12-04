"""Approve the profile so jobs can be submitted.

  approve_profile.py          render fact_bank.md, refuse while any fact is unverified and not
                              accepted, then write profile/approved.json (timestamp + sha256 of
                              fact_bank.json, fact_bank.md and resume.md)
  approve_profile.py --check  only check that approved.json matches the files; exit 0 or 1
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import profile_lib  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Approve the fact bank, or check the approval.")
    parser.add_argument("--check", action="store_true", help="only verify approved.json matches; exit 0/1")
    args = parser.parse_args(argv)

    if args.check:
        ok, reason = profile_lib.approval_status()
        print(("ok: " if ok else "not approved: ") + reason)
        return 0 if ok else 1

    if not profile_lib.resume_path().exists():
        print("error: profile/resume.md not found", file=sys.stderr)
        return 1

    bank = profile_lib.load_bank()
    profile_lib.write_rendered(bank)

    blocking = profile_lib.blocking_facts(bank)
    if blocking:
        ids = ", ".join(fact["id"] for fact in blocking)
        print(f"error: unverified facts: {ids}. Fix them with facts.py edit/delete, or accept them.", file=sys.stderr)
        return 1
    if not bank["facts"]:
        print("error: the fact bank is empty", file=sys.stderr)
        return 1

    approval = profile_lib.write_approval()
    print(f"approved {len(bank['facts'])} facts at {approval['approved_at']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
