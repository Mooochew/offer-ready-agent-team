"""Check that every claim unit cites the fact bank, and that every cited ID exists.

  check_citations.py <dir> [--facts <fact_bank.md>] [--json]

Claim units (PLAN.md "Grounding"; the Writer, Hiring Manager and evaluator use the same rule):
- resume.md:        every bullet line ("- " or "* ") and every role heading ("### Title, Employer | Dates")
- cover_letter.md:  every sentence, except the greeting and the sign-off
- outreach.md:      every sentence, except greetings and sign-offs
- star_answers.md:  every sentence of each answer (headings, i.e. the questions, excluded)

A citation is [F##] (several may follow each other: [F06][F07]). It may sit before or right
after the sentence's final punctuation. Headings, blank lines and changelog.md are not claims.
The fact bank defaults to profile/fact_bank.md in the nearest parent folder. Exits 1 on any
missing or unknown citation.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

CITATION = re.compile(r"\[(F\d{2,})\]")
FACT_LINE = re.compile(r"^(F\d{2,})\s")
BULLET = re.compile(r"^\s*[-*]\s+(.*)$")
ROLE_HEADING = re.compile(r"^###\s+(.*)$")
SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[*])")
GREETING = re.compile(r"^(dear|hi|hello|hey|greetings|good (morning|afternoon|evening))\b.*[,:!]?$", re.IGNORECASE)
SIGN_OFF = re.compile(
    r"^(sincerely|best|best regards|regards|kind regards|warm regards|warmly|thank you|thanks|"
    r"many thanks|cheers|respectfully|all the best|yours truly|yours sincerely)\b[^.!?]*[,!]?$",
    re.IGNORECASE,
)
LABEL_PREFIX = re.compile(r"^\**(situation|task|action|result)\**\s*:\**\s*", re.IGNORECASE)

CLAIM_FILES = {
    "resume.md": "resume",
    "cover_letter.md": "letter",
    "outreach.md": "letter",
    "star_answers.md": "sentences",
}


@dataclass
class ClaimUnit:
    file: str
    line: int
    text: str

    @property
    def citations(self) -> list[str]:
        return CITATION.findall(self.text)


def strip_markdown(text: str) -> str:
    return text.replace("**", "").replace("__", "").strip()


def split_sentences(text: str) -> list[str]:
    """Split on sentence ends; a piece that starts with a citation belongs to the sentence before it."""
    pieces = [piece.strip() for piece in SENTENCE_BREAK.split(text) if piece.strip()]
    sentences: list[str] = []
    for piece in pieces:
        if sentences and (piece.startswith("[F") and CITATION.match(piece)):
            leading = re.match(r"^((?:\[F\d{2,}\])+)\s*(.*)$", piece)
            sentences[-1] += " " + leading.group(1)
            if leading.group(2):
                sentences.append(leading.group(2))
        else:
            sentences.append(piece)
    return [sentence for sentence in sentences if re.search(r"[A-Za-z0-9]", CITATION.sub("", sentence))]


def paragraphs(lines: list[str]) -> list[tuple[int, str]]:
    """(first line number, text) per paragraph, skipping headings and horizontal rules."""
    result: list[tuple[int, str]] = []
    current: list[str] = []
    start = 0
    for number, raw in enumerate(lines, start=1):
        line = raw.strip()
        if not line or line.startswith("#") or re.fullmatch(r"[-*_]{3,}", line):
            if current:
                result.append((start, " ".join(current)))
                current = []
            continue
        bullet = BULLET.match(raw)
        if bullet:
            if current:
                result.append((start, " ".join(current)))
                current = []
            result.append((number, bullet.group(1).strip()))
            continue
        if not current:
            start = number
        current.append(line)
    if current:
        result.append((start, " ".join(current)))
    return result


def resume_units(name: str, lines: list[str]) -> list[ClaimUnit]:
    """Bullets, plus role headings: a title, employer and dates are claims too, so they need a citation."""
    units = []
    for number, raw in enumerate(lines, start=1):
        match = BULLET.match(raw) or ROLE_HEADING.match(raw.strip())
        if match and match.group(1).strip():
            units.append(ClaimUnit(name, number, match.group(1).strip()))
    return units


def letter_units(name: str, lines: list[str]) -> list[ClaimUnit]:
    """Sentences, minus greeting lines and everything from a sign-off line onward in each section."""
    units = []
    signed_off = False
    for number, raw in enumerate(lines, start=1):
        line = strip_markdown(raw)
        if raw.strip().startswith("#"):
            signed_off = False  # a new section (e.g. the follow-up message) starts fresh
            continue
        if not line:
            continue
        if signed_off:
            continue
        if GREETING.match(line) and len(line.split()) <= 8 and not CITATION.search(line):
            continue
        if SIGN_OFF.match(line) and len(line.split()) <= 6 and not CITATION.search(line):
            signed_off = True
            continue
        bullet = BULLET.match(raw)
        content = bullet.group(1) if bullet else line
        for sentence in split_sentences(strip_markdown(content)):
            units.append(ClaimUnit(name, number, sentence))
    return units


def sentence_units(name: str, lines: list[str]) -> list[ClaimUnit]:
    units = []
    for number, text in paragraphs(lines):
        content = LABEL_PREFIX.sub("", strip_markdown(text))
        for piece in re.split(r"\s(?=\**(?:Situation|Task|Action|Result)\**\s*:)", content):
            piece = LABEL_PREFIX.sub("", strip_markdown(piece))
            for sentence in split_sentences(piece):
                units.append(ClaimUnit(name, number, sentence))
    return units


def claim_units(path: Path) -> list[ClaimUnit]:
    kind = CLAIM_FILES.get(path.name)
    if kind is None:
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    if kind == "resume":
        return resume_units(path.name, lines)
    if kind == "letter":
        return letter_units(path.name, lines)
    return sentence_units(path.name, lines)


def fact_ids(fact_bank: Path) -> set[str]:
    ids = set()
    for line in fact_bank.read_text(encoding="utf-8").splitlines():
        match = FACT_LINE.match(line)
        if match:
            ids.add(match.group(1))
    return ids


def find_fact_bank(start: Path) -> Path | None:
    for folder in [start, *start.parents]:
        candidate = folder / "profile" / "fact_bank.md"
        if candidate.exists():
            return candidate
    return None


def check(folder: Path, known_ids: set[str]) -> dict:
    missing: list[dict] = []
    unknown: list[dict] = []
    total = 0
    for name in CLAIM_FILES:
        path = folder / name
        if not path.exists():
            continue
        for unit in claim_units(path):
            total += 1
            if not unit.citations:
                missing.append({"file": unit.file, "line": unit.line, "text": unit.text})
            bad = [fact_id for fact_id in unit.citations if fact_id not in known_ids]
            if bad:
                unknown.append({"file": unit.file, "line": unit.line, "ids": bad, "text": unit.text})
    cited = total - len(missing)
    return {
        "units": total,
        "cited": cited,
        "coverage": (cited / total) if total else 1.0,
        "missing": missing,
        "unknown": unknown,
        "ok": not missing and not unknown,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check [F##] citations on every claim unit.")
    parser.add_argument("dir", help="folder holding resume.md, cover_letter.md, outreach.md, star_answers.md")
    parser.add_argument("--facts", help="fact_bank.md (default: nearest profile/fact_bank.md above <dir>)")
    parser.add_argument("--json", action="store_true", help="print the full report as JSON")
    args = parser.parse_args(argv)

    folder = Path(args.dir)
    if not folder.is_dir():
        print(f"error: {folder} is not a folder", file=sys.stderr)
        return 1
    fact_bank = Path(args.facts) if args.facts else find_fact_bank(folder.absolute())
    if fact_bank is None or not fact_bank.exists():
        print("error: fact bank not found; pass --facts", file=sys.stderr)
        return 1

    report = check(folder, fact_ids(fact_bank))
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for item in report["missing"]:
            print(f"NO CITATION  {item['file']}:{item['line']}  {item['text'][:100]}")
        for item in report["unknown"]:
            print(f"UNKNOWN ID   {item['file']}:{item['line']}  {', '.join(item['ids'])}  {item['text'][:80]}")
        print(f"{report['cited']}/{report['units']} claim units cited; "
              f"{len(report['missing'])} missing, {len(report['unknown'])} with unknown IDs")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
