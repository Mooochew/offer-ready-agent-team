# Agent build plan

Claude Code writes the code. You set things up, make the calls only a human can make, and approve. Each phase has its own plan file here, and every phase runs the same loop.

## The loop

1. Do the phase's **You do first** steps.
2. In `~/offer-ready`, start `claude` and type `/phase N`.
3. Claude reads the plan, checks your prerequisites, and proposes a numbered plan. Read it and say OK (or correct it).
4. Claude builds, runs the verification commands, and gets the `phase-reviewer` subagent to approve the **Agent gate**.
5. Do the phase's **You do after** steps (usually: try it yourself), then tell Claude they're done. The reviewer checks the **Phase complete** items.
6. Tell Claude to commit. It tags `phase-N`.

Commands marked `[stateful]` install things, call paid models, overwrite data or create runs. They run once, never as a re-check.

If a session gets long or confused, start a fresh one and type `/phase N` again. The plan files, `docs/DEVIATIONS.md` and git history carry the state, not the chat.

## Phases

| Phase | Agent builds | You do | Est. |
|---|---|---|---|
| 0 | `setup.sh`, Codex profile, spike script that tests Herdr, both agents, fake panes and Node | Install WSL, Claude Code, keys; run `setup_system.sh` with sudo; open a browser | 3 h |
| 1 | Repo skeleton, permissions file, shared libs, test sandbox, resume intake and job submit CLIs | Drop in your resume, review and approve the fact bank | 4 h |
| 2 | Task system, dispatch, board, launcher, fake agents, citation tools, end-to-end fake run | Watch one fake run in Herdr | 3 h |
| 3 | Protocol, templates, six role files, role linter, output validator, single-role dry runs | Read the role files; approve tone | 4 h |
| 4 | Next.js app: all pages and API routes, tested against the fake team | Click through every flow in your browser | 7 h |
| 5 | Run report tool, Showcase/Frozen toggles and freeze guard, tuning edits | Run Epic tuning jobs, then Viasat once (recorded), then a third posting | 6 h |
| 6 | Baseline runner, evaluator, judges, Compare page, redaction | Run baselines and evaluation; do the human check; approve the public copy | 4 h |
| 7 | README, results table, video script, fresh-clone test | Record, edit, upload, submit | 3 h |

## Things that save time and money

- **Fake team.** `launch.py --fake` fills every pane with fake agents that follow the protocol without calling a model. Phases 2 and 4 are built and tested entirely against it.
- **Mixed team.** `launch.py --real writer` (Phase 3 onward) runs one real agent with fakes around it, so you tune one role at a time.
- **Run report.** `run_report.py <job>` (Phase 5) turns a finished run into a one-page summary Claude can read to propose prompt fixes.
- Set a monthly usage limit in the OpenAI dashboard before Phase 3, the first phase that runs real agents.

## When something goes wrong

- A verification command fails repeatedly: ask Claude for the smallest change that would make the design work, and record it in `docs/DEVIATIONS.md`.
- The reviewer and the builder disagree: you decide. The reviewer's checklist is in each phase file, so you can check the claim yourself.
- A Phase 0 spike check fails: follow the fallback the spike writes into `spike/RESULTS.md` (relaunch per job, or the `worker_loop.py` fallback from PLAN.md R1) before starting Phase 1.
