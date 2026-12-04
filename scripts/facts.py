"""Review and fix the fact bank (profile/fact_bank.json).

  facts.py list
  facts.py add "<text>"            source "added by you"; counts as verified
  facts.py edit F08 "<text>"       keeps the source; resets approval
  facts.py delete F08              IDs are never reused
  facts.py accept F08              mark an unverified fact accepted_unverified after checking it
  facts.py render                  write profile/fact_bank.md, the format agents read

Every change except render resets approval.
"""

from __future__ import annotations

import argparse
import json
import sys
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import profile_lib  # noqa: E402

STATUS_LABELS = {
    "verified": "ok",
    "added": "added",
    "unverified": "UNVERIFIED",
    "accepted_unverified": "accepted",
}


def command_list(bank: dict, as_json: bool) -> int:
    if as_json:
        print(json.dumps(bank, indent=2, ensure_ascii=False))
        return 0
    for fact in bank["facts"]:
        label = STATUS_LABELS.get(fact["status"], fact["status"])
        print(f"{fact['id']:<5} [{label}] {fact['text']}")
        source = fact["source"] if fact["source"] == profile_lib.ADDED_SOURCE else f"\"{fact['source']}\""
        for line in textwrap.wrap(f"source: {source}", width=100):
            print(f"      {line}")
    blocking = profile_lib.blocking_facts(bank)
    print(f"\n{len(bank['facts'])} facts, {len(blocking)} unverified")
    return 0


def check_fact_id(fact_id: str) -> str:
    fact_id = fact_id.upper()
    if not profile_lib.FACT_ID_PATTERN.match(fact_id):
        raise SystemExit(f"bad fact ID {fact_id!r}; expected like F08")
    return fact_id


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Review and fix the fact bank.")
    commands = parser.add_subparsers(dest="command", required=True)

    list_parser = commands.add_parser("list", help="show every fact with its source and status")
    list_parser.add_argument("--json", action="store_true", help="print the raw JSON")

    add_parser = commands.add_parser("add", help="add a fact the resume doesn't hold")
    add_parser.add_argument("text")

    edit_parser = commands.add_parser("edit", help="change a fact's text (source is kept)")
    edit_parser.add_argument("fact_id")
    edit_parser.add_argument("text")

    delete_parser = commands.add_parser("delete", help="delete a fact (its ID is never reused)")
    delete_parser.add_argument("fact_id")

    accept_parser = commands.add_parser("accept", help="accept an unverified fact after checking it")
    accept_parser.add_argument("fact_id")

    commands.add_parser("render", help="write profile/fact_bank.md")

    args = parser.parse_args(argv)
    bank = profile_lib.load_bank()

    if args.command == "list":
        return command_list(bank, args.json)

    if args.command == "render":
        path = profile_lib.write_rendered(bank)
        print(f"wrote {path.name}")
        return 0

    if args.command == "add":
        if not args.text.strip():
            print("error: empty fact text", file=sys.stderr)
            return 1
        fact = profile_lib.add_fact(bank, args.text)
        message = f"added {fact['id']}"

    elif args.command == "edit":
        fact = profile_lib.find_fact(bank, check_fact_id(args.fact_id))
        if not args.text.strip():
            print("error: empty fact text", file=sys.stderr)
            return 1
        fact["text"] = args.text.strip()
        message = f"edited {fact['id']} (source kept)"

    elif args.command == "delete":
        fact = profile_lib.find_fact(bank, check_fact_id(args.fact_id))
        bank["facts"].remove(fact)
        message = f"deleted {fact['id']}"

    elif args.command == "accept":
        fact = profile_lib.find_fact(bank, check_fact_id(args.fact_id))
        if fact["status"] != "unverified":
            print(f"error: {fact['id']} is {fact['status']}, not unverified", file=sys.stderr)
            return 1
        fact["status"] = "accepted_unverified"
        message = f"accepted {fact['id']}"

    else:  # pragma: no cover - argparse guards this
        parser.error("unknown command")
        return 2

    profile_lib.save_bank(bank)
    profile_lib.write_rendered(bank)
    profile_lib.reset_approval()
    print(f"{message}; approval reset, run approve_profile.py when done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
