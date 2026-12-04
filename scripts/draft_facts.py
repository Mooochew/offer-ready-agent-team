"""Draft profile/fact_bank.json from profile/resume.md with one structured-output call.

Every fact's `source` must be an exact quote. The quote check is done in code: a source that
isn't a substring of resume.md (after whitespace normalization only) is marked unverified.
Refuses if the fact bank exists unless --force, which backs the old file up first.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import common  # noqa: E402
import openai_client  # noqa: E402
import profile_lib  # noqa: E402

SYSTEM_PROMPT = """You turn a resume into an atomic fact bank for a job-application team.
The team may only claim what is in this fact bank, so accuracy matters more than polish.

Rules:
1. One claim per fact. Split a bullet that holds two achievements into two facts.
2. No inference. Do not add skills, outcomes, seniority or context the resume does not state.
3. Copy numbers, dates, names, titles and tools exactly as written. Never round or reword them.
4. `text` is a short, plain restatement that keeps the resume's words where possible. Include
   the employer or project it belongs to, so the fact stands alone.
5. `source` is an exact, contiguous quote from the resume that supports the fact, copied
   character for character (same spelling, punctuation and capitalization). Quote the
   shortest span that fully supports the fact.
6. Cover everything: contact details, education, every role and its bullets, projects,
   skills, certifications and awards.
7. `id` is F01, F02, ... in resume order."""

SCHEMA = {
    "type": "object",
    "properties": {
        "facts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "text": {"type": "string"},
                    "source": {"type": "string"},
                },
                "required": ["id", "text", "source"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["facts"],
    "additionalProperties": False,
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Draft profile/fact_bank.json from profile/resume.md.")
    parser.add_argument("--force", action="store_true", help="replace an existing fact bank (backed up first)")
    args = parser.parse_args(argv)

    resume = profile_lib.resume_path()
    if not resume.exists():
        print("error: profile/resume.md not found; run parse_resume.py first", file=sys.stderr)
        return 1

    bank_path = profile_lib.fact_bank_json_path()
    if bank_path.exists() and not args.force:
        print("error: profile/fact_bank.json exists; pass --force to back it up and replace it", file=sys.stderr)
        return 1

    resume_text = resume.read_text(encoding="utf-8")
    try:
        result = openai_client.structured_call(
            "draft_facts",
            SYSTEM_PROMPT,
            "Resume:\n\n" + resume_text,
            SCHEMA,
            model_env="FACTS_MODEL",
        )
    except openai_client.ModelError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    if bank_path.exists():
        backup = bank_path.with_name(f"fact_bank.{common.now_iso().replace(':', '')}.bak.json")
        shutil.copy2(bank_path, backup)
        print(f"backed up old fact bank to {backup.name}")

    bank = profile_lib.build_bank(result.get("facts", []), resume_text)
    profile_lib.save_bank(bank)
    profile_lib.write_rendered(bank)
    profile_lib.reset_approval()

    unverified = profile_lib.blocking_facts(bank)
    print(f"wrote profile/fact_bank.json: {len(bank['facts'])} facts, {len(unverified)} unverified")
    for fact in unverified:
        print(f"  UNVERIFIED {fact['id']}: source not found in resume: {fact['source']!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
