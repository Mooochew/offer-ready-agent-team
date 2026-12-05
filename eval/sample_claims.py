"""The human check: sample claim units, then score the judges against the human answers.

  sample_claims.py --job <slug> [--seed N] [--force]   writes eval_data/<slug>/human_sample.json
  sample_claims.py --job <slug> --agreement            writes the agreement block into human_check.json

The sample is 10 units from `team` and 10 from `baseline-openai-1` (all of them when a run has
fewer), drawn and shuffled together with a fixed seed so the source is hidden. Agreement counts a
unit when both the human answer and the judge's verdict exist, and agrees only on the exact same
verdict (docs/EVAL_FORMAT.md).
"""

from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))
sys.path.insert(0, str(Path(__file__).absolute().parent.parent / "scripts"))

import common  # noqa: E402
import judge  # noqa: E402

SAMPLED_RUNS = ["team", "baseline-openai-1"]
PER_RUN = 10
DEFAULT_SEED = 6


class Refused(Exception):
    pass


# ---------------------------------------------------------------- sampling

def sample_units(units_by_run: dict[str, list[judge.Unit]], seed: int) -> list[dict]:
    rng = random.Random(seed)
    picked: list[judge.Unit] = []
    for run in SAMPLED_RUNS:
        units = units_by_run.get(run, [])
        picked.extend(rng.sample(units, min(PER_RUN, len(units))))
    rng.shuffle(picked)
    return [{"id": unit.id, "text": unit.text, "facts": unit.facts} for unit in picked]


def write_sample(slug: str, seed: int, force: bool) -> dict:
    runs = judge.run_folders(slug)
    missing = [run for run in SAMPLED_RUNS if run not in runs]
    if missing:
        raise Refused(f"run(s) not found: {', '.join(missing)}")

    units_by_run = {run: judge.run_units(run, runs[run]) for run in SAMPLED_RUNS}
    sample = {"seed": seed, "units": sample_units(units_by_run, seed)}

    target = common.eval_dir(slug) / "human_sample.json"
    existing = common.read_json(target, default=None)
    if existing is not None and existing != sample and not force:
        raise Refused("human_sample.json exists with a different sample; pass --force to replace it")
    common.write_json(target, sample)
    return sample


# ---------------------------------------------------------------- agreement

def agreement(answers: dict[str, str], verdicts: dict[str, str]) -> dict:
    compared = 0
    agree = 0
    for unit_id, answer in answers.items():
        verdict = verdicts.get(unit_id)
        if answer not in judge.VERDICTS or verdict not in judge.VERDICTS:
            continue
        compared += 1
        agree += answer == verdict
    return {"compared": compared, "agree": agree, "rate": round(agree / compared, 4) if compared else None}


def judge_verdicts(slug: str, judge_name: str) -> dict[str, str]:
    report = common.read_json(common.eval_dir(slug) / f"judge-{judge_name}.json", default={"units": []})
    return {row["id"]: row["verdict"] for row in report.get("units", [])}


def write_agreement(slug: str) -> dict:
    path = common.eval_dir(slug) / "human_check.json"
    check = common.read_json(path, default=None)
    if check is None:
        raise Refused("human_check.json not found; save the human check first")

    answers = check.get("answers") or {}
    check["agreement"] = {name: agreement(answers, judge_verdicts(slug, name)) for name in judge.JUDGES}
    common.write_json(path, check)
    return check["agreement"]


# ---------------------------------------------------------------- main

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sample claim units for the human check, or compute judge agreement.")
    parser.add_argument("--job", required=True, help="job slug")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help=f"sampling seed (default {DEFAULT_SEED})")
    parser.add_argument("--force", action="store_true", help="replace an existing, different human_sample.json")
    parser.add_argument("--agreement", action="store_true", help="compute agreement from human_check.json instead of sampling")
    args = parser.parse_args(argv)

    try:
        slug = common.validate_slug(args.job)
        if args.agreement:
            for name, block in write_agreement(slug).items():
                print(f"{name}: {block['agree']}/{block['compared']} agree")
        else:
            sample = write_sample(slug, args.seed, args.force)
            print(f"human_sample.json: {len(sample['units'])} units (seed {args.seed})")
    except (Refused, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
