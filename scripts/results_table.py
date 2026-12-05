"""Print the README's results table from a job's evaluation files. The README never retypes numbers.

  results_table.py --job <slug>      usually the redacted public copy, <slug>-public

Reads eval_data/<slug>/metrics.json (required), judge-openai.json, judge-claude.json, rubric.json
and human_check.json (each optional: a missing file shows as "n/a"). Columns are the team, then
every baseline run in metrics.json order; rows follow docs/EVAL_FORMAT.md.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import common  # noqa: E402

RUBRIC_CRITERIA = ["tailoring", "specificity", "tone", "prep_usefulness"]
NOT_AVAILABLE = "n/a"


def percent(value) -> str:
    return NOT_AVAILABLE if value is None else f"{value * 100:.0f}%"


def yes_no(value) -> str:
    return NOT_AVAILABLE if value is None else ("yes" if value else "no")


def column_title(run: str) -> str:
    if run == "team":
        return "Team"
    _, backend, number = run.split("-")
    return f"Baseline {'OpenAI' if backend == 'openai' else 'Claude'} #{number}"


def unsupported_cell(judge: dict | None, run: str) -> str:
    summary = (judge or {}).get("summary", {}).get(run)
    if not summary:
        return NOT_AVAILABLE
    return f"{percent(summary.get('unsupported_rate'))} ({summary.get('not_supported', 0)}/{summary.get('units', 0)})"


def rubric_cell(rubric: dict | None, run: str, criterion: str) -> str:
    score = (rubric or {}).get("mean", {}).get(run, {}).get(criterion)
    return NOT_AVAILABLE if score is None else f"{score:.1f}"


def process_cell(metrics_run: dict, key: str) -> str:
    process = metrics_run.get("process")
    if not process:
        return "-"
    value = process.get(key)
    if value is None:
        return NOT_AVAILABLE
    if key == "duration_s":
        return f"{value / 60:.0f} min"
    return str(value)


def build_rows(metrics: dict, judges: dict, rubric: dict | None) -> list[tuple[str, list[str]]]:
    runs = list(metrics.get("runs", {}))
    data = metrics["runs"]

    def row(label, cell):
        return (label, [cell(run, data[run]) for run in runs])

    rows = [
        row("Contract followed (files, counts, limits)", lambda run, m: yes_no(m.get("contract", {}).get("ok"))),
        row("Claim units cited", lambda run, m: f"{percent(m['citations'].get('coverage'))} ({m['citations'].get('cited')}/{m['citations'].get('units')})"),
        row("Unsupported claims, OpenAI judge", lambda run, m: unsupported_cell(judges.get("openai"), run)),
        row("Unsupported claims, Claude judge", lambda run, m: unsupported_cell(judges.get("claude"), run)),
        row("Posting keywords covered", lambda run, m: percent(m.get("keywords", {}).get("coverage"))),
        row("All limits respected", lambda run, m: yes_no(m.get("limits", {}).get("all_ok"))),
        row("Practice problems whose own tests pass", lambda run, m: percent(m.get("tests", {}).get("pass_rate"))),
    ]
    for criterion in RUBRIC_CRITERIA:
        label = f"Rubric: {criterion.replace('_', ' ')} (1-5, blind)"
        rows.append(row(label, lambda run, m, criterion=criterion: rubric_cell(rubric, run, criterion)))
    rows.append(row("Revision rounds", lambda run, m: process_cell(m, "revision_rounds")))
    rows.append(row("Wall-clock time", lambda run, m: process_cell(m, "duration_s")))
    return rows


def human_check_line(human_check: dict | None) -> str:
    agreement = (human_check or {}).get("agreement")
    if not agreement:
        return "Human check: not done yet."
    parts = []
    for judge in ("openai", "claude"):
        result = agreement.get(judge) or {}
        rate = result.get("rate")
        shown = NOT_AVAILABLE if rate is None else f"{rate * 100:.0f}%"
        parts.append(f"{'OpenAI' if judge == 'openai' else 'Claude'} judge {shown} ({result.get('agree', 0)}/{result.get('compared', 0)})")
    return "Human check (20 claim units, source hidden), agreement with my verdicts: " + "; ".join(parts) + "."


def render(metrics: dict, judges: dict, rubric: dict | None, human_check: dict | None) -> str:
    runs = list(metrics.get("runs", {}))
    lines = [
        "| Metric | " + " | ".join(column_title(run) for run in runs) + " |",
        "| --- | " + " | ".join("---" for _ in runs) + " |",
    ]
    for label, cells in build_rows(metrics, judges, rubric):
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
    lines.append("")
    lines.append(human_check_line(human_check))
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Print the README results table from a job's evaluation files.")
    parser.add_argument("--job", required=True, help="job slug, usually <slug>-public")
    args = parser.parse_args(argv)

    try:
        folder = common.eval_dir(args.job)
    except ValueError as error:
        parser.error(str(error))
    metrics = common.read_json(folder / "metrics.json")
    if not metrics or not metrics.get("runs"):
        print(f"error: {folder / 'metrics.json'} is missing or empty; run eval/evaluate.py first", file=sys.stderr)
        return 1

    judges = {name: common.read_json(folder / f"judge-{name}.json") for name in ("openai", "claude")}
    rubric = common.read_json(folder / "rubric.json")
    human_check = common.read_json(folder / "human_check.json")
    sys.stdout.write(render(metrics, judges, rubric, human_check))
    return 0


if __name__ == "__main__":
    sys.exit(main())
