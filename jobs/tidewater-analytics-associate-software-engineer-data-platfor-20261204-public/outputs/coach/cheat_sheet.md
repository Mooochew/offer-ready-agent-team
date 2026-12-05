# Data Platform Interview Cheat Sheet

## Python patterns
- Validate explicitly at the boundary: check types before calling string methods; remember `bool` is a subclass of `int` (`isinstance(True, int)` is true).
- Use `dict.get(key, default)` to accumulate totals or counts in one pass. For each input record, update a compact aggregate rather than repeatedly scanning prior rows.
- Parse dates with `datetime.date.fromisoformat`; catch `ValueError` and report a clear validation failure.
- Preserve determinism: define tie handling, stable input order, and sorting order for generated diagnostics.
- Keep transformations pure when possible: build new output records and leave caller-owned input unchanged.
- For status snapshots, compare event timestamps and spell out tie behavior. For a latest-event stream, the replacement condition determines whether the first or last tied event wins.
- Data quality checks are separate predicates: presence, minimum volume, valid values, uniqueness, and freshness can each produce actionable diagnostics.
- Complexity: a single pass over `n` rows is O(n); dictionary grouping is typically O(n) time and O(g) space for `g` groups.

## Problem reminders
- p01: Validate fields in the specified order, normalize IDs, and retain row indices for errors.
- p02: Aggregate sales by `(YYYY-MM, region)` with a dictionary in one pass.
- p03: Track each pipeline's latest timestamp; replace on ties so the later input wins.
- p04: Count per store once, then emit missing, low-count, and row-level amount issues in the required order.
