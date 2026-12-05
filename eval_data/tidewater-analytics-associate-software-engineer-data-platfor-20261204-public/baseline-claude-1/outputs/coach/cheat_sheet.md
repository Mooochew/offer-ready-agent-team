# Cheat sheet: Python for data pipelines

## Core idioms
- `dict.get(key)` returns `None` instead of raising `KeyError`. Use it for optional fields.
- `dict.setdefault(key, []).append(x)` groups rows by key in one line.
- `sorted(d.items())` returns pairs in key order. `dict(sorted(...))` keeps that order.
- `set` membership is O(1). Use it to detect duplicates while scanning once.
- `enumerate(rows)` gives 0-based indexes for error reports.
- Tuple unpacking (`key, ts, value = record`) names fields clearly.
- `str.strip()` handles blank and padded values. Check for emptiness after stripping.
- `isinstance(x, bool)` must be checked before `isinstance(x, int)`, because `bool` subclasses `int`.
- Type hints: `list[dict[str, str | None]]` needs Python 3.10 or later.
- `raise ValueError(...)` and `raise TypeError(...)` make bad input visible.
- `pytest.raises(ValueError)` asserts that an error is raised.

## SQL to Python mappings
- `GROUP BY` maps to a dict keyed by the group column, with accumulation.
- `JOIN` maps to a hash join: index one side in a dict, then probe it.
- `DISTINCT ON` or "latest per key" maps to a dict that keeps the max by timestamp.

## One line per problem
- p01: Track seen IDs in a set; treat missing, None and blank values as invalid, and keep the first occurrence.
- p02: Accumulate totals in a dict with `get`, validate each amount, and return keys sorted.
- p03: Keep the record with the largest timestamp, using `>=` so later ties win, and validate every record.
- p04: Build a dict index on the right side, probe it per left row, and reject shared non-key columns.
