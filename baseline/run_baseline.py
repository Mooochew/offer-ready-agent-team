"""The single-prompt baseline: the same job, the same contract, one prompt to one model.

  run_baseline.py --job <slug> --backend openai|claude [--n 2]

Reads only the job's frozen inputs (request.md, posting.md, company_notes.md, profile/). Sends
baseline/prompt.md once per run, splits the reply on `=== FILE: <path> ===` lines into
eval_data/<slug>/baseline-<backend>-<k>/ (k = 1..n) in the team's layout, then runs
validate_outputs.py on it and records the result in run.json. A broken contract is a result,
not a retry. Refuses (exit 1) if any of the run folders already exists.

openai uses BASELINE_OPENAI_MODEL; claude uses CLAUDE_MODEL through scripts/claude_client.py.
OFFER_READY_FAKE_MODELS=1 builds a contract-following reply locally instead of calling a model.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent.parent / "scripts"))

import claude_client  # noqa: E402
import common  # noqa: E402
import fake_agent  # noqa: E402
import openai_client  # noqa: E402

BACKENDS = {"openai": "BASELINE_OPENAI_MODEL", "claude": "CLAUDE_MODEL"}
DELIMITER = re.compile(r"^=== FILE: (.+?) ===\s*$", re.MULTILINE)
VALIDATED_ROLES = ["writer", "coach"]


class Refused(Exception):
    pass


# ---------------------------------------------------------------- the prompt

def expected_files(counts: dict) -> list[str]:
    files = ["outputs/writer/resume.md", "outputs/writer/cover_letter.md"]
    if counts.get("outreach"):
        files.append("outputs/writer/outreach.md")
    if counts.get("star_answers"):
        files.append("outputs/writer/star_answers.md")
    files.append("outputs/writer/changelog.md")

    for number in range(1, int(counts.get("problems", 0)) + 1):
        name = f"p{number:02d}"
        files += [f"outputs/coach/problems/{name}.md", f"outputs/coach/solutions/{name}.py", f"outputs/coach/tests/test_{name}.py"]
    if counts.get("questions"):
        files.append("outputs/coach/questions.md")
    if counts.get("cheat_sheet"):
        files.append("outputs/coach/cheat_sheet.md")
    return files


def deliverables_text(counts: dict) -> str:
    lines = [
        f"- A tailored resume of at most {counts['resume_words_max']} words, keeping the resume's section order.",
        f"- A cover letter of at most {counts['cover_letter_words_max']} words.",
    ]
    if counts.get("outreach"):
        lines.append(f"- A LinkedIn connection note of at most {counts['linkedin_note_chars_max']} characters, and a follow-up message.")
    if counts.get("star_answers"):
        lines.append(f"- Exactly {counts['star_answers']} STAR answers to likely interview questions for this role.")
    if counts.get("problems"):
        lines.append(f"- Exactly {counts['problems']} Python practice problems on the role's topics, each with a solution and passing pytest tests.")
    if counts.get("questions"):
        lines.append(f"- Exactly {counts['questions']} questions to ask the interviewer.")
    if counts.get("cheat_sheet"):
        lines.append("- A one-page cheat sheet.")
    lines.append("- A changelog listing the gaps.")
    lines.append("")
    lines.append("Files, all required: " + ", ".join(f"`{path}`" for path in expected_files(counts)) + ".")
    return "\n".join(lines)


def read_optional(path: Path) -> str:
    return path.read_text(encoding="utf-8").strip() if path.exists() else "(none)"


def render_prompt(slug: str) -> str:
    job = common.job_dir(slug)
    request = common.read_request(slug)
    values = {
        "COMPANY": str(request.get("company", "")),
        "ROLE": str(request.get("role", "")),
        "POSTING": read_optional(job / "posting.md"),
        "COMPANY_NOTES": read_optional(job / "company_notes.md"),
        "RESUME": read_optional(job / "profile" / "resume.md"),
        "FACT_BANK": read_optional(job / "profile" / "fact_bank.md"),
        "DELIVERABLES": deliverables_text(request.get("counts") or {}),
    }
    template = (common.baseline_dir() / "prompt.md").read_text(encoding="utf-8")
    for key, value in values.items():
        template = template.replace("{{" + key + "}}", value)
    return template


# ---------------------------------------------------------------- the reply

def split_reply(reply: str, allowed: list[str]) -> tuple[dict[str, str], list[str], list[str]]:
    """(files by path, missing paths, unexpected paths). Only allowed paths are kept."""
    matches = list(DELIMITER.finditer(reply))
    files: dict[str, str] = {}
    unexpected: list[str] = []
    for index, match in enumerate(matches):
        path = match.group(1).strip().strip("`").replace("\\", "/")
        end = matches[index + 1].start() if index + 1 < len(matches) else len(reply)
        body = reply[match.end():end].strip("\n")
        body = strip_code_fence(body)
        if path in allowed:
            files[path] = body.rstrip() + "\n"
        else:
            unexpected.append(path)
    missing = [path for path in allowed if path not in files]
    return files, missing, unexpected


def strip_code_fence(body: str) -> str:
    """Some models wrap a whole file in ``` fences; the file itself never starts with one."""
    lines = body.strip().splitlines()
    if len(lines) >= 2 and lines[0].startswith("```") and lines[-1].strip() == "```":
        return "\n".join(lines[1:-1])
    return body


def fake_reply(slug: str) -> str:
    """A contract-following reply built from the fake team's stub outputs (fake mode only)."""
    job = common.job_dir(slug)
    counts = common.read_request(slug).get("counts") or {}
    with tempfile.TemporaryDirectory(prefix="offer-ready-fake-baseline-") as work:
        root = Path(work)
        shutil.copytree(job / "profile", root / "profile")
        ids = fake_agent.fact_ids_for(root)
        fake_agent.writer_outputs(root, ids, counts, 1)
        fake_agent.coach_outputs(root, counts, 1)
        parts = []
        for path in expected_files(counts):
            source = root / path
            if source.exists():
                parts.append(f"=== FILE: {path} ===\n{source.read_text(encoding='utf-8')}")
    return "\n".join(parts)


def ask_model(backend: str, slug: str, prompt: str) -> str:
    fake = lambda: fake_reply(slug)  # noqa: E731
    if backend == "openai":
        return openai_client.text_call("baseline", prompt, model_env=BACKENDS["openai"], fake=fake)
    return claude_client.print_call("baseline", prompt, model_env=BACKENDS["claude"], fake=fake)


# ---------------------------------------------------------------- one run

def run_folder(slug: str, backend: str, number: int) -> Path:
    return common.eval_dir(slug) / f"baseline-{backend}-{number}"


def validate(folder: Path) -> dict:
    results = {}
    for role in VALIDATED_ROLES:
        result = common.run_script("validate_outputs.py", str(folder), "--role", role, "--json")
        try:
            results[role] = json.loads(result.stdout)
        except json.JSONDecodeError:
            results[role] = {"ok": False, "checks": [], "error": (result.stderr or result.stdout).strip()[-500:]}
    return {"ok": all(report.get("ok") for report in results.values()), "roles": results}


def run_once(slug: str, backend: str, number: int, prompt: str) -> dict:
    folder = run_folder(slug, backend, number)
    job = common.job_dir(slug)
    counts = common.read_request(slug).get("counts") or {}

    started = time.time()
    reply = ask_model(backend, slug, prompt)
    duration = round(time.time() - started, 1)

    folder.mkdir(parents=True)
    (folder / "reply.md").write_text(reply, encoding="utf-8")
    shutil.copy2(job / "request.md", folder / "request.md")
    (folder / "profile").mkdir()
    shutil.copy2(job / "profile" / "fact_bank.md", folder / "profile" / "fact_bank.md")

    files, missing, unexpected = split_reply(reply, expected_files(counts))
    for path, body in files.items():
        target = folder / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")

    record = {
        "slug": slug,
        "backend": backend,
        "run": number,
        "model": "fake" if common.fake_models_enabled() else os.environ.get(BACKENDS[backend], ""),
        "finished_at": common.now_iso(),
        "duration_s": duration,
        "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "split": {"written": sorted(files), "missing": missing, "unexpected": unexpected},
        "validation": validate(folder),
    }
    common.write_json(folder / "run.json", record)
    return record


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the single-prompt baseline on a job's frozen inputs.")
    parser.add_argument("--job", required=True, help="job slug")
    parser.add_argument("--backend", required=True, choices=sorted(BACKENDS), help="openai or claude")
    parser.add_argument("--n", type=int, default=1, help="number of runs, saved as baseline-<backend>-1..n (default 1)")
    args = parser.parse_args(argv)

    if args.n < 1:
        parser.error("--n must be at least 1")
    common.load_env()

    try:
        slug = common.validate_slug(args.job)
        if not (common.job_dir(slug) / "request.md").exists():
            raise Refused(f"job {slug} not found")
        existing = [run_folder(slug, args.backend, k) for k in range(1, args.n + 1) if run_folder(slug, args.backend, k).exists()]
        if existing:
            raise Refused(f"refusing to overwrite {', '.join(path.name for path in existing)}")
        prompt = render_prompt(slug)
        for number in range(1, args.n + 1):
            record = run_once(slug, args.backend, number, prompt)
            split = record["split"]
            print(
                f"baseline-{args.backend}-{number}: {len(split['written'])} files, {len(split['missing'])} missing, "
                f"{len(split['unexpected'])} unexpected; validate_outputs {'PASS' if record['validation']['ok'] else 'FAIL'}"
            )
    except (Refused, ValueError, openai_client.ModelError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
