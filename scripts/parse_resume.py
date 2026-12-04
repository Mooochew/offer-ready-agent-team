"""Extract resume text into profile/resume.md.

Usage:
  parse_resume.py <file.pdf|file.docx|file.md|file.txt>
  parse_resume.py --text <file>      pasted text (the fallback for PDFs that parse badly)

Whitespace is normalized (runs of spaces collapsed, trailing spaces and extra blank lines
removed) but line breaks and headings are kept.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import common  # noqa: E402


def extract_pdf(path: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    pages = [page.extract_text() or "" for page in reader.pages]
    return "\n\n".join(pages)


def extract_docx(path: Path) -> str:
    import docx

    document = docx.Document(str(path))
    lines = []
    for paragraph in document.paragraphs:
        text = paragraph.text
        style = (paragraph.style.name or "").lower() if paragraph.style is not None else ""
        heading = re.match(r"heading (\d)", style)
        if heading and text.strip():
            lines.append("#" * int(heading.group(1)) + " " + text.strip())
            continue
        if style == "title" and text.strip():
            lines.append("# " + text.strip())
            continue
        if "list" in style and text.strip():
            lines.append("- " + text.strip())
            continue
        lines.append(text)
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                lines.append(" | ".join(cells))
    return "\n".join(lines)


def normalize(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace(" ", " ").replace("\t", " ").replace("​", "")
    lines = [re.sub(r" {2,}", " ", line).strip() for line in text.split("\n")]
    cleaned = "\n".join(lines)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip() + "\n"


def extract(path: Path, as_text: bool) -> str:
    if as_text:
        return path.read_text(encoding="utf-8", errors="replace")
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return extract_pdf(path)
    if suffix == ".docx":
        return extract_docx(path)
    if suffix in (".md", ".txt"):
        return path.read_text(encoding="utf-8", errors="replace")
    raise SystemExit(f"unsupported file type {suffix}: use PDF, DOCX, or --text")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Extract resume text into profile/resume.md.")
    parser.add_argument("file", nargs="?", help="resume PDF, DOCX, MD or TXT")
    parser.add_argument("--text", metavar="FILE", help="use pasted plain text from FILE instead")
    args = parser.parse_args(argv)

    if bool(args.file) == bool(args.text):
        parser.error("give exactly one of <file> or --text <file>")

    source = Path(args.text or args.file)
    if not source.exists():
        print(f"error: {source} not found", file=sys.stderr)
        return 1

    text = normalize(extract(source, as_text=bool(args.text)))
    if len(text.strip()) < 50:
        print("error: extracted text is nearly empty; try --text with pasted text", file=sys.stderr)
        return 1

    output = common.profile_dir() / "resume.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text, encoding="utf-8")
    print(f"wrote {output.relative_to(common.repo_root())} ({len(text.split())} words)")
    print("check it reads in order; two-column PDFs can scramble. If so, rerun with --text.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
