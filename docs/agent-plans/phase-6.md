# Phase 6 — Baseline, evaluation and the Compare page

**Goal:** a fair single-prompt baseline on both model families, a scoring pipeline, a Compare page that shows the results, and a redacted public copy of the showcase job.

**Agent gate (reviewer checks):**
- Unit tests pass.
- `baseline-v1` is tagged before any Viasat baseline exists.
- The Compare page builds and smoke-tests against a sandbox with fake models.
- `redact_job.py` is tested on fixtures.

**Phase complete (after your steps):**
- The Compare page for the Viasat job shows the team run against 4 baseline runs with every metric from PLAN.md 4.11, plus your 10 + 10 human check.
- The redacted public copy of the job and its eval data is committed.

## You do first

- Phase 5 is done and the showcase job exists.
- Put `JUDGE_MODEL` (the strongest OpenAI model you can use) in `.env`.

## Agent steps

1. **`baseline/prompt.md`:** one well-engineered prompt with placeholders for the posting, company notes, resume and fact bank. It states every deliverable, the counts, the limits, the claim-unit and citation rule, and the `=== FILE: <path> ===` contract. It never mentions the team or the evaluation.
2. **`baseline/run_baseline.py --job <slug> --backend openai|claude --n <k>`:**
   - Reads only the job's frozen inputs.
   - openai backend: one API call with `BASELINE_OPENAI_MODEL`.
   - claude backend: through **`scripts/claude_client.py`**, the one wrapper for `claude` in print mode with the pinned model and tools turned off (exact flags from `spike/RESULTS.md`, Phase 0 check 8). It always runs from a temp directory and honors `OFFER_READY_FAKE_MODELS=1`. The judge uses it too.
   - Splits the reply into `eval_data/<slug>/baseline-<backend>-<k>/` using the team's output layout, then runs `validate_outputs.py` and records the result (a broken contract is a result, not a retry).
   - Refuses to overwrite an existing run folder.
3. **Dry run** the baseline once on the Epic job and fix the prompt only for contract-following problems. Log it in `docs/TUNING.md`, then tag `baseline-v1`.
4. **`eval/evaluate.py --job <slug>`:** for the team output and each baseline, computes citation coverage, keyword coverage (frozen keywords), limits respected, own-test pass rate per problem, and process stats (team only, from `log.md`). Writes `metrics.json`.
5. **`eval/judge.py --job <slug>`:**
   - **Claims:** each claim unit plus its cited facts goes to the OpenAI judge and the Claude judge (print mode, no tools, run from a temp directory). Verdict: SUPPORTED, PARTIAL or NOT_SUPPORTED with a one-line reason. Stripped text only, with no file or folder names that reveal the source. Results are cached per unit hash.
   - **Rubric:** blind A/B of team vs. each baseline with a random label mapping saved to `judge-mapping.json`. Scores 1–5 on tailoring, specificity, tone and prep usefulness, with anchored descriptions in the prompt.
   - Writes `judge-openai.json`, `judge-claude.json` and `rubric.json`.
6. **Human check:** `eval/sample_claims.py` samples 10 claim units each from the team and from `baseline-openai-1` with a fixed seed. The Compare page form saves `human_check.json` and computes agreement with each judge.
7. **Compare page and routes:**
   - Run buttons (baselines, evaluate, judge) as background ops with status.
   - Metrics table: rows are metrics, columns are the team and each baseline run.
   - Side-by-side viewer per deliverable, with NOT_SUPPORTED units highlighted.
   - The human-check form, and a methodology box stating the limitations from PLAN.md 4.11.
8. **`scripts/redact_job.py <slug>`:**
   - Copies the job and its `eval_data` to `<slug>-public`, stripping email, phone and street address from every text file (`.md`, `.json`, `.txt`, including the fact bank, judge files and raw baseline replies).
   - Rebuilds every `.docx` from the redacted markdown.
   - Adds `.gitignore` exceptions for exactly those two folders.
9. **Tests:** delimiter splitting (missing and extra files), refusal to overwrite, metric functions on fixtures, judge parsing with mocked responses, blind mapping round-trip, sampler determinism, and redaction (including that no `.docx` keeps the original text).

Parallel: once step 4 fixes the `metrics.json` and judge JSON shapes, steps 4–6 (scoring) and step 7 (page) can go to separate subagents.

## Verification

```bash
.venv/bin/pytest -q
cd web && npm run build && cd .. && bash scripts/smoke_web.sh
git tag | grep baseline-v1
```

## Run once (not verification)

Run once from the Compare page or the CLI, after the agent gate. Never as a re-check, since these create runs or rewrite results:

```bash
.venv/bin/python baseline/run_baseline.py --job <viasat-slug> --backend openai --n 2   # [stateful]
.venv/bin/python baseline/run_baseline.py --job <viasat-slug> --backend claude --n 2   # [stateful]
.venv/bin/python eval/evaluate.py --job <viasat-slug>                                  # [stateful] rewrites metrics.json
.venv/bin/python eval/judge.py --job <viasat-slug>                                     # [stateful]
```

## You do after

1. Start the baseline, evaluate and judge runs from the Compare page (or tell Claude to run the "Run once" commands once).
2. Read the numbers critically. Do they match what you see in the side-by-sides?
3. Do the 10 + 10 human check in the form.
4. `redact_job.py <viasat-slug>`, check the public copy by eye, and tell Claude to commit it.

## Review checklist

- The baseline prompt was tuned only on Epic, and `baseline-v1` predates every Viasat baseline folder (compare tag date with folder timestamps).
- Baseline runs read only the job's frozen inputs, never `eval_data/` or team outputs.
- The judges see stripped text only, and the rubric is blind (the mapping is saved separately and labels are randomized).
- Every baseline run is reported, including any that broke the contract.
- Keyword coverage uses the keywords frozen at submit.
- The Compare methodology box states: one team run, team can run tests, judge families, Python-only problems.
- The public copy has no email or phone. Check with `grep -rnE "[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}|\(?[0-9]{3}\)?[-. ][0-9]{3}[-. ][0-9]{4}"` over the two public folders, and confirm the `.docx` files were rebuilt.

## Watch out for

- `claude` CLI flags change between versions. Use the flags Phase 0 recorded, not memory.
