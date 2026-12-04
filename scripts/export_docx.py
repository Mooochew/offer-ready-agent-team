"""Convert a markdown file to .docx with pandoc.

  export_docx.py <md> <docx>

Uses the pandoc bundled with pypandoc_binary, or pandoc on PATH.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def pandoc_path() -> str | None:
    try:
        import pypandoc

        return pypandoc.get_pandoc_path()
    except (ImportError, OSError):
        return shutil.which("pandoc")


def export(markdown: Path, docx: Path) -> None:
    pandoc = pandoc_path()
    if not pandoc:
        raise RuntimeError("pandoc not found: pip install pypandoc_binary, or install pandoc")
    docx.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [pandoc, str(markdown), "--from", "markdown", "--to", "docx", "--output", str(docx)],
        check=True,
        capture_output=True,
        text=True,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Convert markdown to .docx with pandoc.")
    parser.add_argument("md", help="markdown input")
    parser.add_argument("docx", help="docx output")
    args = parser.parse_args(argv)

    source = Path(args.md)
    if not source.exists():
        print(f"error: {source} not found", file=sys.stderr)
        return 1
    try:
        export(source, Path(args.docx))
    except (RuntimeError, subprocess.CalledProcessError) as error:
        detail = getattr(error, "stderr", "") or str(error)
        print(f"error: {detail}", file=sys.stderr)
        return 1
    print(f"wrote {args.docx}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
