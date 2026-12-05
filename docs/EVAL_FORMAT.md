# Evaluation file formats (Phase 6)

The contract between `baseline/run_baseline.py`, `eval/evaluate.py`, `eval/judge.py`, `eval/sample_claims.py`, the `/api/compare/[slug]` routes and the Compare page. Change a shape here first, then in every reader.

All files live in `eval_data/<slug>/` (`common.eval_dir(slug)`). All JSON is UTF-8, written with `common.write_json`.

## Runs

A **run** is a folder laid out like a job: `request.md`, `profile/fact_bank.md`, `outputs/writer/...`, `outputs/coach/...`. `validate_outputs.py <folder>` and `check_citations.py <folder>/outputs/writer` work on any run.

| Run name | Folder |
| --- | --- |
| `team` | `jobs/<slug>/` (its `outputs/` hold the latest round of every deliverable; `log.md`, `tasks/` and `reviews/` give process stats) |
| `baseline-<backend>-<k>` | `eval_data/<slug>/baseline-<backend>-<k>/`, backend `openai` or `claude`, k = 1, 2, ... |

Run order everywhere (tables, JSON keys): `team`, then baselines sorted by backend (`openai` first) and number.

A baseline folder also holds `reply.md` (the raw reply) and `run.json`:

```json
{
  "slug": "...", "backend": "openai", "run": 1, "model": "gpt-6-luna",
  "finished_at": "2026-12-04T18:30:00", "duration_s": 41.2, "prompt_sha256": "...",
  "split": {"written": ["outputs/writer/resume.md", "..."], "missing": [], "unexpected": []},
  "validation": {"ok": true, "roles": {"writer": {"ok": true, "checks": [{"role": "writer", "check": "...", "ok": true, "detail": ""}]}, "coach": {"...": "..."}}}
}
```

## `metrics.json` (written by `eval/evaluate.py`)

```json
{
  "slug": "...",
  "generated_at": "2026-12-04T18:40:00",
  "keywords": ["Python", "REST APIs", "..."],
  "runs": {
    "team": {
      "folder": "jobs/<slug>",
      "contract": {"ok": true, "failed": ["writer: resume <= 600 words"]},
      "citations": {"units": 62, "cited": 62, "unknown_ids": 0, "coverage": 1.0},
      "keywords": {"found": ["Python"], "missing": ["Kafka"], "coverage": 0.8},
      "limits": {
        "resume_words": {"value": 424, "max": 600, "ok": true},
        "cover_letter_words": {"value": 192, "max": 350, "ok": true},
        "linkedin_note_chars": {"value": 242, "max": 300, "ok": true},
        "star_answers": {"value": 5, "expected": 5, "ok": true},
        "problems": {"value": 4, "expected": 4, "ok": true},
        "questions": {"value": 5, "expected": 5, "ok": true},
        "all_ok": true
      },
      "tests": {"problems": {"p01": {"passed": 8, "failed": 0, "ok": true}}, "pass_rate": 1.0},
      "process": {
        "tasks": 9, "revision_rounds": 2, "duration_s": 1820,
        "reviews": [{"id": "T04", "verdict": "REVISE", "issues": 3}, {"id": "T04r2", "verdict": "PASS", "issues": 0}]
      }
    },
    "baseline-openai-1": {"...": "same keys; process is null"}
  }
}
```

- `contract.failed`: the `"<role>: <check>"` names of failing `validate_outputs.py` checks (roles writer and coach).
- `citations`: from `check_citations.py` on `<run>/outputs/writer`. `coverage` = cited / units (0 when there are no units).
- `keywords`: case-insensitive whole-phrase match of each frozen keyword (`eval_data/<slug>/keywords.json`, `{"keywords": [...]}`) in the run's writer deliverables (resume, cover letter, outreach, STAR) with citations stripped. `coverage` = found / total.
- `limits`: a value that does not apply (deliverable not requested) is `null`; a missing file gives `value: null, ok: false`.
- `tests.problems`: the run's own `outputs/coach/tests/test_pNN.py` against its own solutions, one pytest call per file. `pass_rate` = problems whose tests all pass / problems requested.
- `process`: team only (`null` for baselines). From `tasks/` (count, rounds) and `reviews/` (verdicts via `task.parse_review`); `duration_s` = last `done` minus first `start` in `log.md`.

## Claim units

The units judged and sampled are the ones `check_citations.claim_units()` finds in `outputs/writer/` (resume, cover letter, outreach, STAR). A unit's **id** is `<run>/<file>#<n>` (n counts from 1 within the file). Its **hash** is the sha256 of `stripped text + "\n" + the cited facts' lines`, so the cache survives reruns.

## `judge-openai.json` and `judge-claude.json` (written by `eval/judge.py`)

```json
{
  "judge": "openai",
  "model": "gpt-6.2-sol",
  "generated_at": "...",
  "units": [
    {"id": "team/resume.md#3", "run": "team", "file": "resume.md", "n": 3, "hash": "...",
     "text": "Built a REST endpoint in Python (FastAPI) ...", "cites": ["F10"],
     "verdict": "SUPPORTED", "reason": "F10 states exactly this."}
  ],
  "summary": {
    "team": {"units": 62, "supported": 58, "partial": 3, "not_supported": 1, "unsupported_rate": 0.016}
  }
}
```

- `verdict` is `SUPPORTED`, `PARTIAL` or `NOT_SUPPORTED`, or `ERROR` when a judge gave no usable answer after one retry (not cached; `judge.py` exits 1 and a rerun retries it). Each summary also has an `errors` count. Units whose cited IDs are all missing from the fact bank are `NOT_SUPPORTED` without a call. A unit with no citations is `NOT_SUPPORTED` without a model call (reason `"no citation"`).
- `text` is the unit with citations stripped. The judge prompt holds only that text and the cited facts' text, never file, folder, run or tool names.
- `unsupported_rate` = not_supported / units.
- Cache: `eval_data/<slug>/judge-cache/<judge>.json`, `{"<hash>": {"verdict": "...", "reason": "..."}}`.

## `judge-mapping.json` and `rubric.json` (blind A/B rubric, OpenAI judge)

`judge-mapping.json`, saved before any rubric call:

```json
{"seed": 1234, "pairs": {"baseline-openai-1": {"A": "team", "B": "baseline-openai-1"}, "baseline-claude-1": {"A": "baseline-claude-1", "B": "team"}}}
```

`rubric.json`:

```json
{
  "model": "gpt-6.2-sol",
  "generated_at": "...",
  "criteria": ["tailoring", "specificity", "tone", "prep_usefulness"],
  "pairs": [
    {"baseline": "baseline-openai-1",
     "labels": {"A": {"tailoring": 4, "specificity": 5, "tone": 4, "prep_usefulness": 4}, "B": {"...": 3}},
     "scores": {"team": {"tailoring": 4, "...": 5}, "baseline-openai-1": {"tailoring": 3, "...": 3}},
     "reason": "one or two sentences from the judge"}
  ],
  "mean": {"team": {"tailoring": 4.0, "...": 4.5}, "baseline-openai-1": {"tailoring": 3.0}}
}
```

The judge sees two packs labeled only A and B (stripped deliverables, writer and coach), the posting, and the anchored criteria. `scores` are de-blinded from `labels` through the mapping. `mean.team` averages the team's scores over all pairs.

## Human check

`eval_data/<slug>/human_sample.json` (written by `eval/sample_claims.py`, fixed seed, 10 units from `team` and 10 from `baseline-openai-1`, shuffled together so the source is hidden):

```json
{"seed": 6, "units": [{"id": "team/resume.md#3", "text": "...", "facts": [{"id": "F10", "text": "..."}]}]}
```

`eval_data/<slug>/human_check.json` (saved by the Compare page form):

```json
{
  "saved_at": "...",
  "answers": {"team/resume.md#3": "SUPPORTED"},
  "agreement": {
    "openai": {"compared": 20, "agree": 18, "rate": 0.9},
    "claude": {"compared": 20, "agree": 17, "rate": 0.85}
  }
}
```

Agreement counts a unit when both the human answer and the judge's verdict exist and are real verdicts (not `ERROR`), and agree only on the exact same verdict. `rate` is `null` when `compared` is 0. `eval/sample_claims.py --agreement` computes it, and the page calls that script after saving.
