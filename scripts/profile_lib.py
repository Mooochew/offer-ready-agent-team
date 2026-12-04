"""Fact bank, quote verification, rendering and approval: shared by the intake CLIs.

profile/fact_bank.json is the only source of truth. profile/fact_bank.md is always generated
from it by render_fact_bank().

Fact statuses:
  verified             the source quote was found in resume.md
  unverified           the source quote was not found; blocks approval
  accepted_unverified  unverified, but you checked it and accepted it
  added                you added it ("source: added by you"); counts as verified
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import common

ADDED_SOURCE = "added by you"
APPROVED_FILES = ["fact_bank.json", "fact_bank.md", "resume.md"]
FACT_ID_PATTERN = re.compile(r"^F\d{2,}$")


def resume_path() -> Path:
    return common.profile_dir() / "resume.md"


def fact_bank_json_path() -> Path:
    return common.profile_dir() / "fact_bank.json"


def fact_bank_md_path() -> Path:
    return common.profile_dir() / "fact_bank.md"


def approved_path() -> Path:
    return common.profile_dir() / "approved.json"


def format_fact_id(number: int) -> str:
    return f"F{number:02d}"


def quote_in_resume(source: str, resume_text: str) -> bool:
    """True when `source` appears in the resume after whitespace normalization only."""
    needle = common.normalize_whitespace(source)
    if not needle:
        return False
    return needle in common.normalize_whitespace(resume_text)


def load_bank() -> dict:
    path = fact_bank_json_path()
    if not path.exists():
        raise SystemExit("profile/fact_bank.json not found; run draft_facts.py first")
    return json.loads(path.read_text(encoding="utf-8"))


def save_bank(bank: dict) -> None:
    common.write_json(fact_bank_json_path(), bank)


def find_fact(bank: dict, fact_id: str) -> dict:
    for fact in bank["facts"]:
        if fact["id"] == fact_id:
            return fact
    raise SystemExit(f"no fact {fact_id}")


def build_bank(drafted: list[dict], resume_text: str) -> dict:
    """Turn model output into a bank: fresh sequential IDs and a code-checked `verified` flag."""
    facts = []
    for number, item in enumerate(drafted, start=1):
        text = str(item.get("text", "")).strip()
        source = str(item.get("source", "")).strip()
        if not text:
            continue
        verified = quote_in_resume(source, resume_text)
        facts.append(
            {
                "id": format_fact_id(len(facts) + 1),
                "text": text,
                "source": source,
                "verified": verified,
                "status": "verified" if verified else "unverified",
            }
        )
    return {"version": 1, "next_id": len(facts) + 1, "facts": facts}


def add_fact(bank: dict, text: str) -> dict:
    fact = {
        "id": format_fact_id(bank["next_id"]),
        "text": text.strip(),
        "source": ADDED_SOURCE,
        "verified": True,
        "status": "added",
    }
    bank["facts"].append(fact)
    bank["next_id"] += 1
    return fact


def blocking_facts(bank: dict) -> list[dict]:
    return [fact for fact in bank["facts"] if fact["status"] == "unverified"]


def render_fact_bank(bank: dict) -> str:
    lines = [
        "# Fact bank",
        "",
        "Cite facts as [F##]. Claim nothing that is not here; log a gap instead.",
        "",
    ]
    for fact in bank["facts"]:
        lines.append(f"{fact['id']}  {fact['text']}")
        if fact["source"] == ADDED_SOURCE:
            lines.append(f"     source: {ADDED_SOURCE}")
        else:
            lines.append(f"     source: \"{fact['source']}\"")
    return "\n".join(lines) + "\n"


def write_rendered(bank: dict) -> Path:
    path = fact_bank_md_path()
    path.write_text(render_fact_bank(bank), encoding="utf-8")
    return path


def reset_approval() -> None:
    path = approved_path()
    if path.exists():
        path.unlink()


def current_hashes() -> dict:
    hashes = {}
    for name in APPROVED_FILES:
        path = common.profile_dir() / name
        hashes[name] = common.sha256_file(path) if path.exists() else None
    return hashes


def approval_status() -> tuple[bool, str]:
    """(ok, reason). ok only when approved.json exists and every hash matches the files."""
    path = approved_path()
    if not path.exists():
        return False, "profile not approved (profile/approved.json missing)"
    approved = json.loads(path.read_text(encoding="utf-8"))
    recorded = approved.get("sha256", {})
    actual = current_hashes()
    for name in APPROVED_FILES:
        if actual[name] is None:
            return False, f"profile/{name} is missing"
        if recorded.get(name) != actual[name]:
            return False, f"profile/{name} changed since approval; re-approve"
    return True, f"approved at {approved.get('approved_at')}"


def write_approval() -> dict:
    data = {"approved_at": common.now_iso(), "sha256": current_hashes()}
    common.write_json(approved_path(), data)
    return data
