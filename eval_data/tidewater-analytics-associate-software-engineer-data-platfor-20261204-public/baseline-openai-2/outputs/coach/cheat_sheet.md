# Interview Cheat Sheet

## Python pipeline patterns
- Validate at the boundary: check required keys, types, ranges, and formats before transforming records.
- Remember `bool` is a subclass of `int`; use `isinstance(value, bool)` to reject booleans when accepting integer amounts.
- Use dictionaries for aggregation: `totals[key] = totals.get(key, 0) + amount`.
- Use `date.fromisoformat` or `datetime.fromisoformat` for parsing ISO date/time values, and handle invalid inputs with `try`/`except ValueError`.
- Use deterministic tie-breaking in output, such as sorting by `(-total, name)`.
- Think about idempotency, duplicates, missing fields, empty inputs, and what should happen to invalid rows.
- For tests, cover normal input, empty input, invalid values, and edge rules such as ties and zero values.

## SQL and debugging reminders
- For joins, identify key columns and expected row cardinality; check for accidental row multiplication.
- Aggregate with `GROUP BY` and filter groups with `HAVING`; filter source rows with `WHERE`.
- Use indexes to support selective filters and join keys, but confirm the query plan and measure before and after.
- CTEs can make multi-step queries easier to read; inspect whether their use helps the actual plan.
- On a failed pipeline run, find the failing stage, inspect logs and representative records, reproduce the issue, isolate the cause, add a regression test, and document the recovery.
- Track useful operational signals: run status, row counts, validation failures, duration, and error rates.

## Problem core ideas
- **p01:** Validate row fields, then aggregate amounts by store and date.
- **p02:** Validate required fields and ISO dates, returning invalid row indexes.
- **p03:** Parse timestamps, retain the latest event per ID, and keep deterministic output order.
- **p04:** Aggregate units, then rank by descending totals with an alphabetical tie-break.
