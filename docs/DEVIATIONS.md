# Deviations from the plan

Every place this build differs from `docs/PLAN.md` or a phase plan, and why.

## D-1. Native Windows instead of WSL2 (affects every phase)

**Plan:** everything runs inside WSL2, with the repo at `~/offer-ready`.
**Build:** everything runs natively on Windows 11, with the repo where it is.
**Why:** Matthew asked to stay on Windows unless WSL could be fully set up without his help. The WSL Ubuntu here has no node, Herdr, Claude Code or Codex, and `sudo` needs a password, so it fails that test. Herdr 0.9.5 ships a native Windows build (ConPTY, `herdr server` for headless use), which removes the original reason for WSL (D21).
**Consequences:**
- The interpreter is `.venv/Scripts/python` (not `.venv/bin/python`). `common.python_bin()` picks whichever exists, and `PYTHON_BIN` overrides it.
- `scripts/setup.ps1` replaces `setup_system.sh` and `setup.sh`. It needs no admin rights and is idempotent: a second run reports `ok` for every item.
- pandoc comes from the `pypandoc_binary` wheel, so no system install is needed.
- `make_sandbox.py` links `scripts/`, `eval/`, `baseline/` and `team/` with **directory junctions**, because creating symlinks on Windows needs admin rights or Developer Mode. Removal (`safe_rmtree`) never follows a link.
- Python is 3.10.11, not 3.11+. Nothing here needs 3.11.
- `.claude/settings.json` keeps the plan's allowlist and adds the Windows interpreter paths.

## D-2. Herdr: the desktop app (`hc`), plus a local stand-in for tests (Phases 0, 2, 4)

**Plan:** the Phase 0 spike proves Herdr with real agents, and the Phase 2 integration test runs the fake team in Herdr. The plan was written against the older `herdr` terminal CLI (v0.9.5).
**Build:** you installed the current Herdr desktop app. It has no `herdr` command. It ships `hc` (herdr-core 0.1.23, which runs and keeps the terminals) and `herdr-app` (which arranges the window), both under `%LOCALAPPDATA%\Programs\`, not on PATH. `scripts/herdr_client.py` has three backends, chosen by `HERDR_BACKEND` or, by default, the first one installed:
- `hc` (used on this machine):
  - `herdr-app do space.new` / `pane.split` builds one visible space named `offer-ready` in the layout from PLAN.md. Each pane starts a PowerShell that sets the pane's environment (herdr-app has no per-terminal env), and `launch.py` types the program into it.
  - `hc send` / `read` / `get` / `ls` / `kill` handle typing, reading, status and cleanup. Pane IDs are hc terminal IDs (`t7`).
  - Claude Code reports its status to hc (`{"app": "claude-code", "state": "idle"}`). Whether Codex does is checked by the spike (see TUNING.md).
  - `hc send` refuses to type into an agent that is `blocked` on a permission or question, so a stuck agent shows up as a dispatch error, not a lost line.
  - Verified: `pytest -m herdr` runs the full fake team hands-off in real Herdr panes (about 20 s) and leaves no terminals behind.
- `herdr`: the older CLI, written against the v0.9.5 reference. It was never run here. Kept for Linux/macOS users of that version.
- `local`: a pure-Python pane host (`scripts/local_pane.py`). Each pane is a detached process that feeds typed lines to its program's stdin and records its output. Tests and the web smoke test use it, so they run anywhere and never touch your Herdr window.

`pytest` leaves the Herdr test out by default (`-m "not herdr"` in pytest.ini), because it opens a space in your window. Run it with `pytest -m herdr`.

## D-3. Repo layout and docs

- The starter-pack files arrived with scrambled names. They are now `docs/PLAN.md` (the architecture plan), `docs/agent-plans/phase-{0,1,2,3,4,6,7}.md` and `docs/agent-plans/README.md`. **No Phase 5 plan file was provided.**
- The root `CLAUDE.md` held a copy of the Phase 1 plan. It's now the dev-session file the plan describes: the first line tells team agents to follow `team/PROTOCOL.md`, followed by the dev style rules the reviewer checks. The Phase 1 text lives on unchanged in `docs/agent-plans/phase-1.md`.
- There is no GitHub remote yet. Commits and `phase-N` tags are local only.

## D-4. Smaller additions

- `jobs/<slug>/job.json` holds the job's lifecycle state (`active | done | cancelled`), so `request.md` stays a pure input.
- `submit_job.py` takes optional `--company` and `--role`. By default it reads `Company:` and `Title:` lines (or the first heading) from the posting to build the slug.
- `task.py new <ID>` fills a fixed task's front matter and sections from defaults (inputs, outputs, `depends_on`, `review_by`, and for revisions the numbered issues copied from the review). The Manager therefore can't get the contract wrong. `task.py reset` exists for dry runs.
- `scripts/finish_job.py` holds the assembly steps (strip citations, export DOCX, write `summary.md`, mark the job done, clear `ACTIVE`). The fake and real Managers both call it, so they run the same code.
- `scripts/smoke_web.py` does the work of `smoke_web.sh`, which is a thin wrapper around it, so the smoke test also runs from PowerShell.

## D-5. Phase 3 dry runs are pending (needs real agents)

Phase 3's gate asks for one real dry run per role, with the logs in `tmp/dry_runs/`. Those need Herdr, Claude Code, Codex and an OpenAI key, none of which are on this machine yet. Everything else in Phase 3 is built and tested: the protocol, the templates, the six role files, `lint_roles.py`, `validate_outputs.py` and `dry_run.py`. The dry-run mechanism is proven end to end with a fake agent in its place. `docs/TUNING.md` lists the exact commands to run once the tools are installed.

Role files tell agents to run `python scripts/...`. `launch.py` puts the venv first on every pane's `PATH`, so `python` is the venv interpreter on Windows and Linux alike.

## D-6. Small notes

- The reviewer's privacy check `git ls-files jobs eval_data | grep -v -- "-public/"` prints `jobs/.gitkeep` and `eval_data/.gitkeep`. These are empty placeholders that keep the folders in git, not data.
- `facts.py edit` deletes `approved.json` (an explicit reset). It does not leave a stale hash. Either way `approve_profile.py --check` fails and `submit_job.py` refuses. A changed file with an old approval is caught by the hash check, which is tested separately.

## D-7. Phase 4 web app

- **Styling:** the plan asks you to name Tailwind or plain CSS. No answer was available, so the app uses plain CSS (`web/app/globals.css`, no extra dependency). Switching to Tailwind later only touches class names.
- **Next.js 16.5:** `cacheComponents` is off and `turbopack.root` is pinned to `web/`. Every API route is `force-dynamic`. Route params are awaited (`RouteContext` and `PageProps`).
- **`web/.env.local`** (git-ignored) sets `REPO_ROOT` and `PYTHON_BIN` as absolute Windows paths. Environment variables override it, which is how the smoke test and a sandbox click-through point the app elsewhere.
- **Background ops:** `scripts/run_op.py` writes `tmp/ops/<id>.json`, and `scripts/run_prep_tests.py` gives the Job page per-problem pytest results. Both are covered by `tests/test_web_helpers.py`.
- **Smoke test:** `scripts/smoke_web.py` (wrapped by `smoke_web.sh`) builds the app, makes a sandbox in the system temp folder, launches the fake team on the local backend, runs `next start` on port 3917 and makes 62 checks, then tears everything down.
  - Next answers a slug that is a dot segment (`..`, even URL-encoded) with a 308 to the normalized URL before any route runs. The smoke test counts that as refused. Other bad slugs get 400 from the route.
- **You do after (Windows paths):** `.venv/Scripts/python scripts/make_sandbox.py %TEMP%\or-ui`. Then in PowerShell, with `$env:REPO_ROOT="$env:TEMP\or-ui"; $env:OFFER_READY_FAKE_MODELS="1"; $env:HERDR_BACKEND="local"`, run `.venv/Scripts/python scripts/launch.py --fake` and `cd web; npm run dev`. Open http://localhost:3000.

## D-8. Invented test data instead of real postings and resume

At your request, the dry runs and demo use invented data, not your resume or real employers:
- **Resume:** Jordan Avery, a fictional graduating CS student (`profile/uploads/jordan_avery_resume.md`; `profile/` is git-ignored). Contact details use `example.com` and a 555 number.
- **Postings:** `postings/harborline.md` (Harborline Logistics, backend new-grad) and `postings/tidewater.md` (Tidewater Analytics, data platform). Both companies are invented, and both are committed because nothing in them is private.
- **`postings/companies.txt`:** both names, so `lint_roles.py` keeps them out of the role files' examples. The `epic.md`/`viasat.md` whitelist lines stay in `.gitignore`, unused.

## D-9. Results reset and a second internship (2026-12-04, evening)

At your request, before re-recording the video:
- **Old results cleared:** the five job folders in `jobs/` (the Harborline tuning job, three Tidewater dry runs and the showcase `-4`) and their `eval_data/` folders were deleted. Zipped copies are in `tmp/archive/` (git-ignored). The showcase evidence that `docs/TUNING.md` cites lives in those zips now.
- **Sample resume:** the IT Help Desk job was replaced by a second internship, Data Engineering Intern at Fernhill Health Partners (invented), May 2025 – August 2025. The fact bank was redrafted from it (47 facts, all verified) and needs your approval again before the next job.
- **Resume format:** the final resume keeps every job as a cited `### Title, Employer | Dates` heading with its bullets under it, and the Writer rephrases bullets for the posting (TUNING.md, same date). The baseline prompt got the same format rule, so its `prompt_sha256` differs from the `baseline-v1` tag.

## D-10. Hands-off team runs (2026-12-04, your decision)

**Plan:** D19 runs Codex `on-request` and Claude Code `acceptEdits` plus the shared allowlist, and a blocked task stops the run until you step in.
**Build:** a run started from the web page finishes with no human input.
- **Blocked or cancelled tasks close their track** with known issues; a blocked T01 closes both. `finish_job.py` lists the task and its reason (stored as `stop_reason` by `task.py block --reason`) under Known issues in `summary.md`. Same rule in `manager.md` and `fake_manager.py`.
- **Claude Code agents** start with `--permission-mode dontAsk --allowedTools ...` (`launch.py`, `CLAUDE_AGENT_TOOLS`): reads; Edit/Write only under `jobs/`; `python scripts/*` and `pytest` in Bash and PowerShell form. Anything else is refused, never prompted. Claude Code's built-in read-only commands (such as `git status`) still run. The rules are agent-only: the shared `.claude/settings.json` is unchanged, so your own sessions behave as before.
- **Codex agents:** `approval_policy = "never"` in `config/codex-worker.toml` (sandbox still `workspace-write`, `[windows] sandbox = "unelevated"`); a refused command fails back to the agent, which blocks its task with the reason.
- Role files and PROTOCOL rule 9 now say an off-list command "is refused" (was "stops at a permission prompt"), and that writes stay inside `jobs/<slug>/`.

## D-11. No human check of the judges (2026-12-04, your decision)

**Plan:** PLAN.md "Human check" and Phase 6: you mark 20 sampled claim units on the Compare page, and `sample_claims.py --agreement` reports how often each judge agreed with you.
**Build:** removed. The assignment doesn't ask for it, and you chose not to do it. Gone: `eval/sample_claims.py`, the Compare page's Human check form and "Sample claims" button, the `sample` and `human_check` API actions, the results table's human-check line, and their tests and smoke checks. `docs/EVAL_FORMAT.md` no longer lists `human_sample.json` or `human_check.json`.
**Consequence:** the unsupported-claim numbers rest on the two LLM judges alone (an OpenAI and a Claude judge, so neither grades only its own family). The README says their verdicts were not checked against a human.
