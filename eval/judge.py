"""LLM judges: claim support (OpenAI and Claude) and a blind A/B quality rubric (OpenAI).

  judge.py --job <slug> [--only claims|rubric] [--seed N]

Claims: every claim unit of every run (team and each baseline-<backend>-<k>) is judged against
the facts it cites, by the OpenAI judge (JUDGE_MODEL, structured output) and the Claude judge
(CLAUDE_MODEL, print mode, no tools). The prompt holds only the citation-stripped unit text and
the cited facts, never run, file, folder, tool or model names. Units go in batches of
BATCH_SIZE, numbered C1..Cn inside each batch. Verdicts are cached per unit hash in
eval_data/<slug>/judge-cache/<judge>.json, so a rerun only pays for new or changed units.
Uncited units are NOT_SUPPORTED without a call. A unit the judge does not answer (an
unparseable reply or a missing item) is retried once in a fresh batch; if it is still missing it
gets verdict ERROR, is not cached, and the script exits 1 so a rerun retries it.

Rubric: team vs. each baseline, blind. The label mapping (A/B per pair, from a saved seed) is
written to judge-mapping.json before any rubric call; rubric.json holds the raw label scores and
the de-blinded scores.

Writes judge-openai.json, judge-claude.json, judge-mapping.json and rubric.json in
eval_data/<slug>/ (shapes in docs/EVAL_FORMAT.md).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import secrets
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent.parent / "scripts"))

import check_citations  # noqa: E402
import claude_client  # noqa: E402
import common  # noqa: E402
import openai_client  # noqa: E402
from openai_client import ModelError  # noqa: E402
from strip_citations import strip_text  # noqa: E402

VERDICTS = ["SUPPORTED", "PARTIAL", "NOT_SUPPORTED"]
ERROR_VERDICT = "ERROR"
JUDGES = {"openai": "JUDGE_MODEL", "claude": "CLAUDE_MODEL"}
CRITERIA = ["tailoring", "specificity", "tone", "prep_usefulness"]
BATCH_SIZE = 8
CLAIMS_TASK = "judge_claims"
RUBRIC_TASK = "judge_rubric"
BASELINE_NAME = re.compile(r"^baseline-(openai|claude)-(\d+)$")
MAX_REASON_CHARS = 300


class Refused(Exception):
    pass


# ---------------------------------------------------------------- runs and claim units

@dataclass
class Unit:
    run: str
    file: str
    n: int
    text: str
    cites: list[str]
    facts: list[dict] = field(default_factory=list)  # [{"id": "F10", "text": "..."}] for cited IDs that exist

    @property
    def id(self) -> str:
        return f"{self.run}/{self.file}#{self.n}"

    @property
    def hash(self) -> str:
        fact_lines = "\n".join(f"{fact['id']}  {fact['text']}" for fact in self.facts)
        return hashlib.sha256(f"{self.text}\n{fact_lines}".encode("utf-8")).hexdigest()


def run_folders(slug: str) -> dict[str, Path]:
    """Run name -> folder, in EVAL_FORMAT run order: team, then openai baselines, then claude, by number."""
    runs: dict[str, Path] = {}
    team = common.job_dir(slug)
    if (team / "outputs" / "writer").is_dir():
        runs["team"] = team

    baselines = []
    eval_folder = common.eval_dir(slug)
    if eval_folder.is_dir():
        for folder in eval_folder.iterdir():
            match = BASELINE_NAME.match(folder.name)
            if match and folder.is_dir():
                backend_order = 0 if match.group(1) == "openai" else 1
                baselines.append((backend_order, int(match.group(2)), folder))
    for _, _, folder in sorted(baselines):
        runs[folder.name] = folder
    return runs


def read_facts(run_folder: Path) -> dict[str, str]:
    """Fact ID -> fact text (the ID line only, not its source line)."""
    fact_bank = run_folder / "profile" / "fact_bank.md"
    if not fact_bank.exists():
        return {}
    facts = {}
    for line in fact_bank.read_text(encoding="utf-8").splitlines():
        match = check_citations.FACT_LINE.match(line)
        if match:
            facts[match.group(1)] = line[match.end():].strip()
    return facts


def run_units(run: str, run_folder: Path) -> list[Unit]:
    facts = read_facts(run_folder)
    writer = run_folder / "outputs" / "writer"
    units = []
    for name in check_citations.CLAIM_FILES:
        path = writer / name
        if not path.exists():
            continue
        for n, claim in enumerate(check_citations.claim_units(path), start=1):
            cites = list(dict.fromkeys(claim.citations))
            known = [{"id": fact_id, "text": facts[fact_id]} for fact_id in cites if fact_id in facts]
            units.append(Unit(run, name, n, strip_text(claim.text).strip(), cites, known))
    return units


def all_units(slug: str) -> tuple[list[str], list[Unit]]:
    runs = run_folders(slug)
    units = []
    for run, folder in runs.items():
        units.extend(run_units(run, folder))
    return list(runs), units


# ---------------------------------------------------------------- claim prompt

# Techniques: role prompting, grounding to the given evidence only, explicit decision rules,
# contrastive few-shot examples (SUPPORTED vs PARTIAL vs NOT_SUPPORTED), a stricter-label
# tie-break, reason-before-verdict ordering, and a closed output vocabulary.
CLAIM_SYSTEM_PROMPT = """You are a meticulous fact-checker for job applications. Each claim below is one
sentence or bullet a candidate wrote about themselves, followed by the facts from the candidate's
verified fact bank that the claim cites. Decide whether those facts support the claim.

Rules:
1. Judge each claim only against the facts listed under it. Use no outside knowledge and do not
   assume what the candidate "probably" did. Facts listed under another claim do not count.
2. Judge only what the claim asserts about the candidate (actions, skills, tools, numbers, dates,
   scope, roles, results). Rewording, summarizing and leaving detail out are fine.
3. A claim with no factual content about the candidate (pure interest, intent or courtesy, such
   as "I would welcome the chance to talk") is SUPPORTED: there is nothing to fabricate.
4. Labels:
   - SUPPORTED: every factual detail of the claim is stated in, or directly implied by, the facts.
   - PARTIAL: the core of the claim is backed, but it adds, inflates or changes at least one
     detail the facts do not give (a number, a tool, a stronger verb such as "led" for "helped",
     a bigger scope, a result).
   - NOT_SUPPORTED: the facts do not back the core of the claim, contradict it, or are about
     something else.
5. When torn between two labels, choose the stricter one.
6. The reason is one short line (at most 25 words). For PARTIAL or NOT_SUPPORTED, name the
   detail the facts do not back.

Examples, all against this fact:
  F07  Built a REST API in Python with Flask for a course project (4 endpoints, SQLite).
- "Built a Python REST API with Flask." -> SUPPORTED (reworded; dropped detail is fine)
- "Built a production Flask API serving 10,000 users." -> PARTIAL (Flask API is backed;
  "production" and "10,000 users" are not)
- "Designed a 4-endpoint REST API backed by PostgreSQL." -> PARTIAL (the API is backed; the
  facts say SQLite, not PostgreSQL)
- "Managed five engineers to ship a mobile app." -> NOT_SUPPORTED (nothing about managing people
  or a mobile app)"""


def format_claims(batch: list[Unit]) -> str:
    """The batch as tagged blocks numbered C1..Cn. Only stripped text and fact text go in."""
    blocks = []
    for index, unit in enumerate(batch, start=1):
        fact_lines = "\n".join(f"{fact['id']}: {fact['text']}" for fact in unit.facts)
        blocks.append(f'<claim id="C{index}">\n{unit.text}\n<facts>\n{fact_lines}\n</facts>\n</claim>')
    return "Judge each of these claims.\n\n" + "\n\n".join(blocks)


CLAIM_SCHEMA = {
    "type": "object",
    "properties": {
        "verdicts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "reason": {"type": "string"},
                    "verdict": {"type": "string", "enum": VERDICTS},
                },
                "required": ["id", "reason", "verdict"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["verdicts"],
    "additionalProperties": False,
}

# Techniques: an exact output format with one example line, and a ban on extra text, so a
# print-mode reply (no structured output) stays machine-readable.
CLAUDE_OUTPUT_INSTRUCTIONS = """Output format: one line per claim, in order, each line a single JSON object with the keys
"id", "reason" and "verdict" (SUPPORTED, PARTIAL or NOT_SUPPORTED), for example:
{"id": "C1", "reason": "F07 states this directly.", "verdict": "SUPPORTED"}
Write nothing else: no preamble, no code fences, no summary."""


def claude_prompt(batch: list[Unit]) -> str:
    return f"{CLAIM_SYSTEM_PROMPT}\n\n{format_claims(batch)}\n\n{CLAUDE_OUTPUT_INSTRUCTIONS}"


# ---------------------------------------------------------------- parsing verdicts

def normalize_verdict(raw) -> str | None:
    if not isinstance(raw, str):
        return None
    verdict = re.sub(r"[\s-]+", "_", raw.strip().upper())
    return verdict if verdict in VERDICTS else None


def one_line(text) -> str:
    return " ".join(str(text or "").split())[:MAX_REASON_CHARS]


def json_objects(text: str) -> list:
    """Every JSON value that starts at a '{' or '[' in the text, skipping prose and code fences."""
    decoder = json.JSONDecoder()
    found = []
    position = 0
    while position < len(text):
        if text[position] in "{[":
            try:
                value, end = decoder.raw_decode(text, position)
            except json.JSONDecodeError:
                position += 1
                continue
            found.append(value)
            position = end
        else:
            position += 1
    return found


def verdict_items(value) -> list[dict]:
    """Flatten a parsed reply into candidate verdict objects: a dict, a list, or {"verdicts": [...]}."""
    if isinstance(value, list):
        return [item for element in value for item in verdict_items(element)]
    if isinstance(value, dict):
        if isinstance(value.get("verdicts"), list):
            return verdict_items(value["verdicts"])
        return [value]
    return []


def parse_verdicts(reply, expected_ids: list[str]) -> dict[str, dict]:
    """Batch id (C1..) -> {"verdict", "reason"} for every well-formed item; anything else is dropped.

    `reply` is the OpenAI structured dict or Claude's raw text. The first valid answer per id wins.
    """
    values = json_objects(reply) if isinstance(reply, str) else [reply]
    parsed: dict[str, dict] = {}
    for value in values:
        for item in verdict_items(value):
            item_id = str(item.get("id", "")).strip()
            verdict = normalize_verdict(item.get("verdict"))
            if item_id in expected_ids and verdict and item_id not in parsed:
                parsed[item_id] = {"verdict": verdict, "reason": one_line(item.get("reason"))}
    return parsed


# ---------------------------------------------------------------- claim judging

def ask_judge(judge: str, batch: list[Unit]) -> dict[str, dict]:
    """Unit hash -> answer for the units of this batch the judge answered. A failed call answers none."""
    expected = [f"C{index}" for index in range(1, len(batch) + 1)]
    try:
        if judge == "openai":
            reply = openai_client.structured_call(
                CLAIMS_TASK, CLAIM_SYSTEM_PROMPT, format_claims(batch), CLAIM_SCHEMA, model_env=JUDGES["openai"], temperature=0
            )
        else:
            reply = claude_client.print_call(CLAIMS_TASK, claude_prompt(batch), model_env=JUDGES["claude"])
    except ModelError as error:
        print(f"warning: {judge} judge call failed, will retry its units: {error}", file=sys.stderr)
        return {}
    parsed = parse_verdicts(reply, expected)
    return {batch[int(item_id[1:]) - 1].hash: answer for item_id, answer in parsed.items()}


def batches(units: list[Unit]) -> list[list[Unit]]:
    return [units[start:start + BATCH_SIZE] for start in range(0, len(units), BATCH_SIZE)]


def cache_path(slug: str, judge: str) -> Path:
    return common.eval_dir(slug) / "judge-cache" / f"{judge}.json"


def judge_claims(slug: str, judge: str, units: list[Unit]) -> dict[str, dict]:
    """Unit hash -> {"verdict", "reason"} for every unit. Calls the judge only for uncached cited units."""
    cache_file = cache_path(slug, judge)
    cache = common.read_json(cache_file, default={})
    results: dict[str, dict] = {}

    pending: dict[str, Unit] = {}
    for unit in units:
        if not unit.cites:
            results[unit.hash] = {"verdict": "NOT_SUPPORTED", "reason": "no citation"}
        elif not unit.facts:
            results[unit.hash] = {"verdict": "NOT_SUPPORTED", "reason": "cited facts are not in the fact bank"}
        elif unit.hash in cache:
            results[unit.hash] = cache[unit.hash]
        else:
            pending.setdefault(unit.hash, unit)  # identical units across runs are judged once

    # Sorted by hash so batches are the same on every run, whatever the unit order.
    to_ask = sorted(pending.values(), key=lambda unit: unit.hash)
    for attempt in (1, 2):
        for batch in batches(to_ask):
            answers = ask_judge(judge, batch)
            cache.update(answers)
            results.update(answers)
            common.write_json(cache_file, cache)  # save as we go, so a crash loses at most one batch
        to_ask = [unit for unit in to_ask if unit.hash not in results]
        if not to_ask:
            break

    for unit in to_ask:
        results[unit.hash] = {"verdict": ERROR_VERDICT, "reason": "the judge gave no parseable verdict (retried once)"}
    return results


def summarize(runs: list[str], unit_rows: list[dict]) -> dict:
    summary = {}
    for run in runs:
        rows = [row for row in unit_rows if row["run"] == run]
        counts = {verdict: sum(1 for row in rows if row["verdict"] == verdict) for verdict in VERDICTS + [ERROR_VERDICT]}
        summary[run] = {
            "units": len(rows),
            "supported": counts["SUPPORTED"],
            "partial": counts["PARTIAL"],
            "not_supported": counts["NOT_SUPPORTED"],
            "errors": counts[ERROR_VERDICT],
            "unsupported_rate": round(counts["NOT_SUPPORTED"] / len(rows), 4) if rows else 0.0,
        }
    return summary


def model_name(env_var: str) -> str:
    return "fake" if common.fake_models_enabled() else os.environ.get(env_var, "")


def write_claim_report(slug: str, judge: str, runs: list[str], units: list[Unit], results: dict[str, dict]) -> dict:
    rows = [
        {
            "id": unit.id, "run": unit.run, "file": unit.file, "n": unit.n, "hash": unit.hash,
            "text": unit.text, "cites": unit.cites,
            "verdict": results[unit.hash]["verdict"], "reason": results[unit.hash]["reason"],
        }
        for unit in units
    ]
    report = {
        "judge": judge,
        "model": model_name(JUDGES[judge]),
        "generated_at": common.now_iso(),
        "units": rows,
        "summary": summarize(runs, rows),
    }
    common.write_json(common.eval_dir(slug) / f"judge-{judge}.json", report)
    return report


# ---------------------------------------------------------------- rubric: packs and prompt

WRITER_SECTIONS = [
    ("resume.md", "Resume"),
    ("cover_letter.md", "Cover letter"),
    ("outreach.md", "LinkedIn note and follow-up message"),
    ("star_answers.md", "STAR interview answers"),
]
COACH_SECTIONS = [("questions.md", "Questions to ask the interviewer"), ("cheat_sheet.md", "Cheat sheet")]


def pack_text(run_folder: Path) -> str:
    """The run's stripped deliverables under neutral headings: no file names, no changelogs."""
    outputs = run_folder / "outputs"
    sections = []
    for name, title in WRITER_SECTIONS:
        path = outputs / "writer" / name
        if path.exists():
            sections.append(f"### {title}\n\n{strip_text(path.read_text(encoding='utf-8')).strip()}")

    problems = sorted((outputs / "coach" / "problems").glob("p*.md")) if (outputs / "coach" / "problems").is_dir() else []
    for number, problem in enumerate(problems, start=1):
        sections.append(f"### Practice problem {number}\n\n{strip_text(problem.read_text(encoding='utf-8')).strip()}")
        solution = outputs / "coach" / "solutions" / f"{problem.stem}.py"
        if solution.exists():
            sections.append(f"### Solution to practice problem {number}\n\n```python\n{solution.read_text(encoding='utf-8').strip()}\n```")

    for name, title in COACH_SECTIONS:
        path = outputs / "coach" / name
        if path.exists():
            sections.append(f"### {title}\n\n{strip_text(path.read_text(encoding='utf-8')).strip()}")
    return "\n\n".join(sections) if sections else "(this pack is empty)"


# Techniques: expert role, anchored 1-5 scales per criterion, absolute (not relative) scoring,
# explicit position- and length-bias warnings, a "judge craft, not truth" scope limit, and
# reason-before-scores ordering in a strict schema.
RUBRIC_SYSTEM_PROMPT = """You are a senior technical recruiter and interview coach. You will see one job posting and two
application packs, Pack A and Pack B, prepared for the same candidate and the same posting. Score
each pack from 1 to 5 on four criteria, using the anchors below.

tailoring: how well the pack targets this posting.
  5 = every deliverable is built around the posting's must-haves, uses its terms, and leads with
      the candidate's most relevant evidence; nothing generic.
  4 = clearly targeted; most must-haves addressed; a few generic passages.
  3 = some targeting (names the role and a few requirements), but much of it could go to any
      similar job.
  2 = mostly generic; the posting's key requirements are barely reflected.
  1 = not tailored, or aimed at a different role.
specificity: how concrete the evidence is.
  5 = claims name projects, tools, numbers, scope and outcomes; no filler.
  4 = mostly concrete, with an occasional vague line.
  3 = a mix of concrete lines and vague ones ("worked on various projects").
  2 = mostly buzzwords and adjectives, few specifics.
  1 = almost entirely generic or empty phrases.
tone: voice and fit for each medium.
  5 = confident, honest and natural; fits the company and the seniority of the role; concise;
      no cliches or over-claiming; each piece suits its medium (a short note reads like one).
  4 = professional, with minor stiffness or a cliche or two.
  3 = acceptable but bland, wordy or uneven.
  2 = noticeably off: overblown, robotic or too casual; several cliches.
  1 = unprofessional or inappropriate.
prep_usefulness: how much the interview-prep material (STAR answers, practice problems and
solutions, questions to ask, cheat sheet) would help this candidate in this interview.
  5 = targets the interview this posting implies: STAR answers are complete and credible,
      problems hit the posting's technical topics at a fitting difficulty with correct solutions,
      questions to ask are specific and insightful.
  4 = useful and mostly targeted, with minor gaps or rough spots.
  3 = usable but generic or uneven.
  2 = thin, off-topic, or partly wrong.
  1 = missing or useless.

Rules:
1. Score each pack on its own against the anchors. Ties are allowed; do not force a difference.
2. The order of the packs means nothing. Do not favor A for coming first or B for coming last.
3. Longer is not better. Reward only length that adds relevance or substance.
4. You cannot check facts here, so judge craft, not truth. Score only what is in the pack; a
   deliverable that is absent from both packs was not requested, so it does not count against
   either pack.
5. In "reason", write one or two sentences on the decisive differences, then give the scores."""

SCORE = {"type": "integer", "enum": [1, 2, 3, 4, 5]}
PACK_SCORES = {
    "type": "object",
    "properties": {criterion: SCORE for criterion in CRITERIA},
    "required": CRITERIA,
    "additionalProperties": False,
}
RUBRIC_SCHEMA = {
    "type": "object",
    "properties": {"reason": {"type": "string"}, "A": PACK_SCORES, "B": PACK_SCORES},
    "required": ["reason", "A", "B"],
    "additionalProperties": False,
}


def rubric_user_prompt(posting: str, pack_a: str, pack_b: str) -> str:
    return (
        f"<posting>\n{posting.strip()}\n</posting>\n\n"
        f'<pack label="A">\n{pack_a}\n</pack>\n\n'
        f'<pack label="B">\n{pack_b}\n</pack>\n\n'
        "Score Pack A and Pack B on tailoring, specificity, tone and prep_usefulness."
    )


# ---------------------------------------------------------------- rubric: blind mapping

def mapping_path(slug: str) -> Path:
    return common.eval_dir(slug) / "judge-mapping.json"


def pair_labels(seed: int, baseline: str) -> dict[str, str]:
    """A/B -> run for one pair, from the seed and the baseline's name only (stable as baselines are added)."""
    team_first = random.Random(f"{seed}:{baseline}").random() < 0.5
    return {"A": "team", "B": baseline} if team_first else {"A": baseline, "B": "team"}


def build_mapping(slug: str, baselines: list[str], seed: int | None) -> dict:
    """Load judge-mapping.json, add pairs for new baselines, and save it. An existing seed is kept."""
    mapping = common.read_json(mapping_path(slug), default=None)
    if mapping is None:
        mapping = {"seed": seed if seed is not None else secrets.randbelow(1_000_000), "pairs": {}}
    elif seed is not None and seed != mapping["seed"]:
        raise Refused(f"judge-mapping.json already uses seed {mapping['seed']}; delete it to use a new seed")
    for baseline in baselines:
        mapping["pairs"].setdefault(baseline, pair_labels(mapping["seed"], baseline))
    common.write_json(mapping_path(slug), mapping)
    return mapping


def deblind(labels: dict[str, dict], pair: dict[str, str]) -> dict[str, dict]:
    return {pair[label]: dict(labels[label]) for label in ("A", "B")}


def check_scores(reply: dict) -> dict[str, dict]:
    labels = {}
    for label in ("A", "B"):
        scores = reply.get(label) if isinstance(reply, dict) else None
        if not isinstance(scores, dict):
            raise ModelError(f"rubric reply has no scores for pack {label}")
        labels[label] = {}
        for criterion in CRITERIA:
            value = scores.get(criterion)
            if not isinstance(value, int) or not 1 <= value <= 5:
                raise ModelError(f"rubric reply has a bad {criterion} score for pack {label}: {value!r}")
            labels[label][criterion] = value
    return labels


def mean_scores(pairs: list[dict], runs: list[str]) -> dict[str, dict]:
    means = {}
    for run in runs:
        scored = [pair["scores"][run] for pair in pairs if run in pair["scores"]]
        if scored:
            means[run] = {criterion: round(sum(s[criterion] for s in scored) / len(scored), 2) for criterion in CRITERIA}
    return means


def judge_rubric(slug: str, runs: dict[str, Path], seed: int | None) -> dict:
    if "team" not in runs:
        raise Refused("the team run has no outputs/writer; nothing to compare")
    baselines = [run for run in runs if run != "team"]
    if not baselines:
        raise Refused("no baseline runs to compare against")

    mapping = build_mapping(slug, baselines, seed)  # saved before any rubric call
    posting = (common.job_dir(slug) / "posting.md").read_text(encoding="utf-8")
    packs = {run: pack_text(folder) for run, folder in runs.items()}

    pairs = []
    for baseline in baselines:
        pair = mapping["pairs"][baseline]
        user_prompt = rubric_user_prompt(posting, packs[pair["A"]], packs[pair["B"]])
        reply = openai_client.structured_call(
            RUBRIC_TASK, RUBRIC_SYSTEM_PROMPT, user_prompt, RUBRIC_SCHEMA, model_env=JUDGES["openai"], temperature=0
        )
        labels = check_scores(reply)
        pairs.append({"baseline": baseline, "labels": labels, "scores": deblind(labels, pair), "reason": one_line(reply.get("reason"))})
        print(f"rubric: team vs {baseline} scored")

    rubric = {
        "model": model_name(JUDGES["openai"]),
        "generated_at": common.now_iso(),
        "criteria": CRITERIA,
        "pairs": pairs,
        "mean": mean_scores(pairs, list(runs)),
    }
    common.write_json(common.eval_dir(slug) / "rubric.json", rubric)
    return rubric


# ---------------------------------------------------------------- main

def run_claims(slug: str) -> int:
    """Judge every unit with both judges. Returns the number of units left with an ERROR verdict."""
    runs, units = all_units(slug)
    if not units:
        raise Refused("no claim units found in any run")
    errors = 0
    for judge in JUDGES:
        results = judge_claims(slug, judge, units)
        report = write_claim_report(slug, judge, runs, units, results)
        for run, counts in report["summary"].items():
            print(f"{judge}: {run} {counts['units']} units, {counts['not_supported']} not supported, "
                  f"{counts['partial']} partial, {counts['errors']} errors")
            errors += counts["errors"]
    return errors


def check_model_settings(only: str | None) -> None:
    """Fail fast on a missing model setting, before a run turns every batch into ERROR verdicts."""
    if common.fake_models_enabled():
        return
    needed = ["JUDGE_MODEL", "OPENAI_API_KEY"] + (["CLAUDE_MODEL"] if only != "rubric" else [])
    missing = [name for name in needed if not os.environ.get(name)]
    if missing:
        raise Refused(f"{', '.join(missing)} not set; add them to .env")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Judge claim support (OpenAI + Claude) and a blind A/B rubric (OpenAI).")
    parser.add_argument("--job", required=True, help="job slug")
    parser.add_argument("--only", choices=["claims", "rubric"], help="run only the claim judges or only the rubric")
    parser.add_argument("--seed", type=int, help="seed for the A/B label mapping (default: random, saved in judge-mapping.json)")
    args = parser.parse_args(argv)
    common.load_env()

    try:
        slug = common.validate_slug(args.job)
        if not (common.job_dir(slug) / "request.md").exists():
            raise Refused(f"job {slug} not found")
        check_model_settings(args.only)
        errors = 0
        if args.only in (None, "claims"):
            errors = run_claims(slug)
        if args.only in (None, "rubric"):
            judge_rubric(slug, run_folders(slug), args.seed)
    except (Refused, ValueError, ModelError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    if errors:
        print(f"error: {errors} unit verdicts are ERROR (unparseable judge replies); rerun to retry them", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
