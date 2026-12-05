---
id: T02
role: writer
title: Write the application materials
status: done
round: 1
depends_on: [T01]
inputs: [request.md, posting.md, company_notes.md, profile/resume.md, profile/fact_bank.md,
  outputs/analyst/requirements_map.md]
outputs: [outputs/writer/resume.md, outputs/writer/cover_letter.md, outputs/writer/outreach.md,
  outputs/writer/star_answers.md, outputs/writer/changelog.md]
review_by: T04
created: '2026-12-04T21:41:20'
started: '2026-12-04T21:41:26'
finished: '2026-12-04T21:42:45'
---
## Goal
Write the tailored resume, cover letter and the other deliverables request.md asks for.

## Instructions
Follow team/roles/writer.md. Use the counts in request.md. Cite every claim unit as [F##].

Paths below and in the front matter are relative to `jobs/tidewater-analytics-associate-software-engineer-data-platfor-20261204/`. Read only the `inputs`, write only the `outputs`.
1. `python scripts/task.py --job tidewater-analytics-associate-software-engineer-data-platfor-20261204 start T02`
2. Do the work as your role file says.
3. Check every item of your role's Done checklist.
4. `python scripts/task.py --job tidewater-analytics-associate-software-engineer-data-platfor-20261204 done T02` (or `block T02 --reason "..."` if you cannot finish)

## Acceptance criteria
Every file listed in outputs exists, limits hold, and check_citations.py passes on outputs/writer/.

## Revision notes
None (round 1).
