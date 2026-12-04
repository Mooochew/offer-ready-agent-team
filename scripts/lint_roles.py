"""Lint the team's role files against the template and the output contract.

  lint_roles.py

Checks each of team/roles/{manager,analyst,writer,coach,hiring_manager,code_qa}.md for:
- a techniques HTML comment at the top;
- every heading of team/templates/role.md (Job, Inputs, Outputs, Quality bar, Process,
  Examples, Done checklist), and at least 3 Done checklist items;
- an Outputs section naming the role's paths (PLAN.md "Roles");
- no path outside the job folder except team/ and scripts/;
- no mention of the showcase or third-posting company (names from the gitignored
  postings/companies.txt, one per line);
- length under about 150 lines (warning over 150, error over 170).
Also checks that team/PROTOCOL.md and the templates exist. Exits 1 on any error.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import common  # noqa: E402

EXPECTED_OUTPUTS = {
    "manager": ["tasks/", "final/", "summary.md"],
    "analyst": ["outputs/analyst/requirements_map.md"],
    "writer": ["outputs/writer/", "resume.md", "cover_letter.md", "outreach.md", "star_answers.md", "changelog.md"],
    "coach": ["outputs/coach/", "problems/pNN.md", "solutions/pNN.py", "tests/test_pNN.py", "questions.md", "cheat_sheet.md"],
    "hiring_manager": ["reviews/R-"],
    "code_qa": ["reviews/R-", "reviews/qa_tests/"],
}

# Path prefixes a role file may mention: the job folder's own layout, plus team/ and scripts/.
ALLOWED_PREFIXES = (
    "team/", "scripts/", "jobs/<slug>/", "jobs/", "outputs/", "reviews/", "tasks/", "profile/", "final/",
    "problems/", "solutions/", "tests/", "request.md", "posting.md", "company_notes.md",
)
FORBIDDEN_PATTERNS = [
    (re.compile(r"\beval_data\b"), "mentions eval_data (the team must never see evaluation data)"),
    (re.compile(r"(?<![\w/])(?:baseline|eval)/"), "mentions baseline/ or eval/ (outside the job folder)"),
    (re.compile(r"\.\./"), "uses ../ (paths must stay inside the job folder)"),
    (re.compile(r"(?:^|[\s`(])(?:[A-Za-z]:[\\/]|~/|/home/|/tmp/|/mnt/)"), "uses an absolute path"),
]
PATH_TOKEN = re.compile(r"`([^`\s]*/[^`\s]*)`")
LINE_WARN = 150
LINE_ERROR = 170
MIN_DONE_ITEMS = 3


def template_headings() -> list[str]:
    template = common.team_dir() / "templates" / "role.md"
    return re.findall(r"^## (.+)$", template.read_text(encoding="utf-8"), flags=re.MULTILINE)


def sections(text: str) -> dict[str, str]:
    found: dict[str, str] = {}
    current = None
    for line in text.splitlines():
        heading = re.match(r"^## (.+)$", line)
        if heading:
            current = heading.group(1).strip()
            found[current] = ""
        elif current:
            found[current] += line + "\n"
    return found


def company_names() -> list[str]:
    path = common.repo_root() / "postings" / "companies.txt"
    if not path.exists():
        return []
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip() and not line.startswith("#")]


def lint_role(role: str, headings: list[str], companies: list[str]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    path = common.team_dir() / "roles" / f"{role}.md"
    if not path.exists():
        return [f"{role}: team/roles/{role}.md is missing"], []
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()

    if not re.match(r"^<!--\s*Techniques:.+-->", text.strip(), flags=re.DOTALL):
        errors.append(f"{role}: no '<!-- Techniques: ... -->' comment at the top")

    found = sections(text)
    for heading in headings:
        if heading not in found:
            errors.append(f"{role}: missing heading '## {heading}'")

    done_items = re.findall(r"^- \[ \] .+", found.get("Done checklist", ""), flags=re.MULTILINE)
    if len(done_items) < MIN_DONE_ITEMS:
        errors.append(f"{role}: Done checklist has {len(done_items)} items (need {MIN_DONE_ITEMS}+ '- [ ]' lines)")

    outputs_text = found.get("Outputs", "")
    for expected in EXPECTED_OUTPUTS[role]:
        if expected not in outputs_text:
            errors.append(f"{role}: Outputs section doesn't name {expected}")

    for number, line in enumerate(lines, start=1):
        for pattern, message in FORBIDDEN_PATTERNS:
            if pattern.search(line):
                errors.append(f"{role}:{number}: {message}")
        for token in PATH_TOKEN.findall(line):
            candidate = token.lstrip("(").split("::")[0]
            if candidate.startswith(("http://", "https://")):
                continue
            if not candidate.startswith(ALLOWED_PREFIXES) and not re.match(r"^R-T0\d", candidate):
                errors.append(f"{role}:{number}: path `{token}` is outside the job folder, team/ and scripts/")

    lowered = text.lower()
    for company in companies:
        if company.lower() in lowered:
            errors.append(f"{role}: mentions a held-out company name (from postings/companies.txt)")

    if len(lines) > LINE_ERROR:
        errors.append(f"{role}: {len(lines)} lines (keep it under about {LINE_WARN})")
    elif len(lines) > LINE_WARN:
        warnings.append(f"{role}: {len(lines)} lines (aim for under {LINE_WARN})")
    return errors, warnings


def lint_all() -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    for required in ("PROTOCOL.md", "templates/role.md", "templates/task.md", "templates/review.md"):
        if not (common.team_dir() / required).exists():
            errors.append(f"team/{required} is missing")
    if errors:
        return errors, warnings

    companies = company_names()
    if not companies:
        warnings.append("postings/companies.txt missing or empty: the held-out company check was skipped")
    headings = template_headings()
    for role in common.ROLES:
        role_errors, role_warnings = lint_role(role, headings, companies)
        errors += role_errors
        warnings += role_warnings
    return errors, warnings


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description="Lint team/roles/*.md against the template and output contract.").parse_args(argv)
    errors, warnings = lint_all()
    for warning in warnings:
        print(f"warning: {warning}")
    for error in errors:
        print(f"error: {error}")
    if errors:
        print(f"{len(errors)} error(s)")
        return 1
    print(f"all {len(common.ROLES)} role files pass")
    return 0


if __name__ == "__main__":
    sys.exit(main())
