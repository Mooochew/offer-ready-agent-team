# Handoff: Offer Ready build, 2026-12-04

For the next Claude Code session that builds this repo. Read this file first, then `docs/DEVIATIONS.md` (D-1 to D-8), then the phase plan you're working on. `CLAUDE.md` holds the dev rules. Last commit at handoff: `226b158`.

## Where things stand

| Phase | State |
| --- | --- |
| 0: Herdr spike | Done on the Herdr desktop app. Results in `spike/RESULTS.md` (7/9 pass; the 2 "fails" are explained in its addendum). |
| 1: setup, intake | Done. Reviewer approved. |
| 2: orchestration, fake team | Done. Reviewer approved. `pytest -m herdr` passes in real Herdr. |
| 3: team prompts, dry runs | Built and reviewer-approved. **Real dry runs: 1 of 6 done** (Analyst PASS). The other five are next. |
| 4: web app | Done. Reviewer approved after one fix round. `scripts/smoke_web.sh` passes 62 checks. |
| 5 | **No plan file exists** (`docs/agent-plans/` has no `phase-5.md`). Ask the user before inventing one. |
| 6: baselines, eval, compare | Not started. `/api/compare/[slug]` returns 501. |
| 7 | Not started. |

Tests: `.venv/Scripts/python -m pytest -q` gives 150 passed, 1 deselected (about 2 min). The deselected test is the Herdr one: `pytest -m herdr` runs it and opens a space in the user's Herdr window.

## What's left for the assignment (assignment.txt) to be done

1. The remaining dry runs: writer, coach, hiring_manager, code_qa, then the manager (below).
2. One full run with every agent real on one posting (the plan's Phase 5 "showcase job"; there's no plan file). It must show at least one REVISE, then a revision, then PASS. This is what the demo video films.
3. Phase 6: the single-prompt baseline (OpenAI and Claude), scoring, and the Compare page. This is the assignment's "demonstration of value" requirement. `JUDGE_MODEL` must be chosen with the user.
4. Phase 7: a README (scenario, team design, how to run it, the prompt-engineering techniques used, and honest results: where the team did better or worse). There is no root README yet.
5. The user's parts: a GitHub repo (no remote yet; push when asked), the 1-2 minute video, and tags.

## The immediate next step: the remaining real dry runs

Each dry run is `[stateful]`: run it once, keep its log. The order and commands are in `docs/TUNING.md` ("Dry runs"). The job to use already exists and is the active job:

```
jobs/harborline-logistics-software-engineer-i-backend-new-graduate-20261204   (T01 done by the real Analyst)
```

Run each one as below. Launching takes a few seconds; check `scripts/team_status.py` shows `"online": true` before starting.

```bash
.venv/Scripts/python scripts/launch.py --close            # always start from a clean team
.venv/Scripts/python scripts/launch.py --real writer      # one real role; the rest are fake
.venv/Scripts/python scripts/dry_run.py writer harborline-logistics-software-engineer-i-backend-new-graduate-20261204 --timeout 1200
```

Remaining, in order: **writer (Claude), coach (Codex), hiring_manager (Codex), code_qa (Claude)**. Then the **manager** (Claude) with a fresh job:

```bash
.venv/Scripts/python eval/draft_keywords.py --posting postings/tidewater.md --out tmp/tidewater_keywords.json
.venv/Scripts/python scripts/launch.py --real manager
.venv/Scripts/python scripts/dry_run.py manager --posting postings/tidewater.md --keywords tmp/tidewater_keywords.json
```

Run dry runs in the background, then check on the pane with `hc read`/`hc get` after about 30-45 s. Don't wait out the 20-minute timeout. If the agent stopped early, mark the task blocked (`task.py --job <slug> block <ID> --reason ...`). `dry_run.py` then ends cleanly and restores `ACTIVE` and `job.json`. Read the pane, find the cause and fix it. Log each problem and fix as a row in the `docs/TUNING.md` table.

Logs go to `tmp/dry_runs/<role>-<stamp>.md`. The good Analyst log is `analyst-20261204-174403.md`; the two earlier ones are the failed attempts described below.

## How Herdr works here (important, and not what the plan says)

The plan was written for the old `herdr` CLI. The user has the **Herdr desktop app**, which has no `herdr` command. `scripts/herdr_client.py` has an `hc` backend for it (D-2):

- Executables, not on PATH: `%LOCALAPPDATA%\Programs\herdr-core\hc.exe` and `%LOCALAPPDATA%\Programs\herdr-app\herdr-app.exe`. `herdr_client.hc_bin()` and `herdr_app_bin()` find them.
- `herdr-app do space.new` and `pane.split` build the visible `offer-ready` space. Each pane starts a PowerShell that sets the env, because herdr-app has no per-terminal env. `hc send`, `read`, `get`, `keys`, `ls` and `kill` handle everything else. Pane IDs are hc terminal IDs (`t1x`).
- Status: Claude Code and Codex both report `{"app": ..., "state": "idle" | "working" | "done" | "blocked"}`. Fakes and plain programs report none, so fake panes use `.herdr/status/<role>` files.
- Useful by hand: `"$LOCALAPPDATA/Programs/herdr-core/hc.exe" ls --table`, `hc read <t> --lines 0` (the visible screen only), `hc get <t> --json`.
- `hc run --bg --name X --no-parent ...` makes a hidden terminal that doesn't show in the user's window. It's good for probing an agent without disturbing the user. Kill it and `hc rm` it afterwards.
- `herdr-app` only shows spaces the user can see. Create visible spaces only for real launches, with `"focus": false`.

## Problems already found and fixed (don't reintroduce them)

1. **Codex 0.174 profiles** now live in their own file, `~/.codex/offer-ready-worker.config.toml`, written by `scripts/setup.ps1` from `config/codex-worker.toml`. A `[profiles.x]` table in `config.toml` makes `--profile` fail.
2. **Worker model** is `gpt-6-luna`. `gpt-5-codex` is refused for ChatGPT logins.
3. **Codex `/new` opens a menu**: "Where should the new conversation run?". `nudge.py` answers it with Enter, which keeps the current folder. Typing the task into the menu created a git worktree and lost the slug (Analyst attempt 1).
4. **The Enter after a pasted task line can be dropped** by a freshly reset agent. `HcBackend.run` checks that a turn started and presses Enter once more if it didn't (Analyst attempt 2).
5. **The Codex "elevated" Windows sandbox can't run the venv Python**: the per-user Python 3.10 install is unreadable to the sandbox user. The worker profile sets `[windows] sandbox = "unelevated"`. **The user explicitly chose this.** The permission classifier blocked me from making that change unasked; it's a user decision. Don't change sandbox or permission settings without asking.
6. **Codex refuses work that isn't a task.** `AGENTS.md` sends it to `team/PROTOCOL.md`, which limits writes to an assigned task's outputs. That's intended. To probe Codex, ask for read-only things.

## Environment and data

- **Native Windows** (D-1). Use `.venv/Scripts/python`. Git Bash and PowerShell are both available.
- **`.env`**: never read it into output. To check a value is set, use `grep -c '^KEY=.'`. Set now: `OPENAI_API_KEY` (renewed today), `CLAUDE_MODEL=claude-haiku-5-5` (light models by the user's choice; the writer's passing dry run `writer-20261204-175323.md` was on Sonnet 5.5, before the switch), `FACTS_MODEL=gpt-5.4-mini-2026-03-17`, `BASELINE_OPENAI_MODEL=gpt-6-luna`. **`JUDGE_MODEL` is empty**: pick one with the user in Phase 6. The key's model list includes `gpt-6.2-sol`, `gpt-6.2-astra` and `gpt-5.5-pro`, among others.
- **Logins**: Claude Code (Pro) and Codex (ChatGPT) are signed in. Claude Code and Codex both trust the repo folder.
- **Test data is invented** (D-8): Jordan Avery's resume (`profile/`, git-ignored, approved with 35 facts, all verified), and `postings/harborline.md` and `postings/tidewater.md`. Both companies are invented and listed in `postings/companies.txt`.
- **Sandboxes**: tests and `smoke_web.py` build throwaway roots with `make_sandbox.py` and use the `local` pane backend, so they never touch the user's Herdr window or real data.

## Tool gotchas in this environment

- In Git Bash heredocs, a `"\n"` inside Python source sometimes becomes a real newline. Use the Edit tool for code that contains `\n`, or write a script file.
- Git Bash rewrites args that start with `/` (`/new` becomes `C:/Program Files/Git/new`) when calling Windows programs. Call `hc send ... /new` from Python, or set `MSYS_NO_PATHCONV=1`.
- The console is cp1252. Set `PYTHONIOENCODING=utf-8` when printing agent screens (box-drawing characters).
- Codex writes files with a UTF-8 BOM (seen in `requirements_map.md`). The validator copes. Watch for it if something parses the first line strictly, such as front matter or pandoc input.

## Open items for the user (not for you to do unasked)

- **Submission**: create a GitHub repo and push (there's no remote yet), record a 1-2 minute demo video, and tag the phases. No tags have been made.
- `.claude/settings.json` has no `PowerShell(pytest *)` rule. A reviewer suggested adding one. It's the user's decision; watch for a Code QA permission prompt in its dry run.
- `assignment.txt` (untracked) is the course brief. Read it: Herdr, 4 or more roles with 2 or more AI tools, a review loop, and a single-prompt baseline comparison are all graded.

## Quality notes from the Analyst run (for tuning later)

- It marked "data structures, algorithms and object-oriented design" as a GAP because nothing shows OOD. That's honest and slightly strict.
- Its Keywords section re-derived its own list from the posting, including weak ones ("product managers", "operations staff"), instead of reusing the frozen keywords the user edited. Decide whether `analyst.md` should point at the frozen list.
