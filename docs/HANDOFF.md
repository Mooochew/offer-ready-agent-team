# Handoff: Offer Ready build, 2026-12-04 (late evening)

For the next Claude Code session that builds this repo. Read this file first, then `docs/DEVIATIONS.md` (D-9 to D-11 are new today), then `docs/TUNING.md`. `CLAUDE.md` holds the dev rules. Last commit: `664fbcd`; **everything below is uncommitted** until the user asks for a commit.

## Where things stand

- **Old results cleared** (D-9). Zipped backups: `tmp/archive/`.
- **Sample resume** now has two internships (Pinecrest 2026, Fernhill 2025); fact bank redrafted (47 facts) and approved by the user.
- **Resume format** (D-9): each job, project and degree is a cited `### Title, Employer | Dates [F##]` heading; the Writer rephrases bullets. `check_citations.py` counts role headings as claim units. Writer dry run passed (`tmp/dry_runs/writer-20261204-210907.md`).
- **Hands-off runs** (D-10): a blocked or cancelled task closes its track with known issues; Claude agents run `--permission-mode dontAsk` with agent-only `--allowedTools` (`launch.py`), Codex `approval_policy = "never"`. Verified by a refusal probe and an unattended run.
- **Human check removed** (D-11, the user's decision).
- **Showcase run:** `jobs/tidewater-analytics-associate-software-engineer-data-platfor-20261204`, all six agents real, unattended, about 7 min. Writing PASS round 1; code REVISE then T03r2 then PASS. Baselines OpenAI x2 (contract FAIL: one uncited claim each) and Claude x2 (PASS); evaluate and judge done. Redacted copy `...-public` made; README Results, Better/Worse and `docs/VIDEO.md` voiceover filled from it.
- **Video:** the user recorded Session A (team run) and Session B (Compare).
- Tests: 234 pass; `smoke_web.py` 93/93.

## Next steps

1. When the user asks: commit (include `jobs/...-public/`, `eval_data/...-public/` and the `.gitignore` exceptions; never `profile/`, `.env`, or the non-public job).
2. Then `bash scripts/fresh_clone_check.sh` on that commit, then the `phase-reviewer` subagent once (the user wants one review, at the end).
3. The user's parts: voiceover and edit (1-2 min), YouTube (unlisted), GitHub repo and push, submit both links.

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

