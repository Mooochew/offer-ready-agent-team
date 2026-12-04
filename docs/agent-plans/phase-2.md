# Phase 2 — Orchestration scripts and the fake team

**Goal:** the whole handoff machine — tasks, dispatch with fresh context, board pings, launcher — proven end to end with fake agents that cost nothing.

**Agent gate (reviewer checks):**
- Unit tests pass.
- The Herdr integration test passes: in a sandbox repo root, `launch.py --fake` plus `submit_job.py` runs a full job hands-off. That means T01 → T02/T03 in parallel → T04/T05 → one REVISE round → PASS → `final/` assembled and `ACTIVE` cleared.

**Phase complete (after your steps):**
- You watched one fake run end to end in Herdr.

## You do first

- Phase 1 is tagged and the profile is approved.
- Herdr isn't running a workspace called `offer-ready`.

## Agent steps

1. **`scripts/herdr_client.py`:** the only module that calls `herdr`.
   - Functions: `create_workspace`, `split`, `run(pane, text)`, `read(pane, lines)`, `wait_status(pane, status, timeout)`, `list_panes()`, `close_workspace()` (the command found in Phase 0 check 6). Each parses JSON where Herdr returns it.
   - **Fake-pane fallback** (per Phase 0 check 9): for panes `panes.json` marks `"kind": "fake"`, `wait_status` and the status used by `team_status` read `.herdr/status/<role>` (`idle|working`), which `fake_agent.py` writes. Real panes always use Herdr's own detection.
   - Tests use a fake client that records calls.
2. **`scripts/task.py`:**
   - `new` (from `team/templates/task.md`; fixed IDs `T01`–`T05`, round suffix `rN`; refuses existing IDs), `start`, `done`, `block`, `cancel`, `list` (table), `wait --until-any-done --timeout 100`.
   - Front matter goes through `pyyaml`, and every change appends to `log.md`. Defaults to `ACTIVE`.
   - `templates/task.md` and `templates/review.md` are minimal placeholders now; Phase 3 fills them in.
3. **`scripts/nudge.py <role> <task_id>`:** the fresh-context sequence from PLAN.md 4.5 (wait idle → `/clear` or `/new` by the role's tool → confirm the reset → wait idle → one self-contained line). On timeout it marks the task `blocked`. The role → tool and role → title map lives in `common.py`.
4. **`scripts/board.py [--watch]`:** renders the task table. In watch mode it redraws every 2 s and, when a task turns `done`, `blocked` or `cancelled`, nudges the Manager once per transition. Dedup state lives in `.herdr/board_state.json`. No pings while `.herdr/dry_run` exists or for a cancelled job.
5. **`scripts/launch.py [--fake] [--real role,role] [--close]`:**
   - Refuses if `panes.json` panes are alive.
   - Builds the 7-pane layout from PLAN.md 4.4, passes `REPO_ROOT` through, and puts `.venv/bin` first on PATH.
   - Starts each pane's process with `exec`, so a crash closes the pane visibly instead of leaving a bare shell that would receive the next nudge.
   - Starts real, fake or mixed agents, records each pane's `kind` in `panes.json`, and starts `board.py --watch`.
6. **`scripts/fake_agent.py --role <role>`:** reads lines from stdin like a TUI and writes `.herdr/status/<role>`.
   - `/clear` or `/new` prints "fresh session" and forgets state.
   - A dispatch line parses the task path, runs `task.py start`, writes stub outputs that satisfy the contract, and runs `task.py done`. The stubs use the counts from `request.md`, `[F##]` citations with real IDs from the job's fact bank, and pytest files that pass.
   - Reviewers return `verdict: REVISE` with two numbered issues in round 1 and `PASS` after that. `--always-pass` and `--always-revise` change that.
7. **`scripts/fake_manager.py`:** a deterministic version of the Manager's procedure from PLAN.md 4.8.
   - Reacts to `New client job` and `[auto]` lines: creates and dispatches tasks, creates revision and re-review tasks, applies the 2-round cap, assembles `final/` and clears `ACTIVE`.
   - It doubles as the executable spec the real Manager's role file must match.
8. **`scripts/check_citations.py <dir>`:** claim units per PLAN.md 4.10 (resume bullets, cover-letter sentences minus greeting and sign-off, outreach sentences, STAR sentences). Reports units with no citation and unknown IDs; exits 1 on any.
9. **`scripts/strip_citations.py <src> <dst>`** and **`scripts/export_docx.py <md> <docx>`** (pandoc).
10. **Finish `submit_job.py`** (reset the Manager, send the first line) and **`cancel_job.py`** (cancel open tasks too).
11. **Only if Phase 0 recorded the R1 fallback:** `scripts/worker_loop.py <role>` polls `tasks/` and runs `codex exec` / `claude -p` per task, using the flags from Phase 0 check 8.
12. **Tests:**
    - Unit: task state machine, ID and round naming, duplicate guard, board transition dedup and dry-run silence, nudge sequence order (fake `herdr_client`), fake-pane status fallback, citations checker on good and bad fixtures, the fake manager's decision table.
    - `tests/integration/test_fake_run.py` (`@pytest.mark.herdr`): in a `make_sandbox.py` root, launch fake, submit, wait up to 5 min, assert the expected task files, one revision round, `final/` present, `ACTIVE` cleared, then close.

Parallel: after steps 1–2, steps 6–7 (fakes) and steps 8–9 (citation tools) can go to subagents.

## Verification

```bash
.venv/bin/pytest -q
.venv/bin/pytest -q -m herdr
.venv/bin/python scripts/launch.py --close
```

## You do after

- `launch.py --fake`, attach with `herdr`, then submit the Epic posting with `submit_job.py --posting postings/epic.md --keywords tmp/epic_keywords.json`. Watch the board and the panes for one full run (2–3 minutes). This is the first "it works" moment.
- `launch.py --close`, then `cancel_job.py` if anything is left active.

## Review checklist

- No module except `herdr_client.py` invokes `herdr`.
- Workers (fake or real) never call Herdr. Completion is only `task.py done`; pings come only from `board.py`. The Manager reaches workers only through `nudge.py`.
- `nudge.py` waits for idle before and after the reset and confirms the reset.
- The fake run shows exactly: T01, T02, T03, T04, T05, T02r2, T03r2, T04r2, T05r2, all done, and `final/` with citations stripped plus a `.docx`.
- Cancel during a fake run stops further dispatch (no more pings for that job).
- The fake manager follows PLAN.md 4.8 exactly (IDs, cap, order).
- The integration test runs in a sandbox root, never the real repo.

## Watch out for

- Race: both reviewers finishing in the same second. The board must send two pings, and the fake manager must handle them in either order.
