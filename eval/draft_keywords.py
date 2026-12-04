"""Draft 15-30 keywords and skills from a posting with one structured-output call.

  draft_keywords.py --posting <file> --out <file>

Edit the output file before submitting; submit_job.py freezes it into eval_data/<slug>/.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent.parent / "scripts"))

import openai_client  # noqa: E402

MIN_KEYWORDS = 15
MAX_KEYWORDS = 30

SYSTEM_PROMPT = f"""You extract the keywords a recruiter or applicant-tracking system would look for
in an application to this job posting.

Rules:
1. Return {MIN_KEYWORDS} to {MAX_KEYWORDS} keywords: skills, tools, languages, frameworks, domain terms
   and responsibilities that the posting actually names.
2. Use the posting's own wording, in its own spelling. Short phrases (1-3 words), no sentences.
3. Most important first: must-haves before nice-to-haves.
4. No duplicates, no generic filler like "team player" unless the posting stresses it."""

SCHEMA = {
    "type": "object",
    "properties": {"keywords": {"type": "array", "items": {"type": "string"}}},
    "required": ["keywords"],
    "additionalProperties": False,
}


def clean_keywords(raw: list) -> list[str]:
    seen = set()
    keywords = []
    for item in raw:
        keyword = " ".join(str(item).split())
        if keyword and keyword.lower() not in seen:
            seen.add(keyword.lower())
            keywords.append(keyword)
    return keywords[:MAX_KEYWORDS]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Draft 15-30 keywords from a job posting.")
    parser.add_argument("--posting", required=True, help="posting text file")
    parser.add_argument("--out", required=True, help="where to write the keywords JSON")
    args = parser.parse_args(argv)

    posting = Path(args.posting)
    if not posting.exists():
        print(f"error: {posting} not found", file=sys.stderr)
        return 1

    try:
        result = openai_client.structured_call(
            "draft_keywords",
            SYSTEM_PROMPT,
            "Job posting:\n\n" + posting.read_text(encoding="utf-8"),
            SCHEMA,
            model_env="FACTS_MODEL",
        )
    except openai_client.ModelError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    keywords = clean_keywords(result.get("keywords", []))
    if len(keywords) < MIN_KEYWORDS:
        print(f"warning: only {len(keywords)} keywords; add more by hand", file=sys.stderr)

    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({"keywords": keywords}, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {len(keywords)} keywords to {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
