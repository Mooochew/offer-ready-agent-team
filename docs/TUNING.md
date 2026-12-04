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

## Dry runs

None with real agents yet. They need Herdr, Claude Code and Codex installed (docs/DEVIATIONS.md D-2). The mechanism is proven with a fake agent: `tests/test_team.py::test_dry_run_with_fake_agent`.

Order, once the tools are installed (each is `[stateful]`, one real agent):

```
.venv/Scripts/python scripts/launch.py --real analyst
.venv/Scripts/python scripts/dry_run.py analyst <epic-job>
.venv/Scripts/python scripts/launch.py --close
```
Then repeat for writer, coach, hiring_manager and code_qa. Finish with the Manager:
`launch.py --real manager`, then `dry_run.py manager --posting postings/epic.md --keywords tmp/epic_keywords.json`.
