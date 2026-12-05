---
id: T01
role: analyst
title: Map the posting to the fact bank
status: done
round: 1
depends_on: []
inputs: [request.md, posting.md, company_notes.md, profile/fact_bank.md]
outputs: [outputs/analyst/requirements_map.md]
review_by: null
created: '2026-12-04T21:39:42'
started: '2026-12-04T21:40:11'
finished: '2026-12-04T21:41:16'
---
## Goal
Turn the posting into a requirements map the Writer and Coach can work from.

## Instructions
Follow team/roles/analyst.md. List must-haves, nice-to-haves, keywords and likely interview topics; map each to fact IDs from profile/fact_bank.md or mark it GAP.

Paths below and in the front matter are relative to `jobs/tidewater-analytics-associate-software-engineer-data-platfor-20261204/`. Read only the `inputs`, write only the `outputs`.
1. `python scripts/task.py --job tidewater-analytics-associate-software-engineer-data-platfor-20261204 start T01`
2. Do the work as your role file says.
3. Check every item of your role's Done checklist.
4. `python scripts/task.py --job tidewater-analytics-associate-software-engineer-data-platfor-20261204 done T01` (or `block T01 --reason "..."` if you cannot finish)

## Acceptance criteria
requirements_map.md follows the schema in the role file; every row has [F##] IDs or GAP.

## Revision notes
None (round 1).
