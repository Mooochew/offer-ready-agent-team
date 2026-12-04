# Phase 3 — Team prompts

**Goal:** the six role files, the shared protocol and the templates. This is where most of the prompt-engineering grade lives. Each role is proven alone, with fakes around it, before the whole team runs.

**Agent gate (reviewer checks):**
- `lint_roles.py` passes.
- Each of the six roles has completed one dry run as the only real agent, with no permission prompts, and `validate_outputs.py` passed on what it produced. The logs are saved in `tmp/dry_runs/` as evidence.

**Phase complete (after your steps):**
- You've read all six role files and any changes you asked for are made (re-linted and re-dry-run).

## You do first

- Phase 2 is tagged.
- `postings/companies.txt` lists the showcase and third-posting company names, one per line (it's gitignored).
- An OpenAI usage limit is set. This phase runs real agents for the first time.
- An Epic job exists with every upstream output in place: submit it, let the fake team run it to completion, and keep the folder.

## Agent steps

1. **`team/PROTOCOL.md`** (~20 lines):
   - Read only your task's `inputs`; write only your folder.
   - `task.py start` first, `task.py done` last.
   - Never call `herdr`; never request a permission escalation.
   - Change logs and gaps go in `changelog.md`; counts come from `request.md`.
2. **`team/templates/role.md`:** headings Job · Inputs · Outputs · Quality bar · Process · Examples · Done checklist. Then finish `task.md` and `review.md`. A review ends with `verdict: PASS|REVISE` and numbered issues, each giving location, problem and required fix.
3. **Six role files** in `team/roles/`, all from the template. Use the techniques table in PLAN.md 5, and list the techniques each file uses in an HTML comment at the top, so the write-up can cite it.
   - **manager.md:** the exact procedure `fake_manager.py` implements (IDs, order, cap, assembly), plus the backup rule (`task.py list` before ending a turn, `task.py wait` while waiting).
   - **analyst.md:** output schema for `requirements_map.md` (must-haves, nice-to-haves, keywords, interview topics, each mapped to fact IDs or marked GAP).
   - **writer.md:** claim-unit definition, citation rule, length limits, your resume's section order kept, a few-shot pair (grounded vs. inflated bullet, with why), one STAR example, and the "gap, don't invent" rule.
   - **coach.md:** Python only, topics from the requirements map, file layout `problems/pNN.md`, `solutions/pNN.py`, `tests/test_pNN.py`, tests must pass locally before done.
   - **hiring_manager.md:** chain-of-verification steps (run `check_citations.py` → list claim units → check each against cited facts → score the rubric with anchored 1–5 descriptions → verdict rule), plus one sample review.
   - **code_qa.md:** run the Coach's tests, write its own edge-case tests in `reviews/qa_tests/` from the problem statements before reading solutions, the verdict rule, one sample review.
   - Examples use invented people and jobs, never your real facts.
4. **`scripts/lint_roles.py`:** every role file has all template headings, a Done checklist, an Outputs section matching PLAN.md 4.7, no reference to paths outside the job folder except `team/` and `scripts/`, and no mention of the showcase or third-posting company. The names come from a gitignored `postings/companies.txt` you fill in, so the names themselves never get committed.
5. **`scripts/validate_outputs.py <job> [--role]`:** the contract checker reused in Phases 5–6. Checks expected files, counts from `request.md`, word and char limits on stripped text, citations (via `check_citations.py`), verdict lines, and that the Coach's pytest passes.
6. **`scripts/dry_run.py <role> <job>`:**
   - Sets `ACTIVE` to the job and creates `.herdr/dry_run`, so the board sends no pings and the fake manager stays idle.
   - Resets that role's task to `todo` (or creates it) and dispatches it through `nudge.py`.
   - Waits for done or blocked, runs `validate_outputs.py --role`, saves a log to `tmp/dry_runs/`, removes the marker, and restores `ACTIVE` to what it was before (usually empty).
   - **Manager dry run** is different: `launch.py --real manager` with every worker fake, then a normal `submit_job.py` on a fresh Epic job. The marker isn't used, and the run must complete like the Phase 2 fake run.
7. **Dry runs**, one role at a time, with `launch.py --real <role>` (fakes elsewhere): Analyst → Writer → Coach → Hiring Manager → Code QA → Manager.
   - After each run, read the output.
   - If it fails validation, reads badly, or stopped at a permission prompt, make the smallest fix (prompt edit or allowlist line) and rerun.
   - Log every change in `docs/TUNING.md` (date, role, problem, edit).

Parallel: in step 3, writer + hiring_manager and coach + code_qa can be drafted by two subagents. The main session keeps manager.md and checks that both pairs agree on the review format.

## Verification

```bash
.venv/bin/pytest -q
.venv/bin/python scripts/lint_roles.py
.venv/bin/python scripts/dry_run.py analyst <epic-job>   # [stateful] real agent; one per role
ls tmp/dry_runs/
```

## You do after

- Read all six role files. They're the heart of the grade, so ask Claude to change anything that sounds off. Claude re-lints and re-dry-runs any role it edits.
- Look at one real Writer output and one real Hiring Manager review.

## Review checklist

- Every role file has Job, Inputs, Outputs, Quality bar (the assignment's four required parts), plus Process and Done checklist.
- `manager.md` and `fake_manager.py` describe the same procedure. Check IDs, order, cap and assembly steps line by line.
- The writer and hiring manager files define claim units identically, matching PLAN.md 4.10 and `check_citations.py`.
- No role file contains real personal data or the showcase company's name.
- Each dry-run log shows a pass from `validate_outputs.py` and no permission prompt.
- `docs/TUNING.md` exists and lists each change.

## Watch out for

- Overfitting to Epic. Write rules about what good output is, never about Epic's content.
- Long role files get skimmed by agents. Keep each one under about 150 lines, with the hard rules near the top.
