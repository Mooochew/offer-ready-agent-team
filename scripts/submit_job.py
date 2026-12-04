"""Create a job folder from a posting and hand it to the Career Manager.

  submit_job.py --posting <file> [--url URL] [--notes <file>] [--mode full|short]
                [--keywords <file>] [--company NAME] [--role TITLE] [--origin ui|cli] [--no-nudge]

Refuses if the profile isn't approved or changed since approval, a job is ACTIVE, or (full
mode) --keywords is missing. Creates jobs/<slug>/ with posting.md, company_notes.md,
request.md and a frozen profile/ copy; freezes keywords and flags into eval_data/<slug>/
(the team never reads it); sets ACTIVE; logs the submit; then resets the Manager and sends
"New client job: jobs/<slug>/request.md" (skipped with --no-nudge).
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import common  # noqa: E402
import profile_lib  # noqa: E402

JOB_SUBFOLDERS = [
    "tasks",
    "outputs/analyst",
    "outputs/writer",
    "outputs/coach",
    "reviews/qa_tests",
    "final",
    "profile",
]


class Refused(Exception):
    pass


def guess_company_and_role(posting_text: str) -> tuple[str, str]:
    company = ""
    role = ""
    for line in posting_text.splitlines()[:40]:
        company_match = re.match(r"^\s*(?:company|employer|organization)\s*:\s*(.+)$", line, re.IGNORECASE)
        role_match = re.match(r"^\s*(?:title|role|position|job title)\s*:\s*(.+)$", line, re.IGNORECASE)
        if company_match and not company:
            company = company_match.group(1).strip()
        if role_match and not role:
            role = role_match.group(1).strip()
    if not role:
        for line in posting_text.splitlines():
            heading = re.match(r"^#+\s+(.+)$", line)
            if heading:
                role = heading.group(1).strip()
                break
    return company or "company", role or "role"


def load_keywords(path: Path) -> list[str]:
    if not path.exists():
        raise Refused(f"keywords file {path} not found")
    data = json.loads(path.read_text(encoding="utf-8"))
    keywords = data.get("keywords", []) if isinstance(data, dict) else data
    if not isinstance(keywords, list):
        raise Refused("keywords file must be a JSON list or {\"keywords\": [...]}")
    cleaned = [" ".join(str(keyword).split()) for keyword in keywords if str(keyword).strip()]
    if not cleaned:
        raise Refused("keywords file has no keywords")
    return cleaned


def render_request(slug: str, mode: str, company: str, role: str, origin: str, url: str | None) -> str:
    counts = common.MODE_COUNTS[mode]
    front = {
        "slug": slug,
        "mode": mode,
        "company": company,
        "role": role,
        "created": common.now_iso(),
        "origin": origin,
        "team_hash": common.team_hash(),
        "counts": counts,
    }
    deliverables = [
        f"- Tailored resume, at most {counts['resume_words_max']} words, keeping the resume's section order.",
        f"- Cover letter, at most {counts['cover_letter_words_max']} words.",
    ]
    if counts["outreach"]:
        deliverables.append(
            f"- LinkedIn connection note (at most {counts['linkedin_note_chars_max']} characters) and a follow-up message."
        )
    if counts["star_answers"]:
        deliverables.append(f"- {counts['star_answers']} STAR answers to likely interview questions.")
    deliverables.append(
        f"- {counts['problems']} Python practice problems on the role's topics, each with a solution and passing pytest tests."
    )
    if counts["questions"]:
        deliverables.append(f"- {counts['questions']} questions to ask the interviewer.")
    if counts["cheat_sheet"]:
        deliverables.append("- A one-page cheat sheet.")

    body = "\n".join(
        [
            f"# Client job: {role} at {company}",
            "",
            f"Mode: **{mode}**. The counts above are binding; every Done checklist reads them from here.",
            "",
            "## Inputs (in this job folder)",
            "- `posting.md`: the job posting" + (f" (reference URL: {url}, not scraped)" if url else ""),
            "- `company_notes.md`: optional notes about the company",
            "- `profile/resume.md` and `profile/fact_bank.md`: the client's frozen, approved profile",
            "",
            "## Deliverables",
            *deliverables,
            "",
            "Every claim cites the fact bank as [F##]. Nothing outside the fact bank may be claimed.",
            "",
        ]
    )
    return common.dump_front_matter(front, body)


def create_job(args) -> str:
    ok, reason = profile_lib.approval_status()
    if not ok:
        raise Refused(reason)

    active = common.read_active()
    if active:
        raise Refused(f"job {active} is active; wait for it to finish or cancel it")

    posting_path = Path(args.posting)
    if not posting_path.exists():
        raise Refused(f"posting {posting_path} not found")
    posting_text = posting_path.read_text(encoding="utf-8")
    if not posting_text.strip():
        raise Refused("posting is empty")

    keywords = None
    if args.keywords:
        keywords = load_keywords(Path(args.keywords))
    elif args.mode == "full":
        raise Refused("full mode needs --keywords (draft them with eval/draft_keywords.py, then edit)")

    notes_text = ""
    if args.notes:
        notes_path = Path(args.notes)
        if not notes_path.exists():
            raise Refused(f"notes {notes_path} not found")
        notes_text = notes_path.read_text(encoding="utf-8")

    guessed_company, guessed_role = guess_company_and_role(posting_text)
    company = args.company or guessed_company
    role = args.role or guessed_role
    slug = common.make_slug(company, role)

    job = common.job_dir(slug)
    for folder in JOB_SUBFOLDERS:
        (job / folder).mkdir(parents=True, exist_ok=True)

    (job / "posting.md").write_text(posting_text, encoding="utf-8")
    (job / "company_notes.md").write_text(
        notes_text if notes_text.strip() else "No company notes were provided.\n", encoding="utf-8"
    )
    (job / "request.md").write_text(
        render_request(slug, args.mode, company, role, args.origin, args.url), encoding="utf-8"
    )
    for name in ("resume.md", "fact_bank.md"):
        shutil.copy2(common.profile_dir() / name, job / "profile" / name)

    submitted_at = common.now_iso()
    common.write_job_state(
        slug,
        {"slug": slug, "status": "active", "mode": args.mode, "created": submitted_at, "origin": args.origin},
    )

    evaluation = common.eval_dir(slug)
    evaluation.mkdir(parents=True, exist_ok=True)
    common.write_json(
        evaluation / "keywords.json",
        {"keywords": keywords or [], "frozen_at": submitted_at},
    )
    common.write_json(
        evaluation / "meta.json",
        {
            "slug": slug,
            "mode": args.mode,
            "origin": args.origin,
            "url": args.url,
            "submitted_at": submitted_at,
            "showcase": False,
            "frozen": False,
            "scored": args.mode == "full",
        },
    )

    common.write_active(slug)
    common.append_log(slug, f"job submitted (origin: {args.origin}, mode: {args.mode})")
    return slug


def nudge_manager(slug: str) -> None:
    import nudge

    nudge.dispatch_line("manager", f"New client job: jobs/{slug}/request.md", reset=True)
    common.append_log(slug, "manager reset and nudged")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create a job folder from a posting and start the team.")
    parser.add_argument("--posting", required=True, help="posting text file")
    parser.add_argument("--url", help="posting URL, kept as a reference (not scraped)")
    parser.add_argument("--notes", help="company notes file")
    parser.add_argument("--mode", choices=["full", "short"], default="full")
    parser.add_argument("--keywords", help="edited keywords JSON (required in full mode)")
    parser.add_argument("--company", help="company name (default: from the posting)")
    parser.add_argument("--role", help="role title (default: from the posting)")
    parser.add_argument("--origin", choices=["ui", "cli"], default="cli", help="where the submit came from")
    parser.add_argument("--no-nudge", action="store_true", help="create the job but don't reset or nudge the Manager")
    args = parser.parse_args(argv)

    common.load_env()
    try:
        slug = create_job(args)
    except Refused as refusal:
        print(f"refused: {refusal}", file=sys.stderr)
        return 1

    print(f"created jobs/{slug}")
    print(slug)
    if args.no_nudge:
        return 0

    try:
        nudge_manager(slug)
    except Exception as error:  # the job exists either way; tell the user how to recover
        common.append_log(slug, f"manager nudge failed: {error}")
        print(f"error: job created but the Manager could not be nudged: {error}", file=sys.stderr)
        print(f"is the team launched? cancel with: cancel_job.py {slug}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
