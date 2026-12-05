"""Phase 6: claim judges, the blind A/B rubric and the human-check sampler."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

import common
import fake_agent

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "eval"))

import judge  # noqa: E402
import sample_claims  # noqa: E402

FORBIDDEN_IN_PROMPTS = ["team", "baseline", "openai", "claude", "resume.md", "cover_letter", "outputs", "writer",
                        "eval_data", "jobs/", "fact_bank", ".md"]


@pytest.fixture
def job(sandbox):
    result = sandbox.run(
        "scripts/submit_job.py", "--posting", str(sandbox.path("postings/sample.md")),
        "--keywords", str(sandbox.path("tmp/sample_keywords.json")), "--no-nudge",
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.strip().splitlines()[-1]


@pytest.fixture
def team_job(job):
    """A job whose team outputs are the fake team's stubs."""
    job_path = common.job_dir(job)
    counts = common.read_request(job).get("counts") or {}
    fake_agent.writer_outputs(job_path, fake_agent.fact_ids_for(job_path), counts, 1)
    fake_agent.coach_outputs(job_path, counts, 1)
    return job


def make_units(count: int, run: str = "team") -> list[judge.Unit]:
    return [
        judge.Unit(run, "resume.md", n, f"Built data pipeline number {n} in Python.", ["F10"],
                   [{"id": "F10", "text": f"Built data pipeline {n} in Python for a class."}])
        for n in range(1, count + 1)
    ]


def canned_claims_reply(batch_size: int) -> dict:
    return {"verdicts": [{"id": f"C{n}", "reason": "ok", "verdict": "SUPPORTED"} for n in range(1, batch_size + 1)]}


# ---------------------------------------------------------------- parsing

def test_parse_good_json_lines():
    reply = '{"id": "C1", "reason": "Stated.", "verdict": "SUPPORTED"}\n{"id": "C2", "reason": "Adds a number.", "verdict": "PARTIAL"}'
    parsed = judge.parse_verdicts(reply, ["C1", "C2"])
    assert parsed == {"C1": {"verdict": "SUPPORTED", "reason": "Stated."}, "C2": {"verdict": "PARTIAL", "reason": "Adds a number."}}


def test_parse_fenced_json_with_prose_and_loose_verdicts():
    reply = (
        "Sure, here are the verdicts:\n```json\n"
        '{"id": "C1", "reason": "Different\\n project.", "verdict": "not supported"}\n'
        '{"id": "C2", "reason": "ok", "verdict": "Not-Supported"}\n'
        "```\nLet me know if you need more."
    )
    parsed = judge.parse_verdicts(reply, ["C1", "C2"])
    assert parsed["C1"] == {"verdict": "NOT_SUPPORTED", "reason": "Different project."}
    assert parsed["C2"]["verdict"] == "NOT_SUPPORTED"


def test_parse_array_and_structured_dict():
    array = '```\n[{"id": "C1", "verdict": "PARTIAL", "reason": "x"}, {"id": "C2", "verdict": "SUPPORTED", "reason": "y"}]\n```'
    assert set(judge.parse_verdicts(array, ["C1", "C2"])) == {"C1", "C2"}
    assert judge.parse_verdicts(canned_claims_reply(3), ["C1", "C2"]) == {
        "C1": {"verdict": "SUPPORTED", "reason": "ok"}, "C2": {"verdict": "SUPPORTED", "reason": "ok"},
    }


@pytest.mark.parametrize("reply", [
    "I cannot judge these claims.",
    "{not json at all}",
    '{"id": "C1", "verdict": "MAYBE", "reason": "?"}',
    '{"id": "C9", "verdict": "SUPPORTED", "reason": "unknown id"}',
    "",
])
def test_parse_garbage_gives_nothing(reply):
    assert judge.parse_verdicts(reply, ["C1"]) == {}


# ---------------------------------------------------------------- prompts stay blind

def test_claim_prompts_hold_no_run_or_file_names(team_job):
    _, units = judge.all_units(team_job)
    assert units
    batch = units[: judge.BATCH_SIZE]
    for prompt in (judge.CLAIM_SYSTEM_PROMPT + judge.format_claims(batch), judge.claude_prompt(batch)):
        lowered = prompt.lower()
        for name in FORBIDDEN_IN_PROMPTS + [team_job]:
            if name == "team":
                continue  # the fake cover letter itself says "the team runs"; checked on the template below
            assert name not in lowered, name
        assert "[F" not in prompt  # citations are stripped from the claim text
    template = (judge.CLAIM_SYSTEM_PROMPT + judge.format_claims(make_units(2)) + judge.CLAUDE_OUTPUT_INSTRUCTIONS).lower()
    for name in FORBIDDEN_IN_PROMPTS:
        assert name not in template, name


def test_rubric_prompt_holds_no_run_or_file_names(team_job, sandbox):
    folder = common.job_dir(team_job)
    pack = judge.pack_text(folder)
    prompt = (judge.RUBRIC_SYSTEM_PROMPT + judge.rubric_user_prompt("Posting text.", pack, pack)).lower()
    for name in ["baseline", "openai", "claude", "resume.md", "outputs/", "changelog", "eval_data", team_job]:
        assert name not in prompt, name
    assert "[f" not in prompt and "pack a" in prompt


# ---------------------------------------------------------------- cache and batching

def count_calls(monkeypatch) -> dict:
    calls = {"openai": 0, "claude": 0}

    def fake_structured(task, system_prompt, user_prompt, schema, model_env="", temperature=None):
        calls["openai"] += 1
        return canned_claims_reply(judge.BATCH_SIZE)

    def fake_print(task, prompt, model_env="", fake=None, timeout=0):
        calls["claude"] += 1
        return "\n".join(json.dumps(item) for item in canned_claims_reply(judge.BATCH_SIZE)["verdicts"])

    monkeypatch.setattr(judge.openai_client, "structured_call", fake_structured)
    monkeypatch.setattr(judge.claude_client, "print_call", fake_print)
    return calls


def test_cache_hit_avoids_model_calls(job, monkeypatch):
    calls = count_calls(monkeypatch)
    units = make_units(judge.BATCH_SIZE + 2)  # two batches

    for name in judge.JUDGES:
        first = judge.judge_claims(job, name, units)
        assert all(answer["verdict"] == "SUPPORTED" for answer in first.values())
    assert calls == {"openai": 2, "claude": 2}

    for name in judge.JUDGES:
        assert judge.judge_claims(job, name, units) == first
    assert calls == {"openai": 2, "claude": 2}  # everything came from judge-cache/<judge>.json

    cache = json.loads((common.eval_dir(job) / "judge-cache" / "openai.json").read_text(encoding="utf-8"))
    assert set(cache) == {unit.hash for unit in units}


def test_uncited_units_skip_the_call(job, monkeypatch):
    calls = count_calls(monkeypatch)
    uncited = judge.Unit("team", "resume.md", 1, "Did great things.", [], [])
    results = judge.judge_claims(job, "openai", [uncited])
    assert results[uncited.hash] == {"verdict": "NOT_SUPPORTED", "reason": "no citation"}
    assert calls["openai"] == 0


def test_unparseable_reply_is_retried_once_then_error(job, monkeypatch):
    replies = []

    def garbage(task, prompt, model_env="", fake=None, timeout=0):
        replies.append(prompt)
        return "Sorry, I can't help with that."

    monkeypatch.setattr(judge.claude_client, "print_call", garbage)
    units = make_units(3)
    results = judge.judge_claims(job, "claude", units)
    assert len(replies) == 2  # first try plus one retry
    assert {answer["verdict"] for answer in results.values()} == {judge.ERROR_VERDICT}
    assert common.read_json(judge.cache_path(job, "claude"), default={}) == {}  # errors are never cached


def test_unit_hash_ignores_run_and_tracks_facts():
    team_unit, baseline_unit = make_units(1)[0], make_units(1, run="baseline-openai-1")[0]
    assert team_unit.hash == baseline_unit.hash
    changed = judge.Unit("team", "resume.md", 1, team_unit.text, ["F10"], [{"id": "F10", "text": "Something else."}])
    assert changed.hash != team_unit.hash


# ---------------------------------------------------------------- blind rubric

def test_mapping_round_trip():
    labels = {"A": {"tailoring": 5, "specificity": 4, "tone": 3, "prep_usefulness": 2},
              "B": {"tailoring": 1, "specificity": 2, "tone": 3, "prep_usefulness": 4}}
    scores = judge.deblind(labels, {"A": "baseline-claude-1", "B": "team"})
    assert scores == {"baseline-claude-1": labels["A"], "team": labels["B"]}

    for seed in range(20):
        pair = judge.pair_labels(seed, "baseline-openai-1")
        assert sorted(pair.values()) == ["baseline-openai-1", "team"]
        assert pair == judge.pair_labels(seed, "baseline-openai-1")  # same seed, same mapping
    placements = {judge.pair_labels(seed, "baseline-openai-1")["A"] for seed in range(20)}
    assert placements == {"team", "baseline-openai-1"}  # the team is not always pack A


def test_mapping_is_saved_before_rubric_calls(team_job, sandbox, monkeypatch):
    sandbox.run("baseline/run_baseline.py", "--job", team_job, "--backend", "openai", "--n", "1", check=True)
    seen_mapping = []

    def fake_structured(task, system_prompt, user_prompt, schema, model_env="", temperature=None):
        assert task == judge.RUBRIC_TASK
        seen_mapping.append(common.read_json(judge.mapping_path(team_job)))
        return {"reason": "A is sharper.", "A": {c: 5 for c in judge.CRITERIA}, "B": {c: 2 for c in judge.CRITERIA}}

    monkeypatch.setattr(judge.openai_client, "structured_call", fake_structured)
    rubric = judge.judge_rubric(team_job, judge.run_folders(team_job), seed=1234)

    assert seen_mapping and seen_mapping[0]["seed"] == 1234
    pair = seen_mapping[0]["pairs"]["baseline-openai-1"]
    result = rubric["pairs"][0]
    assert result["scores"][pair["A"]]["tailoring"] == 5 and result["scores"][pair["B"]]["tailoring"] == 2
    assert rubric["mean"]["team"] == result["scores"]["team"]

    with pytest.raises(judge.Refused):
        judge.build_mapping(team_job, ["baseline-openai-1"], seed=99)  # the saved seed is never silently replaced


def test_bad_rubric_scores_are_refused():
    with pytest.raises(judge.ModelError):
        judge.check_scores({"A": {c: 3 for c in judge.CRITERIA}, "B": {**{c: 3 for c in judge.CRITERIA}, "tone": 7}})


# ---------------------------------------------------------------- sampler and agreement

def units_by_run(count_team: int, count_baseline: int) -> dict:
    return {"team": make_units(count_team), "baseline-openai-1": make_units(count_baseline, run="baseline-openai-1")}


def test_sampler_is_deterministic():
    runs = units_by_run(30, 30)
    first = sample_claims.sample_units(runs, seed=6)
    assert first == sample_claims.sample_units(runs, seed=6)
    assert first != sample_claims.sample_units(runs, seed=7)
    assert len(first) == 20
    assert sum(1 for unit in first if unit["id"].startswith("team/")) == 10
    assert [unit["id"].split("/")[0] for unit in first] != ["team"] * 10 + ["baseline-openai-1"] * 10  # shuffled


def test_sampler_takes_all_of_a_small_run():
    sample = sample_claims.sample_units(units_by_run(4, 12), seed=6)
    assert len(sample) == 14
    assert set(sample[0]) == {"id", "text", "facts"}


def test_agreement_math():
    answers = {"a": "SUPPORTED", "b": "PARTIAL", "c": "NOT_SUPPORTED", "d": "SUPPORTED", "e": ""}
    verdicts = {"a": "SUPPORTED", "b": "SUPPORTED", "c": "NOT_SUPPORTED", "e": "PARTIAL", "f": "SUPPORTED"}
    assert sample_claims.agreement(answers, verdicts) == {"compared": 3, "agree": 2, "rate": 0.6667}
    assert sample_claims.agreement({}, verdicts) == {"compared": 0, "agree": 0, "rate": None}


# ---------------------------------------------------------------- end to end

def test_judge_end_to_end(team_job, sandbox):
    sandbox.run("baseline/run_baseline.py", "--job", team_job, "--backend", "openai", "--n", "1", check=True)
    result = sandbox.run("eval/judge.py", "--job", team_job, check=True)
    assert "error" not in result.stderr.lower(), result.stderr

    folder = common.eval_dir(team_job)
    mapping = json.loads((folder / "judge-mapping.json").read_text(encoding="utf-8"))
    assert set(mapping["pairs"]) == {"baseline-openai-1"}

    for name in ("openai", "claude"):
        report = json.loads((folder / f"judge-{name}.json").read_text(encoding="utf-8"))
        assert report["judge"] == name and list(report["summary"]) == ["team", "baseline-openai-1"]
        assert all(row["verdict"] in judge.VERDICTS for row in report["units"])
        assert report["units"][0]["id"] == f"{report['units'][0]['run']}/{report['units'][0]['file']}#1"
        assert (folder / "judge-cache" / f"{name}.json").exists()

    rubric = json.loads((folder / "rubric.json").read_text(encoding="utf-8"))
    assert rubric["criteria"] == judge.CRITERIA and set(rubric["mean"]) == {"team", "baseline-openai-1"}
    pair = mapping["pairs"]["baseline-openai-1"]
    assert rubric["pairs"][0]["scores"][pair["A"]] == rubric["pairs"][0]["labels"]["A"]

    sandbox.run("eval/sample_claims.py", "--job", team_job, check=True)
    sample = json.loads((folder / "human_sample.json").read_text(encoding="utf-8"))
    assert sample["seed"] == 6 and sample["units"]
    answers = {unit["id"]: "SUPPORTED" for unit in sample["units"]}
    common.write_json(folder / "human_check.json", {"saved_at": "now", "answers": answers})
    sandbox.run("eval/sample_claims.py", "--job", team_job, "--agreement", check=True)
    check = json.loads((folder / "human_check.json").read_text(encoding="utf-8"))
    assert check["answers"] == answers
    assert check["agreement"]["openai"]["compared"] == len(answers)


def test_cli_help_and_missing_job(sandbox):
    for script in ("eval/judge.py", "eval/sample_claims.py"):
        assert sandbox.run(script, "--help").returncode == 0
        assert sandbox.run(script).returncode == 2
    assert sandbox.run("eval/judge.py", "--job", "no-such-job").returncode == 1
