"""Remove [F##] citations from a markdown file, or from every .md file in a folder.

  strip_citations.py <src> <dst>

A folder is copied recursively: .md files are stripped, other files are copied as they are.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

CITATIONS = re.compile(r"[ \t]*(?:\[F\d{2,}\])+")


def strip_text(text: str) -> str:
    stripped = CITATIONS.sub("", text)
    stripped = re.sub(r"[ \t]+([.,;:!?])", r"\1", stripped)
    return re.sub(r"[ \t]+$", "", stripped, flags=re.MULTILINE)


def strip_file(source: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(strip_text(source.read_text(encoding="utf-8")), encoding="utf-8")


def strip_tree(source: Path, destination: Path) -> None:
    for path in source.rglob("*"):
        if path.is_dir():
            continue
        target = destination / path.relative_to(source)
        if path.suffix == ".md":
            strip_file(path, target)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Strip [F##] citations from markdown.")
    parser.add_argument("src", help="markdown file or folder")
    parser.add_argument("dst", help="output file or folder")
    args = parser.parse_args(argv)

    source = Path(args.src)
    if not source.exists():
        print(f"error: {source} not found", file=sys.stderr)
        return 1
    if source.is_dir():
        strip_tree(source, Path(args.dst))
    else:
        strip_file(source, Path(args.dst))
    print(f"stripped {source} -> {args.dst}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
