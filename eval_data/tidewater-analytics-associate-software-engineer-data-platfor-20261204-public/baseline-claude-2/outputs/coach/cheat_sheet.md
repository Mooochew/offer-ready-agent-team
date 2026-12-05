# Cheat sheet: Python and SQL for the Data Platform role

## Core Python idioms
- Duplicate check: keep a `set` of seen keys; build keys as `tuple(row[f] for f in fields)`.
- Grouped totals: `totals[key] = totals.get(key, 0) + value`, or `collections.defaultdict(int)`.
- Latest-wins mapping: assigning `d[k] = v` in a loop keeps the last value seen.
- Dates: `date.fromisoformat("2026-03-01")`, step with `timedelta(days=1)`, compare dates directly.
- Type checks: `isinstance(True, int)` is True, so exclude `bool` when you mean integers.
- Errors: `ValueError` for bad values, `TypeError` for wrong types, `KeyError` from a missing dict key.
- Typing: `list[dict[str, Any]]`, `dict[tuple[str, str], int]`, `tuple[str, ...]`.
- Tests: `pytest.raises(ValueError)` checks an exception; compare whole results with `==`.
- Stdlib only: `collections`, `datetime`, `typing`.

## SQL reminders
- `JOIN ... ON` keeps matching rows; `LEFT JOIN` also keeps unmatched left-side rows.
- Aggregation: `GROUP BY store_id, sale_date` with `SUM(quantity)`.
- Duplicates: `GROUP BY key HAVING COUNT(*) > 1`.
- Performance: index columns used in `WHERE` and `JOIN` conditions; a CTE (`WITH name AS (...)`) names an intermediate step.

## One line per problem
- p01: Track seen keys in a set and return repeats in input order.
- p02: Sum `quantity` per (store, day) in a dict, checking types first.
- p03: Walk each day in the range with `timedelta` and collect days missing from a set.
- p04: Overwrite each pipeline's entry in a dict so the last run wins; validate names and statuses.
