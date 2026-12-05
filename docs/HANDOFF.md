# Handoff: Offer Ready build, 2026-12-04 (evening)

For the next Claude Code session that builds this repo. Read this file first, then `docs/DEVIATIONS.md`, then `docs/TUNING.md` (every prompt fix so far, with evidence). `CLAUDE.md` holds the dev rules. Last commit: `5119660`, tagged `baseline-v1` (the frozen baseline prompt).

## Where things stand

| Phase | State |
| --- | --- |
| 0-4 | Done and reviewer-approved (Herdr spike, intake, orchestration, team prompts, web app). |
| 3: real dry runs | **All 6 passed** (analyst, writer, coach, hiring_manager, code_qa, manager). Logs in `tmp/dry_runs/`. Fixes are in `docs/TUNING.md`. |
| 5: showcase run | **Done, with all six agents real**: `jobs/tidewater-analytics-associate-software-engineer-data-platfor-20261204-4`, about 12 min (20:36-20:48). Code track: REVISE, then T03r2, then PASS. Writing track: the Hiring Manager REVISEd out of scope (it asked for the Coach's files), the Writer blocked T02r2, the user told the Manager to close the track with a known issue. Writer: 68/68 claims cited. `final/` and `summary.md` exist; `validate_outputs` OK. |
| 6: baseline, eval, Compare | **Built and verified** (235 tests pass, `npm run build` passes, `smoke_web.py` 99/99). Showcase baselines: OpenAI x2 done (each 19/19 files; `validate_outputs` FAIL, which is a result to report). **Claude x2 was still running** at handoff (see below). Evaluate, judge and sample are not run yet. The phase-reviewer has **not** run yet: run it once, at the end. |
| 7: README, video | Drafts: `README.md` (results marked `[CHECK]`), `docs/VIDEO.md` (shot list with `{placeholders}`), `scripts/results_table.py`, `scripts/fresh_clone_check.sh` (passed 7/7 on `24cac92`; rerun on the latest commit). |

Models (`.env`, never print it): `CLAUDE_MODEL=claude-haiku-5-5` (the user chose light models), Codex agents `gpt-6-luna`, `JUDGE_MODEL=gpt-6.2-sol`, `BASELINE_OPENAI_MODEL=gpt-6-luna`.

Showcase slug, used below as `$S`: `tidewater-analytics-associate-software-engineer-data-platfor-20261204-4`. Harborline is the tuning job (cancelled); the Tidewater jobs `-20261204`, `-2` and `-3` are dry runs.

## Next step 1: make team runs fully hands-off (the user asked for this; approved)

The user wants a run started from the web page to finish with no human input. Three things can still stop a run:

1. **A blocked task makes the Manager wait for a human.** This is the decision-table row "Any task in the track blocked or cancelled: stop and wait" in `team/roles/manager.md`, plus `scripts/fake_manager.py` (`track_next` returns `"stuck"`) and `test_manager_waits_on_blocked_task`. Change it to: a blocked or cancelled task **closes its track with known issues** (the block reason is the issue); a blocked T01 closes both tracks; then `finish_job.py` runs as usual. Update together:
   - `manager.md`: the table row, hard rule 5 ("report it and wait"), the Quality bar and the Done checklist.
   - `fake_manager.py`: the docstring, `track_next` and the blocked-ping message.
   - The test.
   - `finish_job.py`: `track_outcome` and `write_summary`, so blocked tasks and their reasons appear under Known issues. The block reason is stored by `task.py block --reason` (see `set_status` and the note).
   - The `PROTOCOL.md` wording if it mentions waiting.
2. **Permission prompts. The user approved "auto-deny"** on 2026-12-04 for the six team agents only:
   - Claude agents (`scripts/launch.py`, the argv with `--permission-mode acceptEdits --strict-mcp-config`): switch to `--permission-mode dontAsk` and add agent-only allow rules with `--allowedTools`. They must cover the file tools (Edit, Write, Read and the like), `Bash(python scripts/*)`, `Bash(.venv/Scripts/python scripts/*)`, `Bash(pytest *)` and `Bash(python -m pytest *)`, plus the PowerShell equivalents. Don't put Edit or Write in the shared `.claude/settings.json`, because that also changes the developer's own sessions. Check the exact `dontAsk` and `--allowedTools` syntax with `claude --help` first. Test it with one real dry run (`launch.py --real code_qa`, see `docs/TUNING.md` "Dry runs") and confirm that a refused command is denied and not prompted.
   - Codex agents: in `config/codex-worker.toml`, set `approval_policy = "never"` (currently `"on-request"`) and keep `sandbox_mode = "workspace-write"` and `[windows] sandbox = "unelevated"`. Then rerun `scripts/setup.ps1`, which copies it to `~/.codex/offer-ready-worker.config.toml`.
   - Log both in `docs/TUNING.md` and `docs/DEVIATIONS.md`.
3. **The current Herdr panes predate `--strict-mcp-config`.** Relaunch after the changes: `launch.py --close`, then `launch.py`.

Optional, if time allows: a watchdog in `board.py` for a task that stays `in_progress` while its pane is idle. It would re-nudge once, then block the task, and the Manager would then close the track.

Already done after the showcase: `hiring_manager.md` hard rule 5, "Review only the Writer's deliverables". It is logged in TUNING as a post-showcase change.

## Next step 2: finish the comparison (the assignment requires it)

`assignment.txt` lines 18-19: give the same request to a single AI as a baseline, compare, and explain what the team did better or worse. Every command is `[stateful]`: run it once.

```bash
S=tidewater-analytics-associate-software-engineer-data-platfor-20261204-4
ls eval_data/$S/                     # expect baseline-openai-1,2 and baseline-claude-1,2
# Only if baseline-claude-* is missing or incomplete (run_baseline refuses to overwrite):
.venv/Scripts/python baseline/run_baseline.py --job $S --backend claude --n 2
.venv/Scripts/python eval/evaluate.py --job $S        # check --help for exact flags
.venv/Scripts/python eval/judge.py --job $S
.venv/Scripts/python eval/sample_claims.py --job $S
```

Then:
1. **The user** does the 20-claim human check on the Compare page (`/compare/$S`) and records the Compare video segment.
2. Run `.venv/Scripts/python scripts/redact_job.py $S`, then commit the `-public` copy.
3. Run `.venv/Scripts/python scripts/results_table.py --job $S-public` and paste the output into the README Results section.
4. Write Better/Worse in the README honestly. Include:
   - time (team about 12 min, baselines 1-2.5 min) and cost;
   - the out-of-scope Hiring Manager REVISE;
   - the MCP-tool prompt in Code QA;
   - the dry-run failures in TUNING;
   - the baseline `validate_outputs` failures.
5. Fill the `{placeholders}` in `docs/VIDEO.md`.
6. Update `docs/DEVIATIONS.md` with:
   - posting names: Epic is now Harborline, Viasat is now Tidewater (invented companies);
   - `pythonw.exe` and `CREATE_NO_WINDOW` for web ops (this stopped the stray console windows);
   - `--strict-mcp-config`;
   - `run_baseline --n` semantics;
   - the step 1 changes.
7. Rerun `bash scripts/fresh_clone_check.sh` on the new commit. Then run the `phase-reviewer` subagent once (the user wants one review, at the end).

## The user's parts (don't do these unasked)

- Recording the video sessions: Job page and DOCX (ready now); Compare page (after step 2).
- Creating the GitHub repo and pushing. Commit and push only when asked.
- The YouTube upload, resolving the README `[CHECK]` markers, and submitting.

## Running processes at handoff

- The team is still launched in Herdr (the `offer-ready` space). Close it with `launch.py --close` before relaunching for step 1.
- The web dev server (`npm run dev` in `web/`) was started from the previous session and may still be running on port 3000.

## Web front end (changed this session)

- `web/components/FlowSteps.tsx`: a 6-step flow bar under the header (Profile, Team in Herdr, New job, Team at work, Package, Compare), read live from `/api/jobs` and `/api/profile`.
- The home page has a "Now" panel and the team table. "How it works" was removed at the user's request.
- New job has numbered steps and a readiness checklist. The Job page has a pipeline (Plan, Map, Draft, Review, Revise, Package).
- Ops run through `pythonw.exe` with `CREATE_NO_WINDOW` (`web/lib/py.ts`, `scripts/run_op.py`), so no console windows open.

## Fixes made this session (don't reintroduce them)

See `docs/TUNING.md` for evidence. In short:
- Agents run one `python scripts/...` or `pytest ...` command per call. This is the last hard rule in every role file and is also in PROTOCOL rule 9.
- `task.py done` re-encodes outputs as UTF-8, because Codex wrote cp1252.
- The Manager's job line carries its role (`nudge.new_job_text`), so a fresh session doesn't follow the dev CLAUDE.md.
- Manager hard rule 5: route on status and verdicts only.
- `--strict-mcp-config` on Claude agents and on `claude -p`.
- After every dry run, run `launch.py --close`, or the fake Manager keeps acting on real panes.

## How Herdr works here (important, and not what the plan says)

The plan was written for the old `herdr` CLI. The user has the **Herdr desktop app**, which has no `herdr` command. `scripts/herdr_client.py` has an `hc` backend for it (D-2):

- Executables, not on PATH: `%LOCALAPPDATA%\Programs\herdr-core\hc.exe` and `%LOCALAPPDATA%\Programs\herdr-app\herdr-app.exe`. `herdr_client.hc_bin()` and `herdr_app_bin()` find them.
- `herdr-app do space.new` and `pane.split` build the visible `offer-ready` space. Each pane starts a PowerShell that sets the env, because herdr-app has no per-terminal env. `hc send`, `read`, `get`, `keys`, `ls` and `kill` handle everything else. Pane IDs are hc terminal IDs (`t1x`).
- Status: Claude Code and Codex both report `{"app": ..., "state": "idle" | "working" | "done" | "blocked"}`. Fakes and plain programs report none, so fake panes use `.herdr/status/<role>` files.
- Useful by hand: `"$LOCALAPPDATA/Programs/herdr-core/hc.exe" ls --table`, `hc read <t> --lines 0` (the visible screen only), `hc get <t> --json`.
- `hc run --bg --name X --no-parent ...` makes a hidden terminal that doesn't show in the user's window. It's good for probing an agent without disturbing the user. Kill it and `hc rm` it afterwards.
- `herdr-app` only shows spaces the user can see. Create visible spaces only for real launches, with `"focus": false`.

## Earlier Herdr and Codex problems (fixed; don't reintroduce them)

1. **Codex 0.174 profiles** now live in their own file, `~/.codex/offer-ready-worker.config.toml`, written by `scripts/setup.ps1` from `config/codex-worker.toml`. A `[profiles.x]` table in `config.toml` makes `--profile` fail.
2. **Worker model** is `gpt-6-luna`. `gpt-5-codex` is refused for ChatGPT logins.
3. **Codex `/new` opens a menu**: "Where should the new conversation run?". `nudge.py` answers it with Enter, which keeps the current folder. Typing the task into the menu created a git worktree and lost the slug (Analyst attempt 1).
4. **The Enter after a pasted task line can be dropped** by a freshly reset agent. `HcBackend.run` checks that a turn started and presses Enter once more if it didn't (Analyst attempt 2).
5. **The Codex "elevated" Windows sandbox can't run the venv Python**: the per-user Python 3.10 install is unreadable to the sandbox user. The worker profile sets `[windows] sandbox = "unelevated"`. **The user explicitly chose this.** The permission classifier blocked me from making that change unasked; it's a user decision. Don't change sandbox or permission settings without asking.
6. **Codex refuses work that isn't a task.** `AGENTS.md` sends it to `team/PROTOCOL.md`, which limits writes to an assigned task's outputs. That's intended. To probe Codex, ask for read-only things.

## Environment and data

- **Native Windows** (D-1). Use `.venv/Scripts/python`. Git Bash and PowerShell are both available.
- **`.env`**: never read it into output. To check a value is set, use `grep -c '^KEY=.'`. Set now: `OPENAI_API_KEY` (renewed today), `CLAUDE_MODEL=claude-haiku-5-5` (light models), `FACTS_MODEL=gpt-5.4-mini-2026-03-17`, `BASELINE_OPENAI_MODEL=gpt-6-luna`. `JUDGE_MODEL=gpt-6.2-sol`. The key's model list includes `gpt-6.2-sol`, `gpt-6.2-astra` and `gpt-5.5-pro`, among others.
- **Logins**: Claude Code (Pro) and Codex (ChatGPT) are signed in. Claude Code and Codex both trust the repo folder.
- **Test data is invented** (D-8): Jordan Avery's resume (`profile/`, git-ignored, approved with 35 facts, all verified), and `postings/harborline.md` and `postings/tidewater.md`. Both companies are invented and listed in `postings/companies.txt`.
- **Sandboxes**: tests and `smoke_web.py` build throwaway roots with `make_sandbox.py` and use the `local` pane backend, so they never touch the user's Herdr window or real data.

## Tool gotchas in this environment

- In Git Bash heredocs, a `"\n"` inside Python source sometimes becomes a real newline. Use the Edit tool for code that contains `\n`, or write a script file.
- Git Bash rewrites args that start with `/` (`/new` becomes `C:/Program Files/Git/new`) when calling Windows programs. Call `hc send ... /new` from Python, or set `MSYS_NO_PATHCONV=1`.
- The console is cp1252. Set `PYTHONIOENCODING=utf-8` when printing agent screens (box-drawing characters).
- Codex writes files with a UTF-8 BOM (seen in `requirements_map.md`). The validator copes. Watch for it if something parses the first line strictly, such as front matter or pandoc input.

