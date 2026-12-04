# Prompt tuning log

One entry per change to a role file, the protocol, a template or the allowlist, made because of a dry run or a team run. Tuning happens only on the Epic dev posting (PLAN.md "Baseline and evaluation").

| Date | Role | Problem seen | Edit made | Evidence |
| --- | --- | --- | --- | --- |
| 2026-12-04 | all | (first version, written before any real dry run) | Initial role files from team/templates/role.md | `lint_roles.py` passes |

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
