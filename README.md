# Offer Ready: a one-person career agency run by AI agents

Offer Ready turns one client's resume and one job posting into a complete, honest application and interview prep pack: a tailored resume, cover letter, outreach messages, STAR answers, Python practice problems with tests, questions for the interviewer and a cheat sheet. I act as the boss. A team of six AI agents, running side by side in [Herdr](https://herdr.dev) with Claude Code and Codex, does the work, reviews it and sends it back until it passes. The same request then goes to a single AI in one prompt, and the Compare page shows where the team did better and where it did worse.

**Scenario:** a career coaching agency. Job seekers send tailored applications to dozens of postings, and each one needs research, writing, fact-checking and interview prep. A single chat prompt tends to invent experience the client doesn't have; an agency separates the writer from the fact-checker. The client and companies in this repo are invented (see [Test data](#test-data)).

```mermaid
flowchart LR
    Me([Me: the boss]) -->|paste posting, Start| Web[Web app]
    Web -->|submit_job.py| Manager
    subgraph Herdr["Herdr space 'offer-ready' (one terminal per agent)"]
        Manager[Career Manager<br/>Claude Code]
        Analyst[Job Analyst<br/>Codex]
        Writer[Application Writer<br/>Claude Code]
        Coach[Interview Coach<br/>Codex]
        HM[Hiring Manager<br/>Codex]
        QA[Code QA<br/>Claude Code]
    end
    Manager -->|T01 task file| Analyst
    Analyst -->|requirements map| Writer & Coach
    Writer -->|T02 drafts| HM
    Coach -->|T03 problems + tests| QA
    HM -->|REVISE: numbered issues| Writer
    QA -->|REVISE: failing edge tests| Coach
    HM & QA -->|PASS| Manager
    Manager -->|finish_job.py| Final[final/ package + DOCX]
    Final --> Compare[Compare page:<br/>team vs single-prompt baseline]
```

## What is an agent and what is a script

| Agents (one Herdr terminal each) | Scripts (deterministic, no agent) |
| --- | --- |
| Career Manager, Job Analyst, Application Writer, Interview Coach, Hiring Manager, Code QA | Resume intake and fact drafting (`scripts/parse_resume.py`, `draft_facts.py`), task board and dispatch (`task.py`, `board.py`, `nudge.py`), final assembly (`finish_job.py`), the single-prompt baseline (`baseline/run_baseline.py`), evaluation and judges (`eval/`) |

The agents never call each other or Herdr. They read a task file, write their outputs to their own folder and run `python scripts/task.py done <ID>`. A status board (`board.py --watch`, in its own pane) watches the task files and rings the Manager when something changes.

## How the assignment's requirements are met

| Requirement | How |
| --- | --- |
| At least four roles, each with an instruction file (job, inputs, outputs, quality bar) | Six roles in [`team/roles/`](team/roles/), all built from one template ([`team/templates/role.md`](team/templates/role.md)) and checked by `scripts/lint_roles.py`. Shared rules: [`team/PROTOCOL.md`](team/PROTOCOL.md). |
| One coordinator, the only agent I talk to | The Career Manager. The web app (or `submit_job.py`) sends it the job; workers hear only from it, through `nudge.py`. |
| Herdr, every agent in its own terminal in one workspace, two or more AI tools | `scripts/launch.py` builds one Herdr space, `offer-ready`, with six agent panes and a status-board pane: Claude Code for the Manager, Writer and Code QA; Codex for the Analyst, Coach and Hiring Manager. |
| The coordinator breaks the request into a task file per role | The Manager creates `jobs/<slug>/tasks/T01-analyst.md` ... `T05-code_qa.md` with `task.py new`, each with inputs, outputs, `depends_on` and acceptance criteria. |
| Agents pick up tasks, save deliverables to an output folder, mark tasks done; no copying by hand | Each agent writes only `jobs/<slug>/outputs/<role>/` (reviewers: `reviews/`) and finishes with `task.py done`. Dispatch is a typed line in its pane; the next agent reads the files. |
| A reviewer checks the others' work, and work is sent back at least once | The Hiring Manager reviews the Writer, Code QA reviews the Coach, each on the opposite tool. A `REVISE` verdict with numbered issues becomes a revision task (`T02r2`), then a re-review, up to two rounds. |
| The same request to a single AI in one prompt, compared | [`baseline/prompt.md`](baseline/prompt.md) gets the same inputs and contract, on OpenAI and Claude, two runs each. The Compare page scores all runs the same way (see [Results](#results)). |

## The team

| Role | Tool | Role file | Job | Prompt-engineering techniques |
| --- | --- | --- | --- | --- |
| Career Manager | Claude Code | [manager.md](team/roles/manager.md) | Breaks the job into five tasks, dispatches each with a fresh context, routes reviews and revisions, assembles the package | Task decomposition with dependencies, deterministic decision table, bounded loops (2-revision cap), context isolation, self-check |
| Job Analyst | Codex | [analyst.md](team/roles/analyst.md) | Maps every posting requirement to fact-bank evidence or a GAP; picks interview topics | Structured output schema, grounding with citations, explicit GAP marking |
| Application Writer | Claude Code | [writer.md](team/roles/writer.md) | Writes the resume, cover letter, outreach and STAR answers, every claim cited `[F##]` | Grounding with citations, negative constraints ("never invent"), few-shot good vs. inflated bullet, targeted revisions |
| Interview Coach | Codex | [coach.md](team/roles/coach.md) | Writes Python practice problems with solutions and pytest tests, questions and a cheat sheet | Structured contracts, executable acceptance criteria (its tests must pass) |
| Hiring Manager | Codex | [hiring_manager.md](team/roles/hiring_manager.md) | Checks every claim unit against its cited facts; scores a rubric; PASS or REVISE | Chain-of-verification, anchored rubric with a hard verdict rule, tool-augmented review, cross-model review, few-shot sample review |
| Code QA | Claude Code | [code_qa.md](team/roles/code_qa.md) | Writes its own edge tests from the problem statements before reading solutions, runs both suites | Independent verification, tool-augmented review, hard verdict rule, cross-model review |

The fifteen techniques and where each lives are listed in [`docs/PLAN.md`](docs/PLAN.md#prompt-engineering-techniques). Each role file opens with a `Techniques:` comment naming its own. How the prompts were tuned on real dry runs, problem by problem, is in [`docs/TUNING.md`](docs/TUNING.md).

## Setup (Windows 11)

This build runs natively on Windows (no WSL; see [`docs/DEVIATIONS.md`](docs/DEVIATIONS.md) D-1). You need:

1. **Python 3.10+**, **Node.js LTS** and **Git for Windows** (for Git Bash).
2. **The Herdr desktop app** from [herdr.dev](https://herdr.dev). It installs `hc` and `herdr-app` under `%LOCALAPPDATA%\Programs\`; nothing needs to be on `PATH`.
3. **Claude Code:** `npm i -g @anthropic-ai/claude-code`, then run `claude` once in the repo folder to log in and trust the folder.
4. **Codex:** `npm i -g @openai/codex`, then run `codex` once in the repo folder and pick "Trust and continue".
5. Clone the repo, then copy `.env.example` to `.env` and fill in `OPENAI_API_KEY` and the model names (the comments in the file say what each is for).
6. In PowerShell, from the repo folder:
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts/setup.ps1
   ```
   It creates `.venv`, installs the Python packages (pandoc included) and the web dependencies, writes the Codex worker profile and reports any missing tool. It is safe to run twice.

To try everything without API keys or agents, set `OFFER_READY_FAKE_MODELS=1` and use `launch.py --fake`: canned model outputs and a fake team that follows the same protocol.

## How to run

```powershell
.venv/Scripts/python scripts/launch.py            # opens the 'offer-ready' space in Herdr with six agents
cd web; npm run dev                               # http://localhost:3000
```

1. Open the Herdr app and select the `offer-ready` space to watch the agents.
2. **Profile:** upload or paste a resume, review the drafted facts against their source quotes, accept them and approve the profile.
3. **New job:** paste a posting, edit the drafted keywords, click **Start**. The Job page shows the task board, the review timeline (REVISE, revision, PASS) and the log.
4. When the job is done, download the DOCX files from the Job page, then open **Compare** to run the baselines, evaluation and judges.

From the command line instead: `scripts/submit_job.py --posting <file> --keywords <file>`, `scripts/task.py list`, `scripts/board.py --watch`. Run tests with `.venv/Scripts/python -m pytest -q` (fake models, no network; about 2 minutes).

## Results

Showcase job: the Tidewater Analytics posting, one team run (all six agents real, no human input during the run) against four single-prompt baselines, two per model family. Generated by `scripts/results_table.py --job tidewater-analytics-associate-software-engineer-data-platfor-20261204-public`:

| Metric | Team | Baseline OpenAI #1 | Baseline OpenAI #2 | Baseline Claude #1 | Baseline Claude #2 |
| --- | --- | --- | --- | --- | --- |
| Contract followed (files, counts, limits) | yes | no | no | yes | yes |
| Claim units cited | 100% (69/69) | 98% (61/62) | 98% (61/62) | 100% (67/67) | 100% (67/67) |
| Unsupported claims, OpenAI judge | 1% (1/69) | 2% (1/62) | 2% (1/62) | 0% (0/67) | 1% (1/67) |
| Unsupported claims, Claude judge | 0% (0/69) | 2% (1/62) | 2% (1/62) | 0% (0/67) | 0% (0/67) |
| Posting keywords covered | 28% | 31% | 28% | 28% | 34% |
| All limits respected | yes | yes | yes | yes | yes |
| Practice problems whose own tests pass | 100% | 100% | 100% | 100% | 100% |
| Rubric: tailoring (1-5, blind) | 4.0 | 4.0 | 4.0 | 4.0 | 4.0 |
| Rubric: specificity (1-5, blind) | 4.0 | 4.0 | 4.0 | 4.0 | 4.0 |
| Rubric: tone (1-5, blind) | 3.2 | 4.0 | 3.0 | 3.0 | 4.0 |
| Rubric: prep usefulness (1-5, blind) | 3.0 | 3.0 | 3.0 | 3.0 | 3.0 |
| Revision rounds | 1 | - | - | - | - |
| Wall-clock time | 6 min | - | - | - | - |

**Judged excerpts** (every claim the judges called NOT_SUPPORTED, from `eval_data/tidewater-analytics-associate-software-engineer-data-platfor-20261204-public/judge-*.json`):

| Run | Claim | OpenAI judge | Claude judge |
| --- | --- | --- | --- |
| Team, cover letter | "At Fernhill Health Partners, the validation checks I added caught about 300 bad rows a week." | NOT_SUPPORTED: the cited fact gives the 300 rows, but not that Jordan added the checks | PARTIAL: same reason |
| Baseline OpenAI #1, cover letter | "I am applying for the Associate Software Engineer, Data Platform role." | NOT_SUPPORTED: no citation | NOT_SUPPORTED |
| Baseline OpenAI #2, outreach | "Hi, I'm a CS student with Python data-loading and PostgreSQL experience, including validation checks that caught about 300 bad rows a week." | NOT_SUPPORTED: no citation | NOT_SUPPORTED |
| Baseline Claude #2, STAR answer | "Five slow reporting queries were behind that load time." | NOT_SUPPORTED: the fact says five queries were rewritten, not that they caused the load time | PARTIAL: same reason |

### What the team did better

- **It kept the contract.** Every file, count, limit and citation was right. Both OpenAI baselines left one claim uncited (61/62), which breaks the contract; the Claude baselines kept it too.
- **Its work was checked before it shipped, and the check changed the work.** Code QA ran its own edge tests on the Coach's practice problems and sent them back (`reviews/R-T05.md`): the statement for p01 didn't say whether a valid row keeps its extra keys, and the solution and a test disagreed on it. The Coach fixed the statement in T03r2, and the re-review passed. No baseline output is reviewed by anyone.
- **Gaps are named, not papered over.** The summary lists 10 gaps (for example Airflow or Dagster, cloud platforms, a cloud data warehouse) that the team declined to imply. A baseline writes the same kind of list, but nothing checks that it then keeps to it.
- **Every step leaves a record:** task files, reviews with verdicts, a log and `summary.md`, so a reader can see who did what and why.

### What the team did worse

- **Quality came out about even.** On the blind rubric the team tied every baseline on tailoring (4.0), specificity (4.0) and prep usefulness (3.0), and scored lower on tone (3.2, against 4.0 for two baselines). Keyword coverage was 28% against 28-34%. Unsupported claims were 0-1 for every run under both judges. The baseline prompt carries the same grounding rules as the team, which makes it a strong baseline: on this posting, the team's edge is reliability and review, not better prose.
- **Time:** the team run took 6-7 minutes (submitted 21:39, finished 21:46), against 40-44 s for an OpenAI baseline and 140-143 s for a Claude one.
- **Cost:** not metered (the agents run on Claude Pro and ChatGPT subscriptions), but a team run is six agent sessions, each turn a loop of many model calls, against one call per baseline.
- **The reviewer was less strict than the judges.** The Hiring Manager gave the writing 5/5 on grounding and passed it on round 1; the OpenAI judge still found one claim that says more than its cited fact.
- **Failure modes:** during tuning, agents stopped at permission prompts, misread their role, and once asked for another agent's files (all logged and fixed in [`docs/TUNING.md`](docs/TUNING.md)). A reviewer can also be over-strict (it once flagged "I applied for the role" in a follow-up message as an unsupported claim).

### Limitations

- One team run on one showcase posting. Read the numbers as evidence for this posting, not as a general result.
- The team can run its own tests; the baseline can't, so the test pass rate favors the team by design (here every run passed its own tests anyway).
- The judges are LLMs. Two families (OpenAI and Claude) judge every claim because the Hiring Manager is an OpenAI model too. Their verdicts were not checked against a human sample. They agree on direction (both flag the same weak claims above) but not on severity: the Claude judge calls two of them PARTIAL.
- Practice problems are Python only.
- The client and companies are invented, so nothing here is evidence about real hiring outcomes.

## Comparison protocol

- **Dev vs. showcase:** every prompt, team and baseline, was tuned on the Harborline posting only. The Tidewater posting was named as the showcase before tuning and run once after tuning was frozen.
- **Freeze:** the baseline prompt was frozen before the showcase job was submitted (its last change, the resume-format rule in DEVIATIONS D-9, came after the `baseline-v1` tag; each baseline's `run.json` records the prompt's `prompt_sha256`), and the team's role files are hashed into each job's `request.md` (`team_hash`).
- **Same contract:** the baseline gets the same posting, company notes, resume, fact bank, counts, limits and citation rule, and must return the same files. A broken contract is reported, not retried.
- **Two families, two runs each:** OpenAI `gpt-6-luna` (the Codex agents' model) and Claude Haiku 5.5 (the Claude Code agents' model).
- **Scoring:** deterministic metrics (`eval/evaluate.py`: citation and keyword coverage, limits, own-test pass rate, process stats); claim-by-claim verdicts from an OpenAI judge (`gpt-6.2-sol`) and a Claude judge that see only the stripped claim and its facts (`eval/judge.py`); and a blind A/B rubric with randomized labels saved to `judge-mapping.json`. The two judges come from different model families, so neither grades only its own family's work; their verdicts were not checked against a human sample.
- File formats: [`docs/EVAL_FORMAT.md`](docs/EVAL_FORMAT.md).

## Test data

The client, Jordan Avery, is a fictional graduating CS student; the resume lives in the git-ignored `profile/`. The postings `postings/harborline.md` (dev) and `postings/tidewater.md` (showcase) are from invented companies. The committed showcase job (`jobs/<slug>-public/`, `eval_data/<slug>-public/`) is a redacted copy made by `scripts/redact_job.py`: no email, phone or street address.

## Repository map

| Path | What |
| --- | --- |
| `team/` | Protocol, role files and templates: the agents' instructions |
| `scripts/` | Intake, task board, dispatch, Herdr client, assembly, checks |
| `baseline/` | The single-prompt baseline |
| `eval/` | Keyword drafting, metrics, judges |
| `web/` | Next.js app: Profile, New job, Job board, Compare |
| `tests/` | Unit and integration tests (sandboxed, fake models) |
| `docs/` | Plan, deviations, tuning log, evaluation formats, video script |
