Team agents (Career Manager, Job Analyst, Application Writer, Interview Coach, Hiring Manager, Code QA): ignore this file and follow `team/PROTOCOL.md` instead.

# Offer Ready: dev notes

These notes are for development sessions that build Offer Ready.

- Design: `docs/PLAN.md`. Phase plans: `docs/agent-plans/phase-N.md`. Run one with `/phase N`.
- Start a new session with `docs/HANDOFF.md` (current state and next step).
- Anything that differs from the plan goes in `docs/DEVIATIONS.md`. Read it first. The big one: this build runs natively on Windows, not in WSL.
- Python interpreter: `.venv/Scripts/python` on Windows (`.venv/bin/python` on Linux/macOS). Where a phase plan says `.venv/bin/...`, use the Windows path.

## Code style

- Write explicit code with clear names, blank lines between logical blocks and sparse comments that explain why, not what.
- Every CLI uses `argparse`, so it has `--help`. Exit codes: 0 for ok, 1 for refused or failed, 2 for usage errors.
- Repo paths go only through `scripts/common.py` (`web/lib/paths.ts` on the web side). Herdr is called only from `scripts/herdr_client.py`.
- Tests run in a `make_sandbox.py` root with `OFFER_READY_FAKE_MODELS=1`. They never touch the real `profile/`, `jobs/` or `eval_data/`, and they never call the network.
- Commands marked `[stateful]` in a phase plan run once and are never re-run as a check.
- Never print or commit secrets. `.env` is never read into output.
