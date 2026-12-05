# Prompt tuning log

One entry per change to a role file, the protocol, a template or the allowlist, made because of a dry run or a team run. Tuning happens only on the Epic dev posting (PLAN.md "Baseline and evaluation").

| Date | Role | Problem seen | Edit made | Evidence |
| --- | --- | --- | --- | --- |
| 2026-12-04 | all | (first version, written before any real dry run) | Initial role files from team/templates/role.md | `lint_roles.py` passes |
| 2026-12-04 | code_qa, coach | Phase 3 review: `python -m pytest` isn't on the agent allowlist, so Code QA would stop at a permission prompt | Commands changed to the allowlisted `pytest ...` (the venv is first on PATH) | review round 1 |
| 2026-12-04 | all workers | Phase 3 review: bare `profile/...` inputs could be read as the repo's own profile | Inputs now say paths are relative to `jobs/<slug>/` | review round 1 |
| 2026-12-04 | manager | Cap row didn't match fake_manager for a REVISE with no numbered issues; the user was named in a prompt | Row reworded to match; "the user" instead of a name | review round 1 |
| 2026-12-04 | coach | Told to use the posting, but its inputs don't include posting.md | Points to the requirements map, which quotes the posting | review round 1 |
| 2026-12-04 | code_qa | Hard rule said an ambiguous statement means REVISE; the verdict rule didn't | Verdict rule now includes it | review round 1 |
| 2026-12-04 | writer | Few-shot example was healthcare, close to the dev posting's domain | Switched to an invented retail example | review round 1 |
| 2026-12-04 | review template | The format-rules comment sat after the issues and would be parsed into the last issue | Comment moved to the top | review round 1 |
| 2026-12-04 | nudge (Codex panes) | First real Analyst dry run: Codex 0.174 answers `/new` with a "Where should the new conversation run?" menu; the dispatch line was typed into it, picked "new Git worktree" (no .venv there) and lost the slug | nudge presses Enter at the menu (keeps the current folder) before sending; regression tests with a fake menu | analyst dry run 1 |
| 2026-12-04 | herdr_client (hc) | Analyst dry run 2: after the /new menu, the dispatch line was pasted but its Enter was dropped; the line sat in the input box (turn never started) | `HcBackend.run` confirms the agent starts working within 8 s and presses Enter once more if not; fails loudly otherwise | analyst dry run 2 |
| 2026-12-04 | codex worker profile | Analyst dry run 3: in the Windows "elevated" Codex sandbox the .venv Python fails ("No Python at ...Python310"), so task.py could not run | Worker profile sets `[windows] sandbox = "unelevated"` (your decision; team agents only, writes still limited to the workspace) | analyst dry run 3 |

## Dry runs

None with real agents yet. Herdr (desktop app), Claude Code and Codex are now installed and signed in. The fake team runs in real Herdr panes (`pytest -m herdr`). The mechanism is proven with a fake agent: `tests/test_team.py::test_dry_run_with_fake_agent`.

Before the first real run:
1. Trust the repo folder in Codex once: run `codex` in the repo folder and pick "Trust and continue". Claude Code's trust is already accepted.
2. Run the Phase 0 spike once: `.venv/Scripts/python spike/spike_herdr.py`. Its checks 3 and 4 show whether Codex reports idle/working to Herdr. If it doesn't, nudges to Codex panes time out waiting for idle, and herdr_client needs a fallback for Codex (to be decided from the spike's evidence).

Order (each is `[stateful]`, one real agent):

```
.venv/Scripts/python scripts/launch.py --real analyst
.venv/Scripts/python scripts/dry_run.py analyst <harborline-job>
.venv/Scripts/python scripts/launch.py --close
```
Then repeat for writer, coach, hiring_manager and code_qa. Finish with the Manager:
`launch.py --real manager`, then `dry_run.py manager --posting postings/tidewater.md --keywords tmp/tidewater_keywords.json`.
