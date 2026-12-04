"""Build a throwaway repo root from invented fixtures.

  make_sandbox.py <dir> [--force]

The sandbox gets an invented resume, an approved fact bank, a posting and keywords, empty
jobs/ and eval_data/, and a .env with OFFER_READY_FAKE_MODELS=1. scripts/, eval/, baseline/
and team/ link to the real repo (directory junctions on Windows, symlinks elsewhere) so the
code resolves. Run anything against it with REPO_ROOT=<dir>.

Refuses if <dir> exists unless --force. Removal never follows links, so the real repo's
folders are never deleted through them.
"""

from __future__ import annotations

import argparse
import os
import shutil
import stat
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import common  # noqa: E402

LINKED_FOLDERS = ["scripts", "eval", "baseline", "team"]
SANDBOX_MARKER = ".offer-ready-sandbox"


def fixtures_dir() -> Path:
    return common.code_root() / "tests" / "fixtures"


def is_link(path: Path) -> bool:
    if path.is_symlink():
        return True
    try:
        attributes = os.lstat(path).st_file_attributes  # Windows only
    except (AttributeError, OSError):
        return False
    return bool(attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def remove_link(path: Path) -> None:
    if os.name == "nt" and path.is_dir():
        os.rmdir(path)  # removes a junction itself, never its target's contents
    else:
        path.unlink()


def safe_rmtree(root: Path) -> None:
    """Delete a directory tree without ever descending into a link."""
    if is_link(root):
        remove_link(root)
        return
    for entry in list(root.iterdir()):
        if is_link(entry):
            remove_link(entry)
        elif entry.is_dir():
            safe_rmtree(entry)
        else:
            try:
                entry.unlink()
            except PermissionError:
                os.chmod(entry, stat.S_IWRITE)
                entry.unlink()
    root.rmdir()


def link_folder(target: Path, link: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        import _winapi

        _winapi.CreateJunction(str(target), str(link))
    else:
        os.symlink(target, link, target_is_directory=True)


def build(root: Path) -> None:
    fixtures = fixtures_dir()
    real_repo = common.code_root()

    root.mkdir(parents=True)
    (root / SANDBOX_MARKER).write_text("throwaway Offer Ready sandbox\n", encoding="utf-8")
    for folder in ("profile/uploads", "jobs", "eval_data", "postings", "tmp", ".herdr"):
        (root / folder).mkdir(parents=True, exist_ok=True)

    for folder in LINKED_FOLDERS:
        link_folder(real_repo / folder, root / folder)

    shutil.copy2(fixtures / "resume_sample.md", root / "profile" / "resume.md")
    shutil.copy2(fixtures / "fact_bank_sample.json", root / "profile" / "fact_bank.json")
    for name in ("resume_sample.pdf", "resume_sample.docx"):
        shutil.copy2(fixtures / name, root / "profile" / "uploads" / name)
    shutil.copy2(fixtures / "posting_sample.md", root / "postings" / "sample.md")
    shutil.copy2(fixtures / "model_outputs" / "draft_keywords.json", root / "tmp" / "sample_keywords.json")
    (root / ".env").write_text("OFFER_READY_FAKE_MODELS=1\n", encoding="utf-8")

    # Render and approve inside the sandbox, using the same code the CLIs use.
    previous_root = os.environ.get("REPO_ROOT")
    os.environ["REPO_ROOT"] = str(root)
    try:
        import profile_lib

        bank = profile_lib.load_bank()
        profile_lib.write_rendered(bank)
        profile_lib.write_approval()
    finally:
        if previous_root is None:
            os.environ.pop("REPO_ROOT", None)
        else:
            os.environ["REPO_ROOT"] = previous_root


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build a throwaway repo root from invented fixtures.")
    parser.add_argument("dir", help="sandbox folder to create")
    parser.add_argument("--force", action="store_true", help="delete and rebuild <dir> if it exists")
    args = parser.parse_args(argv)

    root = Path(args.dir).absolute()
    if root.resolve() == common.code_root():
        print("error: refusing to use the real repo as a sandbox", file=sys.stderr)
        return 1

    if root.exists():
        if not args.force:
            print(f"error: {root} exists; pass --force to rebuild it", file=sys.stderr)
            return 1
        if any(root.iterdir()) and not (root / SANDBOX_MARKER).exists():
            print(f"error: {root} is not an Offer Ready sandbox; refusing to delete it", file=sys.stderr)
            return 1
        safe_rmtree(root)

    build(root)
    print(f"sandbox ready at {root}")
    print(f"use it with REPO_ROOT={root} OFFER_READY_FAKE_MODELS=1")
    return 0


if __name__ == "__main__":
    sys.exit(main())
