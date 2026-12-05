# Offer Ready — Architecture & Build Plan

Dec 4, 2026 · @Matthew

Offer Ready is a local web app with a six-agent career agency behind it, running on Windows through WSL2. You upload your current resume once and approve a fact bank built from it. Then, for any job, you paste the posting and click Start: the Career Manager agent and its team work in Herdr, and the app shows the live board, the review loop and the finished package (tailored resume, cover letter, outreach, STAR answers, a tested Python prep pack). A Compare page runs the same request through a single prompt and scores both on countable things. Everything stays on your machine: no database, nothing deployed.

## Requirements coverage

Every requirement maps to a specific mechanism. The web app doesn't break "the coordinator is the only agent you talk to": it only writes your request and nudges the Career Manager. Resume intake, the baseline and the judge are plain scripts, not team agents.

| Assignment requirement | How this design meets it |
| --- | --- |
| 4+ roles, each with an instruction file (job, inputs, outputs, quality bar) | 6 roles in `team/roles/<role>.md`, one template with those four headings plus Process and Done checklist |
| One coordinator, the only agent you talk to | The app writes `request.md` and nudges the Career Manager only; workers are prompted only by scripts the Manager runs |
| Every agent in its own Herdr terminal, one workspace, 2+ AI tools | `launch.py` builds one workspace: 6 agent panes + 1 status-board pane; 3 Claude Code + 3 Codex |
| Coordinator writes a task file per role | Every role, reviewers included, gets `jobs/<slug>/tasks/T##-<role>.md` via `task.py new` |
| Agents pick up tasks, save to an output folder, mark done | Manager dispatches; agent runs `task.py start`, writes to its folder, runs `task.py done` |
| No hand-copying between agents | Agents read each other's files by path; your only input is the job you submit |
| Reviewer checks work; sent back and improved at least once | Hiring Manager (writing) and Code QA (code) are review tasks; REVISE creates `T##r2`; the Job page shows the loop |
| Single-prompt baseline, compared | Compare page runs `run_baseline.py` (same inputs and contract, both model families) + `evaluate.py` |

## Stack

Everything runs inside WSL2 on your Windows machine; the only Windows-side piece is your browser.

- **WSL2 (Ubuntu).** Herdr runs only on Linux/macOS, so the repo, Herdr, Claude Code, Codex, Node and Python all live in WSL. Keep the repo in the WSL filesystem (`~/offer-ready`), not under `/mnt/c`, which is slow and breaks file watching. Windows Terminal hosts the shell; your browser opens `http://localhost:3000` (WSL2 forwards localhost).
- **Next.js (TypeScript, App Router) in `web/`**, your Offer Desk stack. Route handlers read and write the repo folders with Node `fs` and run Python with `child_process.execFile`, always through the venv interpreter (`PYTHON_BIN=.venv/bin/python`). No database, no auth, not deployed.
- **Python 3.11+ in `.venv`** for agent tooling, parsing and evaluation (`openai`, `pyyaml`, `pytest`, `pypdf`, `python-docx`).
- **Herdr** as the agent multiplexer, driven through its CLI.
- **Claude Code** for 3 roles, **Codex CLI** for 3 roles. Codex logs in with your key: `printenv OPENAI_API_KEY | codex login --with-api-key`.
- **OpenAI API** for fact and keyword drafting, OpenAI baseline runs and the main judge; `claude -p` for Claude baseline runs and a second judge.
- **pandoc** for one-click DOCX export.

## Architecture at a glance

&#91;embedded content: Offer Ready team · 6 agents, 2 review loops\]

The Manager dispatches every task (T01 to T05 and any revisions) by writing a task file and nudging the agent's pane; the arrows show which files each agent reads and writes.

## Profile intake

The team can only claim what's in a fact bank you approved, so intake is a short, human-checked step you redo whenever your resume changes.

1. **Upload** a PDF or DOCX, or paste text, on the Profile page. `parse_resume.py` extracts text (`pypdf` / `python-docx`) into `profile/resume.md`. Paste is the fallback when a PDF layout (columns, tables) parses badly.
2. **Draft facts.** `draft_facts.py` makes one OpenAI call with a JSON schema. It splits the resume into atomic facts, each with the exact resume text it came from: `{"id": "F08", "text": "...", "source": "<exact quote>"}`. Prompt rules: no inference, no rewording numbers, one claim per fact. The script then checks in code that every quote appears word for word in `resume.md` and flags any that don't.
3. **Review and add.** The page shows each fact beside its source quote, flagged ones highlighted. You edit, delete, or add facts the resume doesn't hold, like project details and stories for STAR answers; those are marked `source: added by you`.
4. **Approve.** Saving writes `profile/fact_bank.md` and `profile/approved.json` (timestamp + hash). New job stays disabled until a profile is approved.

## Jobs: any posting

Each job gets its own folder, so the system works for any posting and old runs stay intact.

```text
jobs/<company>-<role>-<yyyymmdd>/      the team works here
  request.md          mode (full | short) + the counts for that mode
  posting.md          pasted posting (+ optional URL as a reference, not scraped)
  company_notes.md    optional
  profile/            frozen copy of resume.md + fact_bank.md at submit time
  tasks/  outputs/  reviews/  log.md  summary.md
  final/              citations stripped; .md + .docx
eval_data/<slug>/                       never read by the team
  keywords.json       frozen at submit time
  baseline-*/  metrics.json  judge-*.json  human_check.json
```

- **Submit order:** paste posting, click Draft keywords (`draft_keywords.py`), edit them, click Start. Start freezes the keywords and the profile copy before any team output exists.
- **Hidden target:** evaluation data lives outside the job folder, and `team/PROTOCOL.md` says agents read only the paths in their task file, so the team never sees the keywords it's scored on.
- **One active job at a time.** `jobs/ACTIVE` holds the running job's slug, and the scripts default to it. The app refuses a new submit while a job is active; the Manager clears `ACTIVE` when it finishes.
- **Cancel job** marks the job and all its open tasks `cancelled` (so the board stops pinging the Manager) and clears `ACTIVE`, so a crashed run can't lock the app.
- **Short mode** (live demo): `request.md` asks for resume + cover letter + 2 problems, no outreach or STAR. Role Done checklists read counts from `request.md`. Short-mode jobs are left out of the metrics.

## Herdr workspace and launch

One workspace (`offer-ready`), one tab, seven panes: six agents plus a status board. You start it from a WSL terminal with `python3 scripts/launch.py` and leave it running.

```text
+------------------+------------------+------------------+
| Career Manager   | Job Analyst      | Hiring Manager   |
| (Claude Code)    | (Codex)          | (Codex)          |
|                  +------------------+                  |
|                  | App Writer       +------------------+
+------------------+ (Claude Code)    | Code QA          |
| Status board     +------------------+ (Claude Code)    |
| board.py --watch | Interview Coach  |                  |
|                  | (Codex)          |                  |
+------------------+------------------+------------------+
```

The app's header shows **Team online / offline** from `herdr pane list`: online means every pane in `.herdr/panes.json` exists and its agent shows as idle or working. Launching stays a terminal step on purpose: you need that terminal open to see the agents, and it keeps the app from managing long-lived processes.

`launch.py`:

1. Refuses to run if the panes in `.herdr/panes.json` are still alive, so you never get a duplicate workspace (the close command is confirmed in Phase 0).
2. `herdr workspace create --cwd <repo> --label offer-ready`, reading `result.root_pane`.
3. `herdr pane split <id> --direction right|down --no-focus` per pane, reading `result.pane.pane_id`.
4. Puts `.venv/bin` first on `PATH` in every pane, then starts Claude Code (`claude --model <pinned> --permission-mode dontAsk --strict-mcp-config --allowedTools <agent rules>`; see DEVIATIONS D-10) or Codex (`codex --profile offer-ready-worker`), and `board.py --watch` in the board pane.
5. Writes `.herdr/panes.json` (`{"manager": "1-1", ...}`). Don't close panes mid-run; if one dies, close the workspace and relaunch.

## Fresh context for every task

Agents stay running between jobs, so without a reset they'd carry earlier postings, fact IDs and reviewer feedback into the next task. That would make citations unreliable and give the team rehearsal memory the baseline never gets. So every dispatch starts clean.

1. `nudge.py <role> <task>` waits for the pane to be idle, then sends the tool's reset command: `/clear` for Claude Code, `/new` for Codex.
2. It confirms the reset landed (a short pause plus `herdr pane read` showing a fresh session), then waits with `herdr wait agent-status <pane> --status idle --timeout 30000`. On timeout it marks the task `blocked`, and the Job page shows it so you can step in.
3. It sends one self-contained line: `You are the Application Writer. Read team/PROTOCOL.md and team/roles/writer.md, then do jobs/<slug>/tasks/T02-writer.md.`

Everything an agent needs is in its role file, the protocol and the task file (revision tasks link the review and earlier outputs on disk), so nothing depends on conversation memory. `submit_job.py` resets the Manager the same way at the start of each job, and the Manager keeps its context for the rest of that job. If the reset can't be sent reliably (checked in Phase 0), the fallback is relaunching the team per job.

## Repo layout

Team rules live in `team/PROTOCOL.md`, not the root `CLAUDE.md`. You'll build this repo with Claude Code, and every Claude Code session loads the root `CLAUDE.md`; splitting them keeps your dev sessions and the team agents from following each other's rules.

```text
offer-ready/
  README.md                 Windows/WSL setup, how to run, results, write-up
  CLAUDE.md                 for YOUR dev sessions; first line tells team agents
                            to follow team/PROTOCOL.md instead
  AGENTS.md                 one line: team agents follow team/PROTOCOL.md
  .claude/settings.json     allow: python3 scripts/*, .venv/bin/python scripts/*,
                            herdr *, pytest *, python3 -m pytest *
  config/codex-worker.toml  Codex profile; scripts/setup.sh installs it
  .env.example              OPENAI_API_KEY, BASELINE_OPENAI_MODEL, JUDGE_MODEL,
                            FACTS_MODEL, PYTHON_BIN
  team/
    PROTOCOL.md             handoff rules for every agent (~20 lines)
    roles/                  manager, analyst, writer, coach, hiring_manager, code_qa
    templates/              task.md, review.md, role.md
  profile/                  resume.md, fact_bank.md, approved.json, uploads/
  jobs/                     ACTIVE + one folder per job
  eval_data/                one folder per job
  baseline/                 prompt.md, run_baseline.py
  eval/                     evaluate.py, judge.py, draft_keywords.py
  scripts/                  setup.sh, launch.py, nudge.py, task.py, board.py,
                            submit_job.py, cancel_job.py, parse_resume.py,
                            draft_facts.py, check_citations.py,
                            strip_citations.py, export_docx.py
  web/                      Next.js app
```

## Roles

Six agents, three per tool. Each author has one reviewer on the opposite tool, so no model grades its own work (D6). Practice problems are always Python with topics tailored to the posting (D28).

| Role | Tool | Job | Reads | Writes |
| --- | --- | --- | --- | --- |
| Career Manager (coordinator) | Claude Code | Turn the request into tasks, dispatch, route reviews, create revisions, assemble the package, clear `ACTIVE` | the job folder | `tasks/`, `final/`, `summary.md` |
| Job Analyst | Codex | Break the posting into must-haves, nice-to-haves, keywords, likely interview topics; map each to fact IDs or mark a gap | posting, fact bank, company notes | `outputs/analyst/requirements_map.md` |
| Application Writer | Claude Code | Resume (600 words max, your section order), cover letter (350 max), LinkedIn note (300 chars) + follow-up, 5 STAR answers; every claim cites `[F##]` | resume, fact bank, requirements map | `outputs/writer/` |
| Interview Coach | Codex | 4 Python problems on the role's topics (statement, solution, pytest tests), 5 questions to ask, a 1-page cheat sheet | requirements map | `outputs/coach/` |
| Hiring Manager (reviews Writer) | Codex | Verify every claim against the fact bank, score fit against the map, PASS or REVISE | writer output, fact bank, map | `reviews/R-T04.md` (+ rounds) |
| Code QA (reviews Coach) | Claude Code | Run the Coach's tests, write its own edge-case tests, PASS or REVISE | coach output | `reviews/R-T05.md` (+ rounds), `reviews/qa_tests/` |

## Handoff protocol

Files are the source of truth and Herdr nudges are only a doorbell. All paths are inside the active job folder.

### Task file contract

```markdown
---
id: T04
role: hiring_manager
title: Review application materials (round 1)
status: todo            # todo | in_progress | done | blocked | cancelled
round: 1
depends_on: [T02]
inputs: [outputs/writer/, profile/fact_bank.md, outputs/analyst/requirements_map.md]
outputs: [reviews/R-T04.md]
review_by:
created: 2026-12-06T10:02
started:
finished:
---
## Goal
## Instructions
## Acceptance criteria
## Revision notes        (round 2+ only: link to review + numbered issues)
```

Review files end with `verdict: PASS` or `verdict: REVISE`, then numbered issues.

**Fixed task IDs:** T01 analyst, T02 writer, T03 coach, T04 Hiring Manager review of T02, T05 Code QA review of T03. Later rounds add a suffix: the Writer's revision is `T02r2` and its re-review `T04r2`, then `T02r3` / `T04r3`. Review files follow the task: `R-T04.md`, `R-T04r2.md`. The board and the app's review timeline parse this one pattern.

- **One writer per file.** The Manager creates task files; agents change only `status`, `started`, `finished`, and only through `task.py`. Exception: `log.md`, which `task.py` appends one line to per event.
- **Duplicate guard:** `task.py new` refuses an ID that already exists.
- **Scoped access:** agents read only the paths in their task's `inputs`; authors write only in `outputs/<own role>/`, reviewers only in `reviews/`.
- **Change logs stay out of deliverables**, in `outputs/<role>/changelog.md`.

### Dispatch and completion

- **Dispatch:** the Manager runs `python3 scripts/nudge.py writer T02`, which does the fresh-context sequence.
- **Completion:** the agent runs `python3 scripts/task.py done T02`, which only updates the file and appends to `log.md`. No socket call happens inside an agent's sandbox.
- **Deterministic ping:** `board.py --watch` runs in its own pane, outside any sandbox. When a task turns `done`, it nudges the Manager: `[auto] T02 done (writer)`.
- **Backup:** the Manager's role file tells it to run `task.py list` before ending any turn, and `task.py wait --until-any-done --timeout 100` while waiting (under Claude Code's 2-minute default command timeout).

### One full run

1. You paste a posting, edit the drafted keywords, click Start. `submit_job.py` creates the job folder, freezes profile and keywords, writes `request.md`, sets `ACTIVE`, resets the Manager and sends `New client job: jobs/<slug>/request.md`.
2. The Manager creates **T01** and dispatches it.
3. After T01: **T02** and **T03**, in parallel.
4. T02 done: **T04** review. T03 done: **T05** review.
5. On REVISE: `T02r2` / `T03r2` holding only the reviewer's numbered issues; the author fixes those and logs each fix; then `T04r2` / `T05r2`.
6. **Cap: 2 revision rounds per author**, then ship with a "Known issues" section.
7. Both tracks PASS (or capped): the Manager runs `strip_citations.py` and `export_docx.py` into `final/`, writes `summary.md` and clears `ACTIVE`.

## Web app pages

Every page reads and writes files, and live views poll an API route every 2 seconds.

| Page | What it does | Backed by |
| --- | --- | --- |
| Profile | Upload PDF/DOCX or paste; parsed text; draft facts; edit, add or delete facts beside their source quotes (unverified quotes flagged); Approve | `parse_resume.py`, `draft_facts.py`, `profile/` |
| New job | Paste posting (+ optional URL, company notes); Full or Short; Draft keywords, edit; Start. Disabled unless profile approved, team online, no active job | `draft_keywords.py`, `submit_job.py` |
| Job (live) | Task board with each agent's Herdr state; review timeline (REVISE issues, revision, PASS); log feed; fact gaps; Cancel; when done, a tab per deliverable, test results, DOCX/MD download | `jobs/<slug>/`, `herdr pane list`, `cancel_job.py` |
| Jobs | Past jobs with status and date | `jobs/` |
| Compare (per job) | Run baselines; run evaluation; metrics table + side-by-sides with unsupported claims highlighted; human-check form | `run_baseline.py`, `evaluate.py`, `judge.py`, `eval_data/` |

Route handlers call `execFile(PYTHON_BIN, [script, ...args])`: argument arrays, never a shell string, repo-relative paths only. Slow steps (fact drafting, baselines, evaluation) run as a detached child process that writes a status file the page polls, so no request waits on a model call.

## Grounding: the fact bank

The team may only claim what's in the job's frozen `profile/fact_bank.md`:

```text
F07  Panasonic Avionics, SWE intern (May-Nov 2026), Software PJM team, Irvine.
     source: "Software Engineering Intern, Panasonic Avionics Corporation - Irvine, CA"
F08  Co-built IPPS (Inventory Parts Planning System) with one other intern ...
     source: added by you
```

**Claim units** use one rule for agents, checker and evaluator: every resume bullet and resume role heading (`### Title, Employer | Dates`), every cover-letter sentence except greeting and sign-off, every outreach sentence, and every sentence of each STAR answer. Each cites its facts, e.g. `Built ... [F08][F09]`.

- **Agents:** if it's not in the fact bank, don't claim it; log a gap in `changelog.md`. The Job page lists gaps, which tells you what to add to your profile.
- **`check_citations.py`** (deterministic): every claim unit has a citation and every ID exists. Reviewers run it first.
- **Hiring Manager and judges:** does the cited fact actually support the sentence? Fresh context per task means an ID can't silently mean something from an earlier job.
- **Output:** `final/` has citations stripped; `outputs/writer/` keeps the cited audit trail.

## Baseline and evaluation

The comparison is set up so the result isn't tuned on, or picked from, the test case, and so the baseline is a fair single prompt rather than a strawman.

### Protocol

- **Dev posting (Epic):** all prompt tuning happens here, for the team and for one dry run of `baseline/prompt.md` to check it follows the contract.
- **Showcase posting (Viasat):** named before tuning starts, run once by the team after tuning is frozen, and reported whatever happens. One documented rerun is allowed only for an infrastructure crash (a pane dies, an API outage), never because the output was weak. If the showcase passes review on round 1, the video shows the review loop from a dev run and says so.
- **Third posting** (one you're actually applying to): run once to show any job works with no changes.

### Baseline

`run_baseline.py --job <slug>` sends one prompt with the same frozen inputs, asking for every deliverable with the same counts, limits, citation rule and claim-unit definition, returned between `=== FILE: ... ===` delimiters and split into `eval_data/<slug>/baseline-<model>-<n>/`.

- **Both model families, 2 runs each:** the OpenAI API with `BASELINE_OPENAI_MODEL` pinned to the Codex profile's model, and `claude -p --model <the Claude agents' model>` with no tools, launched from a temp folder so it doesn't load the repo's CLAUDE.md.
- **One call per run:** no retries except API errors, no human edits, every run reported.
- **Stated openly:** the team runs once per job, and it can execute tests while a single call can't.

### Metrics

`evaluate.py` writes `eval_data/<slug>/metrics.json`.

| Metric | How | Type |
| --- | --- | --- |
| Citation coverage | % of claim units with a valid `[F##]` | deterministic |
| Unsupported claims | each claim unit checked against its cited facts by an OpenAI judge and a Claude judge; both reported | LLM judges |
| Keyword coverage | % of the job's frozen keywords in resume + cover letter | deterministic |
| Limits respected | resume 600 words, cover letter 350, note 300 chars; 5 STAR, 4 problems, 5 questions | deterministic |
| Own-test pass rate | `pytest` on each problem's shipped tests, per problem | deterministic |
| Quality rubric | blind A/B in random order, 1-5 on tailoring, specificity, tone, prep usefulness | LLM judge |
| Process | wall time, revision rounds, issues caught by reviewers | from log |

- **Two judge families** for unsupported claims, because the Hiring Manager is an OpenAI model too; the main judge is the strongest OpenAI model available, at temperature 0 where supported.
- **What each check sees:** citation metrics use cited versions; limits, keywords and judges use stripped versions of every run; judges never see changelogs, reviews or task files.
- **Human check:** on the showcase job, you mark 10 random claim units from the team and one baseline as supported or not on the Compare page.

## Prompt engineering techniques

Fifteen techniques, each living in a specific file you can point to in the write-up and video.

| Technique | Where it lives |
| --- | --- |
| Role prompting with explicit job, inputs, outputs, quality bar | every `team/roles/*.md` |
| Task decomposition + dependency ordering | Manager role; `depends_on` |
| Structured output contracts (paths, counts, front matter, verdict line) | task and review templates, role Outputs, baseline delimiters |
| Structured extraction with a JSON schema + code-checked quotes | `draft_facts.py` |
| Grounding with source citations | `[F##]` rule in Writer and Hiring Manager |
| Negative constraints / guardrails | "never invent metrics, titles, tools or dates; log a gap instead" |
| Few-shot examples (good vs. bad) | Writer: grounded vs. inflated bullet + a STAR example; each reviewer: a sample review |
| Rubric with anchored scores + hard verdict rule | Hiring Manager and Code QA |
| Chain-of-verification | Hiring Manager: list claim units, check each, then verdict |
| Tool-augmented review | `check_citations.py`, `pytest`, Code QA's own edge tests |
| Targeted revision prompts | revision tasks carry only numbered issues |
| Self-check before done | Done checklist in every role file (counts read from `request.md`) |
| Context isolation per task | fresh-context dispatch |
| Cross-model review | each reviewer on the opposite tool from its author |
| LLM-as-judge, blinded, two families | `eval/judge.py` |

## Phased build plan

Eight phases, about 34 hours over 4-5 sittings; building with Claude Code should pull that down, mostly in Phases 2 and 4. The riskiest assumptions are tested first, and each phase ends with a gate.

### Phase 0: Windows/WSL setup and feasibility spike (about 3 h)

- `wsl --install` (Ubuntu) and Windows Terminal. Inside WSL: Node (nvm), Python 3.11+ with `.venv`, pandoc, git, Herdr, Claude Code, Codex; `printenv OPENAI_API_KEY | codex login --with-api-key`.
- `config/codex-worker.toml` (profile `offer-ready-worker`: pinned `model`, `approval_policy = "never"` (D-10), `sandbox_mode = "workspace-write"`) and `scripts/setup.sh`.
- Spike with a Claude pane and a Codex pane: `herdr pane run` a write command into each; send `/clear` and `/new` and wait for idle; find the command that closes a workspace.
- From a minimal Next.js route handler, run `herdr pane list` and `herdr pane run` through `execFile`, and open `localhost:3000` in your Windows browser.

* [ ] **Gate:** script-typed lines make both agents act; reset + idle-wait works (else plan to relaunch per job); the Next.js process can reach Herdr; the browser reaches the WSL server.

### Phase 1: Repo skeleton and intake scripts (about 4 h)

- Repo layout, `.gitignore` (`.env`, `.herdr/`, `profile/`, `jobs/`, `eval_data/`, except the redacted showcase job), `.env.example`, `requirements.txt`, dev `CLAUDE.md`.
- `parse_resume.py`, `draft_facts.py` (with quote check), `draft_keywords.py`, `submit_job.py`, `cancel_job.py`, as CLIs first.
- Run intake on your real resume from the CLI and fix the fact bank by hand.

* [ ] **Gate:** fact bank approved by you; `submit_job.py --no-nudge` creates correct folders and frozen copies for the Epic posting (reset-and-nudge is tested in Phase 2).

### Phase 2: Orchestration scripts (about 3 h)

- `task.py` (`new` with duplicate guard, `start`, `done`, `list`, `wait`; defaults to `ACTIVE`), `nudge.py` (fresh-context sequence), `board.py --watch` (with Manager pings), `launch.py`, `check_citations.py`, `strip_citations.py`, `export_docx.py`.
- Smoke test with fake tasks.

* [ ] **Gate:** a fake task goes todo, in\_progress, done; the board updates and pings the Manager pane.

### Phase 3: Team prompts (about 4 h)

- `team/templates/role.md`, six role files, `team/PROTOCOL.md`, few-shot examples.
- Dry-run each role alone on a hand-made task file in an Epic test job.

* [ ] **Gate:** each role produces in-contract output alone; reviewers end with a verdict line.

### Phase 4: Web app (about 7 h)

- Next.js skeleton with the Team online/offline header.
- Profile, New job (keywords step), Job (board, review timeline, gaps, deliverables, downloads, Cancel), Jobs list, Compare page shell.

* [ ] **Gate:** from the browser alone you can update your profile, submit a job and cancel it, and the Job page shows tasks moving.

### Phase 5: Team runs (about 6 h; a full run takes roughly 15-25 min)

- Tuning runs on the **Epic dev posting** from the UI until the team is reliable; freeze `team/` with a git tag `team-v1`.
- **Viasat showcase run**, once, screen-recorded (OBS or Xbox Game Bar), reported as is.
- **Third posting**, run once to show any job works.
- Time a short-mode run for the live demo.

* [ ] **Gate:** showcase and third-posting runs completed hands-off from the UI with frozen prompts; showcase job committed (redacted).

### Phase 6: Baseline, evaluation, Compare page (about 4 h)

- `baseline/prompt.md` (one dry run on Epic), `run_baseline.py` (both backends), `evaluate.py`, `judge.py`.
- Compare page: run buttons with status, metrics table, side-by-sides, human-check form.

* [ ] **Gate:** the Compare page shows the Viasat team run against 4 baseline runs with all metrics.

### Phase 7: Write-up and video (about 3 h)

- README: Windows/WSL setup, how to run, architecture diagram, which parts are agents vs. scripts, results, what the team did better and worse, cost and time trade-off, limitations (one team run per job, judge families, Python-only practice problems).
- Record and edit the 1-2 minute video; upload unlisted; submit the repo and video links.

* [ ] **Gate:** someone with a Windows machine could follow the README and run it.

**If time runs short, cut in this order:** Jobs list page, then the human-check form (use a markdown file), then DOCX export, then the Compare page UI (fall back to a static HTML report), then baseline runs down to one per model. Don't cut the third posting; it's the evidence that any job works.

## Agent build plan

Claude Code writes the code. Every phase has its own plan file in the repo (`docs/agent-plans/phase-N.md`), which Claude runs with one command: `/phase N`. You set things up, approve its plan, and do the steps only a human can do.

**The loop for every phase:**

1. Do the phase's "You do first" steps, then type `/phase N` in Claude Code inside `~/offer-ready`.
2. Claude reads the design and the phase plan, checks your prerequisites, and proposes a numbered plan. You approve it.
3. Claude builds, using subagents for the steps marked parallel, and runs the verification commands.
4. A `phase-reviewer` subagent that didn't write the code checks the **Agent gate**. Claude fixes what it finds, up to 3 rounds.
5. You do the "You do after" steps, then the reviewer checks **Phase complete**.
6. You say commit; Claude tags `phase-N`.

Commands marked `[stateful]` (installs, paid model calls, real runs) run once and are never re-run as checks. Claude never submits the Viasat showcase or the third posting; only you do, from the UI.

| Phase | Claude builds | You do | Est. |
| --- | --- | --- | --- |
| 0 | `setup.sh`, Codex profile, a spike that tests Herdr with both agents, fake panes and Node | Install WSL and Claude Code, add your key, run `setup_system.sh` with sudo, open a browser | 3 h |
| 1 | Skeleton, permissions file, shared libraries, test sandbox, resume intake and job submit CLIs | Drop in your resume; review, fix and approve the fact bank | 4 h |
| 2 | Task system, dispatch, board, launcher, fake agents, fake Manager, citation tools, end-to-end fake run | Watch one fake run in Herdr | 3 h |
| 3 | Protocol, templates, six role files, role linter, output validator, single-role dry runs | Read the role files and ask for changes | 4 h |
| 4 | The whole web app, tested against the fake team in a sandbox | Click through every flow in your browser (sandbox) | 7 h |
| 5 | Run reports, Showcase/Frozen toggles and freeze guard, tuning edits | Tune on Epic, freeze, run Viasat once (recorded), run the third posting | 6 h |
| 6 | Baseline runner, evaluator, two-family judges, Compare page, redaction | Start baselines and judging, do the human check, approve the public copy | 4 h |
| 7 | README from the data, results table, video script, fresh-clone test | Resolve `[CHECK]` lines, record, upload, submit | 3 h |

Three helpers keep this cheap and safe:

- **Fake team:** `launch.py --fake` runs agents that follow the protocol without calling a model, so Phases 2 and 4 cost nothing.
- **Mixed team:** `launch.py --real <role>` tunes one real agent at a time with fakes around it.
- **Sandbox root:** tests and smoke runs use a throwaway copy, never your real profile or jobs.

The starter pack (`CLAUDE.md`, the `/phase` command, the reviewer subagent, `docs/PLAN.md`, and the 8 phase plans) unzips into the repo root in Phase 0.

## Demo

The video opens in the web app, shows one review loop in full and ends on the Compare page; the live demo starts a short-mode job and switches to a replay.

| Time | Shot |
| --- | --- |
| 0-10 s | Pitch: "Upload your resume once, paste any job, a six-agent team tailors everything, and we test it against one prompt." |
| 10-25 s | Profile page with facts beside their source quotes (pre-loaded); New job: paste posting, keywords, Start. |
| 25-50 s | Split screen: the app's Job page board + the Herdr terminal; panes light up; T01, then T02 and T03 in parallel. |
| 50-65 s | One review loop: the Hiring Manager's REVISE on an unsupported claim, T02r2, PASS, in the review timeline (from the showcase run, or a labeled dev run if the showcase passed first time). One frame of Code QA's failing edge test. |
| 65-85 s | Compare page: metrics table, then a side-by-side with a baseline's invented claim highlighted. |
| 85-100 s | DOCX download; takeaways: better, worse (time and cost), one honest limitation. |

**Live demo (if presented in class):** start a short-mode job live (time it in Phase 5; plan for about 10 minutes), talk through the board while it runs, then switch to the replay: the showcase job's Job and Compare pages.

## Risks and mitigations

The riskiest items (R1, R3, R4) are all tested in Phase 0, and each has a fallback that still meets every requirement.

| # | Risk | Mitigation |
| --- | --- | --- |
| R1 | `herdr pane run` into a Claude/Codex TUI doesn't reliably submit | Fallback: `worker_loop.py <role>` per pane polls `tasks/` and runs `codex exec` / `claude -p` per task (fresh context for free). Still one pane per agent and file handoff. |
| R2 | Codex sandbox blocks socket calls or asks for approval | Agents never call Herdr: completion is a file write, and the board pane sends the pings. |
| R3 | Context leaking between tasks or jobs | Fresh-context dispatch; fallback: relaunch per job. |
| R4 | Herdr, an agent CLI or the Next.js process misbehaves in WSL | Found in Phase 0; nothing in the plan needs native Windows. |
| R5 | Resume parsing garbles a PDF | Paste fallback; source quotes make bad parsing visible before approval. |
| R6 | Fact drafting invents or merges facts | Quotes checked in code; human approval gate. |
| R7 | Results tuned on or picked from the test case | Tune on Epic; Viasat named in advance, run once, reported as is; keywords frozen before team output exists. |
| R8 | Endless revise loop or runaway cost | 2-revision cap; OpenAI usage limit before Phase 5; one active job at a time. |
| R9 | Crashed run locks the app | Cancel job marks open tasks cancelled and clears `ACTIVE`. |
| R10 | Agents edit each other's files or mangle YAML | One writer per file, `task.py` for status, scoped folders. |
| R11 | Dev Claude Code sessions confused with team agents | Dev rules in root `CLAUDE.md`, team rules in `team/PROTOCOL.md`. |
| R12 | Judge bias or model confound | Blind A/B, both model families in baseline and claim judging, deterministic metrics, your spot-check. |
| R13 | Personal data in a public repo | `profile/`, `jobs/`, `eval_data/` gitignored except the redacted showcase job. |
| R14 | App route handlers running scripts | `execFile` with argument arrays and the venv interpreter, repo-relative paths, local-only server. |

## Decision log

These are the 30 calls I made on my own. Each lists what I chose, what I weighed it against and why. Most are one-line swaps if you disagree.

| # | Decision | Weighed against | Why |
| --- | --- | --- | --- |
| D1 | Local Next.js app + Python scripts + files; no database, not deployed | No UI (v1); deploying to Vercel; Streamlit | You asked for a front end and know Next.js. The team runs in Herdr on your machine, so a deployed site couldn't reach it. |
| D2 | Six roles (5 workers + coordinator) | The minimum of four | Two reviewers on two kinds of work show the loop twice. |
| D3 | Claude: Manager, Writer, Code QA. Codex: Analyst, Coach, Hiring Manager | Other splits | Claude for writing and coordination, Codex for structured analysis and code; cross-model review falls out of it. |
| D4 | Files are the truth; Herdr nudges are a doorbell | Agents messaging through Herdr | Inspectable, crash-safe, makes "no hand-copying" obvious. |
| D5 | Reviews are task files; fixed IDs with round suffixes (T02r2, T04r2) | Next-free IDs; reviews outside the task system | One mechanism and one parseable naming pattern. |
| D6 | One reviewer per author, on the opposite tool; STAR answers by the Writer | Same-tool review | No model approves its own blind spots; no conflicting revision lists. |
| D7 | Fact bank with `[F##]` citations and a defined claim unit | "Please don't exaggerate" | Honesty becomes checkable by script, reviewer and evaluator. |
| D8 | Posting is pasted; URL kept only as a reference; no web research | Scraping; letting the Analyst browse | Job sites block scrapers and change layouts; browsing is flaky. |
| D9 | Same-contract baseline on both model families, 2 runs each | A lazy one-liner on one model | A strawman or model confound makes the comparison worthless. |
| D10 | Keywords drafted, edited and frozen at submit, stored where agents don't read | Freezing them after seeing team output; the Analyst's keywords | The target is set before any team output exists. |
| D11 | Epic = dev posting; Viasat = showcase, run once, reported as is; plus one real posting | Tuning and showcasing on the same posting | Avoids overfitting and cherry-picking. |
| D12 | Fixed counts: 5 STAR, 4 problems, 5 questions (short mode has its own, unscored) | Open-ended counts | Keeps runs comparable. |
| D13 | Code QA's own tests are part of the run, not an eval metric | Scoring both systems on judge-written tests | The systems write different problems, so those scores wouldn't compare. |
| D14 | 2-revision cap, then "Known issues" | Loop until PASS | Bounded cost and time, honest output. |
| D15 | Status changes only through `task.py`, with a duplicate guard | Agents editing YAML | Scripts don't mangle front matter. |
| D16 | One-line nudges; change logs in `changelog.md` | Multi-line messages; logs in deliverables | TUI input reliability; clean deliverables. |
| D17 | Markdown source + DOCX export via pandoc | Markdown only; PDF via LaTeX | You'll actually send these, and DOCX is what applications accept. |
| D18 | Results on the app's Compare page | Static HTML report | One place for the demo; static report is the fallback. |
| D19 | Codex `on-request` + `workspace-write`; Claude Code `acceptEdits` + allowlist | Bypassing permissions | Hands-off without free rein over your machine. |
| D20 | `profile/`, `jobs/`, `eval_data/` gitignored except the redacted showcase job | Committing everything | Your resume and applications shouldn't be public. |
| D21 | Everything inside WSL2, repo in the WSL filesystem | Native Windows; repo under `/mnt/c` | Herdr is Linux/macOS only; `/mnt/c` is slow and breaks file watching. |
| D22 | Intake = one structured-output call + code-checked quotes + your approval | A seventh "Intake" agent; citing the resume directly | It's preprocessing, not team work; a resume alone lacks STAR detail. |
| D23 | Each job freezes a copy of the profile | Jobs reading the live profile | Old runs stay reproducible. |
| D24 | One active job at a time, with Cancel | A job queue | Six agents work one job at a time anyway; Cancel covers crashes. |
| D25 | Polling every 2 s | WebSockets / server-sent events | Simple and fast enough for a task board. |
| D26 | Team launched from the terminal; app shows online/offline from agent state | Launch button in the app | You need the terminal open to see the agents anyway. |
| D27 | Dev `CLAUDE.md` separate from `team/PROTOCOL.md` | Team rules in root `CLAUDE.md` | Dev sessions and team agents don't read each other's rules. |
| D28 | Practice problems always Python, topics tailored to the posting | Matching the posting's language | Other languages would break hands-off runs and the pytest metric. |
| D29 | Fresh context per task (`/clear` / `/new` + idle wait) | Long-lived agent memory | Reliable citations, no rehearsal memory the baseline lacks. |
| D30 | Completion pings sent by the board pane | Agents pinging the Manager | The board runs outside any sandbox, so pings are deterministic. |

## Open questions for you

- [ ] **Due date, and whether there's an in-class live demo.**
- [ ] **Postings:** Epic as dev, Viasat as showcase, and which real posting for the third run.
- [ ] **Styling:** Tailwind or plain CSS, whichever you used on Offer Desk.

## Independent review

**Final verdict: APPROVED.** Each round used a fresh review agent that hadn't seen how the plan was written.

| Round | Version | Verdict | Main findings | Resolution |
| --- | --- | --- | --- | --- |
| 1 | v1 | Changes required | Reviewers had no task files; change logs inside deliverables would break word limits and blind judging; 12 smaller points | All fixed |
| 2 | v1 | Approved | Six small suggestions (baseline isolation, stripping before judging, ID assignment, escalation on failed pings) | All applied |
| 3 | v2 | Changes required | Agents carried context across jobs; tuning and showcasing on the same posting, with keywords frozen after seeing team output; non-Python problems would break hands-off runs. Plus 9 smaller points | Fresh context per task; dev/showcase split with keywords frozen at submit; Python-only problems; board-pane pings, fixed IDs, Cancel, two judge families, quote checks, more Phase 5 time |
| 4 | v2 | Approved | All round-3 issues confirmed fixed, nothing blocking. Seven small suggestions: one review-file naming scheme, venv on agent PATH, reset race in `nudge.py`, Cancel marks open tasks, pinned Claude model, a pre-committed rerun rule, a realistic Phase 1 gate | All applied in this version |

**Agent build plans: APPROVED** after four more rounds. Round 1 required changes:

- The reviewer ran before your human steps → split into Agent gate and Phase complete.
- Re-checks could repeat paid or data-changing commands → `[stateful]` marking and no-overwrite rules.
- The secrets check could print your key → it now searches tracked files only.
- Phase 0 could commit `.env` and needed sudo → `.gitignore` comes first, and you run the sudo script yourself.
- Nothing created the agents' permission allowlist → added in Phase 1.
- Fake agents might get no Herdr status → a spike check plus a status-file fallback.
- Tests touched your real data → a sandbox root and fake models.
- No Showcase toggle → added in Phase 5.
- Redaction came before evaluation → moved to Phase 6.

Round 2 caught two more:

- Phase 5's checks could tempt the agent to submit the one-shot showcase itself → it now never submits the showcase or third posting, and there's a duplicate-showcase guard.
- A privacy check flagged the intentionally committed public copy → fixed.

Round 3 moved the Phase 4 browser click-through into a sandbox so it can't replace your approved fact bank. Round 4 approved.
