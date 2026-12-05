---
id: T05
role: code_qa
title: Review T03 (round 1)
status: done
round: 1
depends_on: [T03]
inputs: [request.md, outputs/coach/]
outputs: [reviews/R-T05.md, reviews/qa_tests/]
review_by: null
created: '2026-12-04T21:44:06'
started: '2026-12-04T21:44:12'
finished: '2026-12-04T21:45:00'
---
## Goal
Run the Coach's tests, write your own edge-case tests, and give a verdict.

## Instructions
Follow team/roles/code_qa.md: write edge tests from the statements before reading solutions.

Paths below and in the front matter are relative to `jobs/tidewater-analytics-associate-software-engineer-data-platfor-20261204/`. Read only the `inputs`, write only the `outputs`.
1. `python scripts/task.py --job tidewater-analytics-associate-software-engineer-data-platfor-20261204 start T05`
2. Do the work as your role file says.
3. Check every item of your role's Done checklist.
4. `python scripts/task.py --job tidewater-analytics-associate-software-engineer-data-platfor-20261204 done T05` (or `block T05 --reason "..."` if you cannot finish)

## Acceptance criteria
reviews/R-T05.md ends with `verdict: PASS` or `verdict: REVISE` followed by numbered issues (location, problem, required fix).

## Revision notes
None (round 1).
