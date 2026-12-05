"""Make a shareable copy of a job and its evaluation data with contact details stripped.

  redact_job.py <slug> [--force]

Copies jobs/<slug>/ to jobs/<slug>-public/ and eval_data/<slug>/ to eval_data/<slug>-public/.

- Every text file (any file that decodes as UTF-8: .md, .json, .txt, .py, .csv, logs, ...)
  has email addresses, phone numbers and street addresses replaced with [email], [phone]
  and [address]. Python files are included because the Coach's solutions and tests are
  free text too. JSON is parsed, redacted string by string (keys too) and written back, so
  it still parses.
- Every .docx is rebuilt from the redacted markdown next to it (same name, .md). A .docx
  without one is dropped and reported; no .docx is ever copied as-is.
- Other binary files (PDF, images, office files; a PDF counts as binary even when its bytes
  are ASCII) cannot be redacted reliably, so they are dropped and reported.
- Caches and junk (__pycache__, .pytest_cache, *.pyc, tmp folders, *.tmp, Word lock
  files) and links are skipped.
- Appends .gitignore exceptions for exactly the public folders it wrote (idempotent).
- Self-check: re-scans both public copies (text files and the text inside every .docx)
  with the review checklist's email/phone pattern and the address pattern; exit 1 if
  anything remains.

Patterns and their known gaps:
- email: the checklist's pattern, name@domain.tld. Misses obfuscated forms ("name at
  domain dot com").
- phone: the checklist's pattern (3 digits, separator, 3 digits, separator, 4 digits,
  optional parentheses around the area code), plus an optional country prefix (+1, +44,
  "1-") and an optional missing separator after "(555)". Misses unseparated 10-digit runs
  (5550142290) and non-NANP layouts such as "020 7946 0958". Any digit run shaped like
  ddd-ddd-dddd is redacted even in code, since the self-check would flag it anyway.
- address: a house number, one to four capitalized (or numbered, "42nd") name words and
  a US street suffix (Street/St, Avenue/Ave, Road/Rd, Boulevard/Blvd, Lane/Ln, Drive/Dr,
  Way, Court/Ct, Place/Pl, Terrace/Ter, Circle/Cir, Parkway/Pkwy, Highway/Hwy), with an
  optional unit (Apt/Suite/Ste/Unit/#) and an optional ", City, ST 12345" tail; also PO
  boxes. Case-sensitive and single-line on purpose, so "85 pytest unit tests" or
  "40 minutes to 12 minutes" never match. Misses lowercase or unlisted suffixes, street
  names without a number, non-US formats, and a bare "City, ST" (kept: not private).
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import common  # noqa: E402
import export_docx  # noqa: E402
import make_sandbox  # noqa: E402  (safe_rmtree and is_link: never follow links)

PUBLIC_SUFFIX = "-public"

# The review checklist's grep (docs/agent-plans/phase-6.md), used verbatim for the self-check.
CHECKLIST_PATTERN = re.compile(
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}|\(?[0-9]{3}\)?[-. ][0-9]{3}[-. ][0-9]{4}"
)

EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

# A superset of the checklist's phone half, so the self-check can never trip on a number
# the redactor left alone. No word boundaries, matching grep.
PHONE_PATTERN = re.compile(
    r"(?:\+\d{1,3}[-. ]?|(?<![\w+])1[-. ])?\(?[0-9]{3}\)?[-. ]?[0-9]{3}[-. ][0-9]{4}(?![0-9])"
    r"|\(?[0-9]{3}\)?[-. ][0-9]{3}[-. ][0-9]{4}"
)

STREET_SUFFIXES = (
    "Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Lane|Ln|Drive|Dr|Way|Court|Ct|Place|Pl"
    "|Terrace|Ter|Circle|Cir|Parkway|Pkwy|Highway|Hwy"
)
ADDRESS_PATTERN = re.compile(
    r"(?<![\w.])\d{1,6}[ \t]+"
    r"(?:[A-Z0-9][A-Za-z0-9'-]*\.?[ \t]+){1,4}"
    rf"(?:{STREET_SUFFIXES})\b\.?"
    r"(?:,?[ \t]*(?:Apt|Apartment|Suite|Ste|Unit|#)\.?[ \t]*#?[A-Za-z0-9-]+)?"
    r"(?:,[ \t]*[A-Z][A-Za-z .'-]*,[ \t]*[A-Z]{2}[ \t]+\d{5}(?:-\d{4})?)?"
    r"|\bP\.?[ \t]?O\.?[ \t]+Box[ \t]+\d+"
)

# Order matters: addresses first (a ZIP+4 tail is not a phone), then emails, then phones.
REDACTIONS = [
    ("address", ADDRESS_PATTERN, "[address]"),
    ("email", EMAIL_PATTERN, "[email]"),
    ("phone", PHONE_PATTERN, "[phone]"),
]

JUNK_DIRS = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "node_modules", "tmp", ".tmp", "temp"}
JUNK_SUFFIXES = {".pyc", ".pyo", ".tmp"}
JUNK_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini"}

# Formats that may decode as UTF-8 but whose text can be split or encoded inside (a PDF's
# content streams), so a text pass cannot be trusted: always treated as binary.
BINARY_SUFFIXES = {".docx", ".doc", ".pdf", ".rtf", ".odt", ".xlsx", ".pptx", ".zip", ".png", ".jpg", ".jpeg", ".gif", ".svg"}


class Report:
    def __init__(self):
        self.counts = {kind: 0 for kind, _, _ in REDACTIONS}
        self.files_changed: list[str] = []
        self.docx_rebuilt: list[str] = []
        self.dropped: list[str] = []
        self.skipped: list[str] = []


# ---------------------------------------------------------------- redaction

def redact_text(text: str, counts: dict) -> str:
    for kind, pattern, placeholder in REDACTIONS:
        text, replaced = pattern.subn(placeholder, text)
        counts[kind] += replaced
    return text


def redact_json_value(value, counts: dict):
    if isinstance(value, str):
        return redact_text(value, counts)
    if isinstance(value, list):
        return [redact_json_value(item, counts) for item in value]
    if isinstance(value, dict):
        return {redact_text(key, counts): redact_json_value(item, counts) for key, item in value.items()}
    return value


def decode_text(path: Path) -> str | None:
    """The file's text if it is a UTF-8 text file, else None (treated as binary)."""
    if path.suffix.lower() in BINARY_SUFFIXES:
        return None
    data = path.read_bytes()
    if b"\x00" in data:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def redact_file(path: Path, text: str, report: Report, label: str) -> None:
    counts = {kind: 0 for kind in report.counts}

    redacted = None
    if path.suffix.lower() == ".json":
        # Redact parsed strings, not raw text: a raw pass could eat the "n" of an escaped
        # "\n" before an email and leave an invalid "\[email]" escape behind.
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            data = None
        if data is not None:
            new_data = redact_json_value(data, counts)
            if any(counts.values()):
                redacted = json.dumps(new_data, indent=2, ensure_ascii=False) + "\n"
            else:
                redacted = text
    if redacted is None:
        redacted = redact_text(text, counts)

    if any(counts.values()):
        path.write_bytes(redacted.encode("utf-8"))
        report.files_changed.append(label)
        for kind, count in counts.items():
            report.counts[kind] += count


# ---------------------------------------------------------------- copying

def is_junk(path: Path) -> bool:
    if path.is_dir():
        return path.name in JUNK_DIRS
    return path.suffix.lower() in JUNK_SUFFIXES or path.name in JUNK_NAMES or path.name.startswith("~$")


def copy_clean(source: Path, target: Path, report: Report, label: str) -> None:
    """Copy source to target, skipping links, caches and junk."""
    target.mkdir(parents=True, exist_ok=True)
    for entry in sorted(source.iterdir()):
        entry_label = f"{label}/{entry.name}"
        if make_sandbox.is_link(entry) or is_junk(entry):
            report.skipped.append(entry_label)
            continue
        if entry.is_dir():
            copy_clean(entry, target / entry.name, report, entry_label)
        else:
            shutil.copy2(entry, target / entry.name)


def redact_tree(root: Path, report: Report, label: str) -> None:
    """Redact every text file in place, then rebuild or drop every binary file."""
    binaries = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        relative = f"{label}/{path.relative_to(root).as_posix()}"
        text = decode_text(path)
        if text is None:
            binaries.append((path, relative))
        else:
            redact_file(path, text, report, relative)

    # Text first, so each .docx is rebuilt from markdown that is already redacted.
    for path, relative in binaries:
        markdown = path.with_suffix(".md")
        path.unlink()
        if path.suffix.lower() == ".docx" and markdown.exists():
            export_docx.export(markdown, path)
            report.docx_rebuilt.append(relative)
        else:
            reason = "no markdown source" if path.suffix.lower() == ".docx" else "binary, cannot redact"
            report.dropped.append(f"{relative} ({reason})")


# ---------------------------------------------------------------- self-check

def docx_text(path: Path) -> str:
    """The visible text of a .docx, one paragraph per line (runs joined, so split text is caught)."""
    with zipfile.ZipFile(path) as archive:
        parts = [name for name in archive.namelist() if name.endswith(".xml")]
        xml = "\n".join(archive.read(name).decode("utf-8") for name in parts)
    paragraphs = re.split(r"</w:p>", xml)
    lines = ["".join(re.findall(r"<w:t(?:\s[^>]*)?>([^<]*)</w:t>", paragraph)) for paragraph in paragraphs]
    # Metadata (docProps/core.xml: title, author) lives outside <w:t>, so scan bare text too.
    bare = re.sub(r"<[^>]+>", "\n", xml)
    return "\n".join(lines) + "\n" + bare


def scan_for_leftovers(root: Path) -> list[str]:
    leftovers = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        text = docx_text(path) if path.suffix.lower() == ".docx" else decode_text(path)
        if text is None:
            leftovers.append(f"{path}: binary file left in the public copy")
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            # Report where and what kind, never the value itself.
            if CHECKLIST_PATTERN.search(line):
                leftovers.append(f"{path}:{number}: email or phone")
            elif ADDRESS_PATTERN.search(line):
                leftovers.append(f"{path}:{number}: address")
    return leftovers


# ---------------------------------------------------------------- .gitignore

GITIGNORE_HEADER = "# Redacted public copies (scripts/redact_job.py)"


def gitignore_lines(public_folders: list[Path]) -> list[str]:
    """Anchored negations: /jobs/* ignores each child of jobs/, so re-including the child
    folder itself un-ignores everything under it (jobs/ itself is never ignored)."""
    root = common.repo_root()
    return [f"!/{folder.relative_to(root).as_posix()}/" for folder in public_folders]


def add_gitignore_exceptions(public_folders: list[Path]) -> list[str]:
    path = common.repo_root() / ".gitignore"
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    present = {line.strip() for line in existing.splitlines()}

    missing = [line for line in gitignore_lines(public_folders) if line not in present]
    if not missing:
        return []

    additions = []
    if GITIGNORE_HEADER not in present:
        additions.append(GITIGNORE_HEADER)
    additions += missing

    # Appended at the end, so the negations come after the /jobs/* and /eval_data/* rules.
    prefix = "" if not existing or existing.endswith("\n") else "\n"
    if GITIGNORE_HEADER not in present and existing.strip():
        prefix += "\n"
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(prefix + "\n".join(additions) + "\n")
    return missing


# ---------------------------------------------------------------- main

def redact_job(slug: str, force: bool) -> int:
    if slug.endswith(PUBLIC_SUFFIX):
        print(f"error: {slug} is already a public copy", file=sys.stderr)
        return 1

    job_source = common.job_dir(slug)
    eval_source = common.eval_dir(slug)
    if not job_source.is_dir():
        print(f"error: job {slug} not found at {job_source}", file=sys.stderr)
        return 1

    pairs = [(job_source, common.job_dir(slug + PUBLIC_SUFFIX))]
    if eval_source.is_dir():
        pairs.append((eval_source, common.eval_dir(slug + PUBLIC_SUFFIX)))
    else:
        print(f"note: no eval_data for {slug}; only the job is copied")

    existing = [target for _, target in pairs if target.exists()]
    if existing and not force:
        names = ", ".join(str(target) for target in existing)
        print(f"error: {names} already exists; pass --force to replace it", file=sys.stderr)
        return 1
    for target in existing:
        make_sandbox.safe_rmtree(target)

    report = Report()
    root = common.repo_root()
    for source, target in pairs:
        label = target.relative_to(root).as_posix()
        copy_clean(source, target, report, label)
        redact_tree(target, report, label)

    added = add_gitignore_exceptions([target for _, target in pairs])

    print(f"redacted: {report.counts['email']} email, {report.counts['phone']} phone, {report.counts['address']} address")
    for label in report.files_changed:
        print(f"  changed {label}")
    for label in report.docx_rebuilt:
        print(f"  rebuilt {label}")
    for label in report.dropped:
        print(f"  dropped {label}")
    if report.skipped:
        print(f"skipped {len(report.skipped)} cache, junk or link entries")
    for line in added:
        print(f".gitignore: added {line}")
    if not added:
        print(".gitignore: exceptions already present")

    leftovers = []
    for _, target in pairs:
        leftovers += scan_for_leftovers(target)
    if leftovers:
        print("self-check FAILED: contact details remain:", file=sys.stderr)
        for line in leftovers:
            print(f"  {line}", file=sys.stderr)
        return 1
    print("self-check: ok, no email, phone or address left in " + ", ".join(t.relative_to(root).as_posix() for _, t in pairs))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Copy a job and its eval_data to <slug>-public with email, phone and street address stripped."
    )
    parser.add_argument("slug", help="the job to copy")
    parser.add_argument("--force", action="store_true", help="replace existing -public folders")
    args = parser.parse_args(argv)

    try:
        common.validate_slug(args.slug)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    try:
        return redact_job(args.slug, args.force)
    except (RuntimeError, OSError, subprocess.CalledProcessError) as error:
        detail = getattr(error, "stderr", "") or str(error)
        print(f"error: {detail}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
