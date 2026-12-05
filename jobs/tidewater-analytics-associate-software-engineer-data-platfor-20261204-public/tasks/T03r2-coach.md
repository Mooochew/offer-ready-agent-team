---
id: T03r2
role: coach
title: 'Build the Python interview prep pack: revision round 2'
status: done
round: 2
depends_on: [T05]
inputs: [request.md, outputs/analyst/requirements_map.md, reviews/R-T05.md, outputs/coach/]
outputs: [outputs/coach/problems/, outputs/coach/solutions/, outputs/coach/tests/,
  outputs/coach/questions.md, outputs/coach/cheat_sheet.md, outputs/coach/changelog.md]
review_by: T05r2
created: '2026-12-04T21:45:03'
started: '2026-12-04T21:45:23'
finished: '2026-12-04T21:45:50'
---
## Goal
Fix exactly the 1 numbered issues from reviews/R-T05.md.

## Instructions
Change only what each issue requires. Log each fix in your changelog.md as `round 2, issue N: <what changed>`. Do not rewrite unrelated parts.

Paths below and in the front matter are relative to `jobs/tidewater-analytics-associate-software-engineer-data-platfor-20261204/`. Read only the `inputs`, write only the `outputs`.
1. `python scripts/task.py --job tidewater-analytics-associate-software-engineer-data-platfor-20261204 start T03r2`
2. Do the work as your role file says.
3. Check every item of your role's Done checklist.
4. `python scripts/task.py --job tidewater-analytics-associate-software-engineer-data-platfor-20261204 done T03r2` (or `block T03r2 --reason "..."` if you cannot finish)

## Acceptance criteria
Each problem has a statement, a solution and pytest tests, and the tests pass.

## Revision notes
From reviews/R-T05.md:

1. Location: problems/p01.md, Statement (the sentence "Extra keys are ignored."). Problem: the statement does not say whether a valid row's extra keys appear in the output. Failing input: `{"transaction_id": "A", "store_id": "S1", "sale_date": "2026-01-02", "amount_cents": 5, "extra": 1}` — the solution returns the row with `extra` kept; my test expects `extra` dropped; the statement supports both. Required fix: state the output rule explicitly. The solution and the Coach's test keep extra keys, so the statement should say "valid rows are returned with all of their keys, with transaction_id and store_id stripped" (or, if dropping is intended, change the solution and the Coach's test together). On re-review I will align `test_qa_p01.py::test_extra_keys_ignored_and_order_preserved` to whichever rule the statement states.
