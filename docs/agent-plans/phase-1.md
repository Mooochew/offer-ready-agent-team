# Phase 1 — Repo skeleton and intake scripts

**Goal:** the folder structure, shared libraries, test sandbox, permission files, and the CLIs that turn your resume into an approved fact bank and a posting into a job folder.

**Agent gate (reviewer checks):**
- Unit tests pass against a temp sandbox.
- Every CLI below has `--help`.
- `.claude/settings.json` and `AGENTS.md` exist as PLAN.md 4.6 describes.

**Phase complete (after your steps):**
- Your real fact bank is approved (`profile/approved.json` matches the current files).
- A job folder for the Epic posting was created with `submit_job.py --no-nudge` and then cancelled.

## You do first

- Phase 0 is tagged.
- Put your current resume (PDF or DOCX) in `profile/uploads/`.
- Save posting texts as `postings/epic.md` (dev), `postings/viasat.md` (showcase) and, if you've picked it, `postings/third.md`.

## Agent steps

1. **Skeleton and config:**
   - Every folder from PLAN.md 4.6, plus `tests/`, `tests/fixtures/`, `postings/`.
   - `.gitignore` additions: `profile/`, `jobs/*`, `eval_data/*`, `postings/*` except `postings/epic.md` and `postings/viasat.md`. Exceptions for the public showcase job come in Phase 6.
   - `.env.example`, `requirements.txt`.
   - **`.claude/settings.json`:** the allowlist from PLAN.md 4.6 (`Bash(python3 scripts/*)`, `Bash(.venv/bin/python scripts/*)`, `Bash(herdr *)`, `Bash(pytest *)`, `Bash(python3 -m pytest *)`, `Bash(.venv/bin/pytest *)`).
   - **`AGENTS.md`:** one line telling team agents to follow `team/PROTOCOL.md`.
2. **`scripts/common.py`:**
   - Repo root (honors a `REPO_ROOT` env override) and every path helper (`job_dir(slug)`, `eval_dir(slug)`, `profile_dir()`).
   - Slug validation (`^[a-z0-9-]+$`) and slug creation (`<company>-<role>-<yyyymmdd>`, made unique).
   - `.env` loading, reading and writing `jobs/ACTIVE`, `append_log(slug, line)`.
3. **`scripts/openai_client.py`:** one thin wrapper for structured-output calls, with the model taken from env. With `OFFER_READY_FAKE_MODELS=1` it returns canned outputs from `tests/fixtures/model_outputs/`.
4. **`scripts/make_sandbox.py <dir> [--force]`:** builds a throwaway repo root from fixtures (an invented resume, fact bank, approval and posting), with `scripts/`, `eval/`, `baseline/` and `team/` symlinked from the real repo so code resolves. Refuses if `<dir>` exists unless `--force`. Every test and later smoke script uses it.
5. **`scripts/parse_resume.py <file> | --text <file>`:** PDF via `pypdf`, DOCX via `python-docx`, or pasted text. Writes `profile/resume.md`, normalizing whitespace but keeping line breaks and headings.
6. **`scripts/draft_facts.py [--force]`:**
   - One structured-output call (schema: list of `{id, text, source}`). Prompt rules: atomic facts, no inference, numbers copied exactly, `source` is an exact quote.
   - Verifies every `source` is a substring of `resume.md` after whitespace normalization only, and sets `verified: true|false`.
   - Writes `profile/fact_bank.json`, the source of truth. Refuses if it already exists unless `--force`, and backs up the old file.
7. **`scripts/facts.py`:**
   - `list`, `add "<text>"` (source `added by you`, counts as verified), `edit F08 "<text>"` (keeps the source; resets approval), `delete F08` (IDs never reused).
   - `accept F08`: marks an unverified fact `accepted_unverified` after you've checked it.
   - `render`: writes `profile/fact_bank.md`, the format agents read (PLAN.md 4.10).
8. **`scripts/approve_profile.py [--check]`:** `--check` only verifies `approved.json` matches and exits 0/1. Otherwise it runs `render`, refuses while any fact is unverified and not accepted, then writes `profile/approved.json` (timestamp + sha256 of `fact_bank.json`, `fact_bank.md` and `resume.md`).
9. **`eval/draft_keywords.py --posting <file> --out <file>`:** one structured-output call returning 15–30 keywords and skills.
10. **`scripts/submit_job.py --posting <file> [--url] [--notes <file>] [--mode full|short] [--keywords <file>] [--no-nudge]`:**
    - Refuses if the profile isn't approved, `approved.json` doesn't match, `ACTIVE` is set, or (in full mode) `--keywords` is missing.
    - Creates `jobs/<slug>/` (PLAN.md 4.3) with `posting.md`, `company_notes.md`, `request.md` (mode, counts, and `team_hash`: the tree hash from `git rev-parse HEAD:team`, or `untracked` while `team/` isn't committed yet) and a `profile/` copy.
    - Writes `eval_data/<slug>/keywords.json` (frozen) and `eval_data/<slug>/meta.json` (flags the team must not see).
    - Sets `ACTIVE` and writes the first log line, including where the submit came from (`--origin ui|cli`, default `cli`).
    - The reset-and-nudge step is a stub until Phase 2, so `--no-nudge` is the only working mode for now.
11. **`scripts/cancel_job.py [<slug>]`:** marks the job cancelled and clears `ACTIVE`. Phase 2 adds cancelling the tasks.
12. **Tests:**
    - Run in a `make_sandbox.py` temp root with fake models, using only invented fixtures (`resume_sample.pdf`, `.docx`, `.md`, a fake posting).
    - Cover: the quote check (exact, whitespace-only difference, missing), ID stability across delete and add, `accept`, approval hash mismatch after `edit`, `--force` and backups, every submit refusal, slug validation and uniqueness.

Parallel: after steps 1–4, steps 5–8 (intake) and steps 9–11 (jobs) can go to two subagents.

## Verification

```bash
.venv/bin/pytest -q
.venv/bin/python scripts/parse_resume.py profile/uploads/<your file>   # [stateful]
.venv/bin/python scripts/draft_facts.py                                # [stateful] paid call, run once
.venv/bin/python scripts/facts.py list
```

## You do after

1. Read `facts.py list`. Fix wrong facts with `edit`, `accept` any unverified fact you've checked, and `add` project details and STAR story material.
2. `.venv/bin/python scripts/approve_profile.py`
3. `.venv/bin/python eval/draft_keywords.py --posting postings/epic.md --out tmp/epic_keywords.json`, then edit the file.
4. `.venv/bin/python scripts/submit_job.py --posting postings/epic.md --keywords tmp/epic_keywords.json --no-nudge`
5. Look at the new `jobs/<slug>/` folder, then run `cancel_job.py`.

## Review checklist

- `fact_bank.json` is the only source of truth; `fact_bank.md` is always generated by `render`.
- The quote check is real code, tested with a missing quote.
- `submit_job.py` refuses after an `edit` that wasn't re-approved.
- Keywords and flags are written to `eval_data/`, not the job folder.
- `request.md` records `team_hash` and the mode's counts.
- Tests never write into the real `profile/`, `jobs/` or `eval_data/`.

## Watch out for

- PDF resumes with two columns parse out of order. If `resume.md` looks scrambled, paste the text instead (`--text`).
- Don't let `draft_facts.py` "improve" wording. A fact that doesn't match its source is a bug.
