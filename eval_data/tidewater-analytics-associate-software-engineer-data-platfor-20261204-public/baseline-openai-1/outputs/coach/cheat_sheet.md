# Data Platform Interview Cheat Sheet

## Python pipeline patterns
- Validate records at the boundary; check required fields, types, ranges, and duplicate keys before transforming.
- Prefer explicit errors for invalid inputs over silently accepting corrupt data.
- Use dictionaries for keyed aggregation and sets for membership or duplicate detection.
- Keep transformations deterministic and idempotent where possible; define how duplicate IDs and timestamp ties are handled.
- Use `pytest.mark.parametrize` for validation cases; cover empty inputs, invalid values, duplicates, and boundary values.
- Keep functions small and testable. Separate parsing, validation, transformation, and reporting.

## SQL and performance
- Join on keys with understood cardinality; aggregate only after confirming the intended grain.
- For slow queries, inspect the query plan, filters, joins, and sort/group operations before changing indexes.
- Use indexes that match common filters and joins; measure before and after.
- Common table expressions can clarify multi-step queries; verify how the database plans them.
- Be precise about `NULL`, duplicate rows, and inclusive/exclusive time boundaries.

## Debugging and operations
- Reproduce the failure with a small input, inspect logs and pipeline checkpoints, then isolate the failing stage.
- Track counts at each stage: received, valid, rejected, and written.
- Make errors observable with structured logs and metrics; document recovery steps in a runbook.
- Add a regression test for the root cause, not just the immediate symptom.

## Problem core ideas
- **p01:** Validate input rows, then aggregate units and revenue by store/SKU.
- **p02:** Validate records in order and use a set to flag later valid duplicates.
- **p03:** Keep the maximum timestamp per event ID, then sort deterministically.
- **p04:** Compute rejection rate safely, including the zero-record case.
