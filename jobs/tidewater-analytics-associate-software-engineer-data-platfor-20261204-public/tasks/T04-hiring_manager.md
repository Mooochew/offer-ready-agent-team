---
id: T04
role: hiring_manager
title: Review T02 (round 1)
status: done
round: 1
depends_on: [T02]
inputs: [request.md, outputs/writer/, profile/fact_bank.md, outputs/analyst/requirements_map.md]
outputs: [reviews/R-T04.md]
review_by: null
created: '2026-12-04T21:42:47'
started: '2026-12-04T21:43:12'
finished: '2026-12-04T21:44:33'
---
## Goal
Verify every claim against the fact bank, score fit, and give a verdict.

## Instructions
Follow team/roles/hiring_manager.md: run check_citations.py first, then the chain of verification.

Paths below and in the front matter are relative to `jobs/tidewater-analytics-associate-software-engineer-data-platfor-20261204/`. Read only the `inputs`, write only the `outputs`.
1. `python scripts/task.py --job tidewater-analytics-associate-software-engineer-data-platfor-20261204 start T04`
2. Do the work as your role file says.
3. Check every item of your role's Done checklist.
4. `python scripts/task.py --job tidewater-analytics-associate-software-engineer-data-platfor-20261204 done T04` (or `block T04 --reason "..."` if you cannot finish)

## Acceptance criteria
reviews/R-T04.md ends with `verdict: PASS` or `verdict: REVISE` followed by numbered issues (location, problem, required fix).

## Revision notes
None (round 1).
