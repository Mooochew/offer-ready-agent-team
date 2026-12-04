"""Regenerate the binary and derived fixtures from resume_sample.md (all invented data).

  python tests/fixtures/build_fixtures.py

Writes resume_sample.docx, resume_sample.pdf and fact_bank_sample.json next to this file.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

FIXTURES = Path(__file__).resolve().parent
sys.path.insert(0, str(FIXTURES.parent.parent / "scripts"))

import profile_lib  # noqa: E402


def resume_lines() -> list[str]:
    return (FIXTURES / "resume_sample.md").read_text(encoding="utf-8").splitlines()


def build_docx(path: Path) -> None:
    import docx

    document = docx.Document()
    for line in resume_lines():
        if line.startswith("### "):
            document.add_heading(line[4:], level=3)
        elif line.startswith("## "):
            document.add_heading(line[3:], level=2)
        elif line.startswith("# "):
            document.add_heading(line[2:], level=1)
        elif line.startswith("- "):
            document.add_paragraph(line[2:], style="List Bullet")
        elif line.strip():
            document.add_paragraph(line)
    document.save(str(path))


def pdf_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_pdf(path: Path) -> None:
    """A minimal one-page PDF with real text objects, written by hand (no PDF library needed)."""
    text_lines = [line.lstrip("#").strip() for line in resume_lines()]
    stream_parts = ["BT", "/F1 10 Tf", "14 TL", "50 760 Td"]
    for line in text_lines:
        stream_parts.append(f"({pdf_escape(line)}) Tj T*")
    stream_parts.append("ET")
    stream = "\n".join(stream_parts).encode("latin-1")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
    ]

    output = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(output))
        output += f"{number} 0 obj\n".encode() + body + b"\nendobj\n"
    xref_offset = len(output)
    output += f"xref\n0 {len(objects) + 1}\n".encode()
    output += b"0000000000 65535 f \n"
    for offset in offsets:
        output += f"{offset:010d} 00000 n \n".encode()
    output += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF\n".encode()
    path.write_bytes(bytes(output))


def build_fact_bank(path: Path) -> None:
    """The sandbox's approved fact bank: the canned draft minus its deliberately bad fact."""
    drafted = json.loads((FIXTURES / "model_outputs" / "draft_facts.json").read_text(encoding="utf-8"))["facts"]
    resume_text = (FIXTURES / "resume_sample.md").read_text(encoding="utf-8")
    good = [item for item in drafted if profile_lib.quote_in_resume(item["source"], resume_text)]
    bank = profile_lib.build_bank(good, resume_text)
    bank["facts"].append(
        {
            "id": f"F{bank['next_id']:02d}",
            "text": "STAR material: at Northwind, found that the batch job re-queried carrier rates per row; "
            "proposed bulk loads to the team lead, implemented them over two weeks, and the 95 to 22 minute "
            "speedup let the team move the job from nightly to hourly.",
            "source": profile_lib.ADDED_SOURCE,
            "verified": True,
            "status": "added",
        }
    )
    bank["next_id"] += 1
    path.write_text(json.dumps(bank, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    build_docx(FIXTURES / "resume_sample.docx")
    build_pdf(FIXTURES / "resume_sample.pdf")
    build_fact_bank(FIXTURES / "fact_bank_sample.json")
    print("fixtures rebuilt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
