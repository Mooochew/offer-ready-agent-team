=== FILE: outputs/writer/resume.md ===
# Jordan Avery
[email] | [phone] | github.com/jordan-avery-dev | Madison, WI

## Education
### BS in Computer Science, Lakeshore State University | Expected May 2027 [F05]
- GPA 3.6 / 4.0 [F06]
- Dean's List for five semesters [F07]
- Relevant coursework: Database Systems, Distributed Systems, Software Engineering, Operating Systems, Computer Networks, Data Structures and Algorithms [F08]

## Experience
### Software Engineering Intern, Pinecrest Supply Co | May 2026 – August 2026 [F09]
- Built a REST endpoint in Python with FastAPI that returns warehouse stock levels; three internal dashboards use it [F10][F11]
- Rewrote a nightly inventory reconciliation job in SQL and Python, cutting its runtime from 40 minutes to 12 minutes [F12][F13]
- Wrote 85 pytest unit tests for the order-import service, raising its line coverage from 52% to 81% [F14][F15]
- Added structured logging to two services and set up a Grafana dashboard for their error rates [F16][F17]
- Took part in code reviews and a weekly on-call shadow rotation with a team of six engineers [F18]

### Teaching Assistant (Data Structures), Lakeshore State University | January 2025 – May 2026 [F19]
- Led two weekly lab sections of about 30 students each on linked lists, trees, graphs and hashing [F20]
- Wrote a Python autograder that runs student submissions against hidden test cases, used by 240 students per semester [F21][F22]
- Held four office hours a week and graded programming assignments in Java and Python [F23][F24]

### Data Engineering Intern, Fernhill Health Partners | May 2025 – August 2025 [F25]
- Wrote Python scripts that load daily appointment exports from 14 clinics into a PostgreSQL reporting database [F26]
- Added validation checks that flag missing and duplicate visit records before each nightly load, catching about 300 bad rows a week [F27][F28]
- Rewrote five slow reporting queries with indexes and common table expressions, cutting the clinic dashboard's load time from 9 seconds to 2 seconds [F29][F30]
- Wrote a runbook for the nightly load that the analytics team's on-call analyst uses when a load fails [F31]

## Projects
### CampusEats: food truck locator (React, Node.js, PostgreSQL), team of four | Spring 2026 [F32]
- Designed the PostgreSQL schema and wrote the Node.js API for truck locations and menus [F33]
- Deployed the app with Docker on a university-provided Linux VM; about 400 students used it during the semester [F34][F35]

### Raft consensus implementation (Go), Distributed Systems course | Fall 2025 [F36]
- Implemented leader election and log replication for a five-node Raft cluster [F37]
- Wrote tests that simulate network partitions and node crashes; the tests passed all course test suites [F38][F39]

### Personal finance tracker (Python, SQLite, Flask), personal project | 2024 [F40]
- Built a Flask web app that imports bank CSV exports and categorizes spending with simple rules [F41]
- Added charts of monthly spending with Chart.js [F42]

## Skills
- Languages: Python, Java, Go, JavaScript, SQL [F43]
- Frameworks and tools: FastAPI, Flask, React, Node.js, pytest, Git, Docker, Linux, PostgreSQL, SQLite, Grafana [F44]
- Practices: unit testing, code review, REST API design, CI with GitHub Actions [F45]

## Activities
- Member, Lakeshore State ACM chapter; organized a 24-hour hackathon with 120 participants (2025) [F46]
- Volunteer tutor, Madison Public Library coding club for high school students (2024 – present) [F47]
=== FILE: outputs/writer/cover_letter.md ===
Dear Hiring Team,

I'm a Computer Science student at Lakeshore State University, expected to graduate with a BS in May 2027 [F05]. Across three roles, I have used Python and SQL to load, validate and transform data [F09][F19][F25][F12][F26][F27].

At Fernhill Health Partners, I wrote Python scripts that load daily appointment exports from 14 clinics into a PostgreSQL reporting database [F26]. I added validation checks that flag missing and duplicate visit records before each nightly load, catching about 300 bad rows a week [F27][F28]. I also rewrote five slow reporting queries with indexes and common table expressions, cutting the clinic dashboard's load time from 9 seconds to 2 seconds [F29][F30].

At Pinecrest Supply Co, I rewrote a nightly inventory reconciliation job in SQL and Python, cutting its runtime from 40 minutes to 12 minutes [F12][F13]. I wrote 85 pytest unit tests for the order-import service, raising its line coverage from 52% to 81% [F14][F15]. I also added structured logging to two services and set up a Grafana dashboard for their error rates [F16][F17].

As a Teaching Assistant for Data Structures, I led two weekly lab sections of about 30 students each and wrote a Python autograder used by 240 students per semester [F19][F20][F21][F22]. I'm also a volunteer tutor for the Madison Public Library coding club for high school students [F47].

Sincerely,
Jordan Avery
=== FILE: outputs/writer/outreach.md ===
## LinkedIn note
Hi, I'm a Computer Science student at Lakeshore State University, expected May 2027, and I'd like to connect about the Associate Software Engineer role at Tidewater Analytics [F05].

## Follow-up
Hello,

Thanks for connecting; I'm a Computer Science student at Lakeshore State University, expected May 2027 [F05]. At Fernhill Health Partners, I wrote Python scripts that load daily appointment exports from 14 clinics into a PostgreSQL reporting database [F26]. I also added validation checks that flag missing and duplicate visit records before each nightly load [F27].

Best,
Jordan Avery
=== FILE: outputs/writer/star_answers.md ===
## Q1. Tell me about a time you investigated or fixed a problem in a data pipeline.

**Situation:** During my Data Engineering internship at Fernhill Health Partners in 2025, I wrote scripts that load daily appointment exports from 14 clinics into PostgreSQL [F25][F26].

**Task:** Bad records in those exports had to be caught before each nightly load reached the reporting database [F27].

**Action:** I added validation checks that flag missing and duplicate visit records before each nightly load [F27].

**Result:** The checks caught about 300 bad rows a week [F28].

## Q2. Describe a time you improved the performance of a slow query.

**Situation:** At Fernhill Health Partners, the clinic dashboard took 9 seconds to load [F30].

**Task:** Five slow reporting queries were behind that load time [F29].

**Action:** I rewrote those five queries with indexes and common table expressions [F29].

**Result:** The clinic dashboard's load time dropped from 9 seconds to 2 seconds [F30].

## Q3. Tell me about a time you improved test coverage.

**Situation:** At Pinecrest Supply Co, the order-import service had line coverage of 52% [F14][F15].

**Task:** The order-import service needed more unit tests [F14][F15].

**Action:** I wrote 85 pytest unit tests for the order-import service [F14].

**Result:** Its line coverage rose from 52% to 81% [F15].

## Q4. Tell me about a time you taught or mentored others.

**Situation:** I was a Teaching Assistant for Data Structures at Lakeshore State University from January 2025 to May 2026 [F19].

**Task:** My lab sections covered linked lists, trees, graphs and hashing [F20].

**Action:** I led two weekly lab sections of about 30 students each and wrote a Python autograder that runs student submissions against hidden test cases [F20][F21].

**Result:** The autograder was used by 240 students per semester [F22].

## Q5. Describe a time you documented a system for others.

**Situation:** At Fernhill Health Partners, the analytics team's on-call analyst handled failed nightly loads [F31].

**Task:** The nightly load needed written guidance for when a load failed [F31].

**Action:** I wrote a runbook for the nightly load [F31].

**Result:** The on-call analyst uses the runbook when a load fails [F31].
=== FILE: outputs/writer/changelog.md ===
GAP: Airflow or Dagster workflow orchestration experience (preferred qualification; the role runs data pipelines that an orchestrator would schedule)
GAP: AWS, GCP or Azure cloud platform experience (preferred qualification; the posting relies on a cloud data warehouse)
GAP: Cloud data warehouse experience (listed responsibility; the fact bank covers PostgreSQL and SQLite only)
GAP: Explicit SQL joins and aggregations (required; the fact bank shows indexes and common table expressions but does not name joins or aggregations, and "strong SQL" is a self-assessment with no supporting fact)
GAP: Retail or point-of-sale data experience (the role ingests nightly sales from 600 stores; the closest fact is warehouse inventory reconciliation [F12])
GAP: Clear written and verbal communication (required; teaching and runbook facts are evidence, but no fact states communication ability, so no such claim was made)
GAP: Methodical debugging of problems (required; the fact bank has no debugging-process fact beyond the runbook [F31] and the on-call shadow rotation [F18])
GAP: Bachelor's degree not yet conferred (required; expected May 2027 [F05], so the letter says expected rather than earned)
=== FILE: outputs/coach/problems/p01.md ===
# p01: Find Duplicate Rows

Topic: Data validation (duplicate detection)

## Statement
Write `find_duplicate_rows(rows, key_fields)`. Each row is a dict of sales or visit records. A row's key is the tuple of its values for `key_fields`. Return the rows whose key already appeared in an earlier row, in input order. The first occurrence of each key is not returned. Do not modify the input.

Signature:

```python
def find_duplicate_rows(rows: list[dict[str, Any]], key_fields: tuple[str, ...]) -> list[dict[str, Any]]:
```

## Examples
- `find_duplicate_rows([{"store_id": 1, "sku": "A"}, {"store_id": 1, "sku": "A"}, {"store_id": 2, "sku": "A"}], ("store_id", "sku"))` returns `[{"store_id": 1, "sku": "A"}]`.
- `find_duplicate_rows([{"sku": "A"}, {"sku": "A"}, {"sku": "A"}], ("sku",))` returns the second and third rows.
- `find_duplicate_rows([], ("sku",))` returns `[]`.

## Constraints
- `rows` is a list of dicts and may be empty.
- `key_fields` is a tuple of strings. An empty tuple raises `ValueError`.
- A row missing a key field raises `KeyError`.
- Key values are hashable (for example strings or ints).
- Fields not listed in `key_fields` are ignored when comparing rows.

## Difficulty
easy
=== FILE: outputs/coach/solutions/p01.py ===
from typing import Any


def find_duplicate_rows(rows: list[dict[str, Any]], key_fields: tuple[str, ...]) -> list[dict[str, Any]]:
    """Return rows whose key already appeared earlier, in input order."""
    if not key_fields:
        raise ValueError("key_fields must not be empty")
    seen: set[tuple[Any, ...]] = set()
    duplicates: list[dict[str, Any]] = []
    for row in rows:
        key = tuple(row[field] for field in key_fields)
        if key in seen:
            duplicates.append(row)
        else:
            seen.add(key)
    return duplicates
=== FILE: outputs/coach/tests/test_p01.py ===
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p01 import find_duplicate_rows

import pytest


def test_empty_rows_returns_empty_list():
    assert find_duplicate_rows([], ("sku",)) == []


def test_no_duplicates_returns_empty_list():
    rows = [{"sku": "A"}, {"sku": "B"}]
    assert find_duplicate_rows(rows, ("sku",)) == []


def test_returns_later_occurrences_in_input_order():
    rows = [{"sku": "A", "n": 1}, {"sku": "B", "n": 2}, {"sku": "A", "n": 3}, {"sku": "A", "n": 4}]
    assert find_duplicate_rows(rows, ("sku",)) == [{"sku": "A", "n": 3}, {"sku": "A", "n": 4}]


def test_fields_outside_key_are_ignored():
    rows = [{"store_id": 1, "sku": "A", "note": "x"}, {"store_id": 1, "sku": "A", "note": "y"}]
    assert find_duplicate_rows(rows, ("store_id", "sku")) == [rows[1]]


def test_empty_key_fields_raises_value_error():
    with pytest.raises(ValueError):
        find_duplicate_rows([{"sku": "A"}], ())


def test_missing_key_field_raises_key_error():
    with pytest.raises(KeyError):
        find_duplicate_rows([{"sku": "A"}], ("store_id",))
=== FILE: outputs/coach/problems/p02.md ===
# p02: Daily Quantity Totals by Store

Topic: Aggregation (grouped totals, as in SQL GROUP BY)

## Statement
Write `total_quantity_by_store_day(rows)`. Each row is a dict with keys `store_id` (str), `sale_date` (ISO date string `YYYY-MM-DD`) and `quantity` (int). Return a dict mapping `(store_id, sale_date)` to the sum of `quantity` for that pair. Negative quantities (returns) are summed like any other value.

Signature:

```python
def total_quantity_by_store_day(rows: list[dict[str, Any]]) -> dict[tuple[str, str], int]:
```

## Examples
- `total_quantity_by_store_day([{"store_id": "S1", "sale_date": "2026-03-01", "quantity": 2}, {"store_id": "S1", "sale_date": "2026-03-01", "quantity": 3}, {"store_id": "S1", "sale_date": "2026-03-02", "quantity": 1}])` returns `{("S1", "2026-03-01"): 5, ("S1", "2026-03-02"): 1}`.
- `total_quantity_by_store_day([])` returns `{}`.

## Constraints
- `rows` may be empty.
- `quantity` must be an `int`. A `bool`, a string or a float raises `TypeError`.
- A row missing any of the three keys raises `KeyError`.
- Negative quantities are allowed and netted into the total.

## Difficulty
easy
=== FILE: outputs/coach/solutions/p02.py ===
from typing import Any


def total_quantity_by_store_day(rows: list[dict[str, Any]]) -> dict[tuple[str, str], int]:
    """Sum quantity for each (store_id, sale_date) pair."""
    totals: dict[tuple[str, str], int] = {}
    for row in rows:
        quantity = row["quantity"]
        if not isinstance(quantity, int) or isinstance(quantity, bool):
            raise TypeError("quantity must be an int")
        key = (row["store_id"], row["sale_date"])
        totals[key] = totals.get(key, 0) + quantity
    return totals
=== FILE: outputs/coach/tests/test_p02.py ===
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p02 import total_quantity_by_store_day

import pytest


def test_empty_rows_returns_empty_dict():
    assert total_quantity_by_store_day([]) == {}


def test_sums_per_store_and_day():
    rows = [
        {"store_id": "S1", "sale_date": "2026-03-01", "quantity": 2},
        {"store_id": "S1", "sale_date": "2026-03-01", "quantity": 3},
        {"store_id": "S1", "sale_date": "2026-03-02", "quantity": 1},
    ]
    assert total_quantity_by_store_day(rows) == {("S1", "2026-03-01"): 5, ("S1", "2026-03-02"): 1}


def test_different_stores_are_kept_separate():
    rows = [
        {"store_id": "S1", "sale_date": "2026-03-01", "quantity": 4},
        {"store_id": "S2", "sale_date": "2026-03-01", "quantity": 7},
    ]
    assert total_quantity_by_store_day(rows) == {("S1", "2026-03-01"): 4, ("S2", "2026-03-01"): 7}


def test_negative_quantities_are_netted():
    rows = [
        {"store_id": "S1", "sale_date": "2026-03-01", "quantity": 5},
        {"store_id": "S1", "sale_date": "2026-03-01", "quantity": -2},
    ]
    assert total_quantity_by_store_day(rows) == {("S1", "2026-03-01"): 3}


def test_bool_quantity_raises_type_error():
    rows = [{"store_id": "S1", "sale_date": "2026-03-01", "quantity": True}]
    with pytest.raises(TypeError):
        total_quantity_by_store_day(rows)


def test_string_quantity_raises_type_error():
    rows = [{"store_id": "S1", "sale_date": "2026-03-01", "quantity": "3"}]
    with pytest.raises(TypeError):
        total_quantity_by_store_day(rows)


def test_missing_key_raises_key_error():
    with pytest.raises(KeyError):
        total_quantity_by_store_day([{"store_id": "S1", "quantity": 1}])
=== FILE: outputs/coach/problems/p03.md ===
# p03: Find Missing Dates in a Nightly Feed

Topic: Dates and data completeness checks

## Statement
Write `find_missing_dates(dates, start, end)`. `dates` is a list of ISO date strings (`YYYY-MM-DD`) that a feed delivered. They may be unsorted, may repeat, and may fall outside the range. `start` and `end` are ISO date strings and the range is inclusive. Return every date in the range that is not in `dates`, in ascending order, as ISO strings.

Signature:

```python
def find_missing_dates(dates: list[str], start: str, end: str) -> list[str]:
```

## Examples
- `find_missing_dates(["2026-03-01", "2026-03-03"], "2026-03-01", "2026-03-04")` returns `["2026-03-02", "2026-03-04"]`.
- `find_missing_dates([], "2026-03-01", "2026-03-03")` returns `["2026-03-01", "2026-03-02", "2026-03-03"]`.
- `find_missing_dates(["2026-03-05"], "2026-03-05", "2026-03-05")` returns `[]`.

## Constraints
- `dates` may be empty. Repeated and out-of-range entries are allowed and ignored.
- `start` and `end` must be valid ISO dates. Any invalid date string raises `ValueError`.
- If `start` is after `end`, raise `ValueError`.
- `start` equal to `end` is a valid one-day range.

## Difficulty
medium
=== FILE: outputs/coach/solutions/p03.py ===
from datetime import date, timedelta


def find_missing_dates(dates: list[str], start: str, end: str) -> list[str]:
    """Return ISO dates in [start, end] that do not appear in dates, ascending."""
    first = date.fromisoformat(start)
    last = date.fromisoformat(end)
    if first > last:
        raise ValueError("start must not be after end")
    present = {date.fromisoformat(d) for d in dates}
    missing: list[str] = []
    current = first
    while current <= last:
        if current not in present:
            missing.append(current.isoformat())
        current += timedelta(days=1)
    return missing
=== FILE: outputs/coach/tests/test_p03.py ===
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p03 import find_missing_dates

import pytest


def test_example_returns_gaps_in_order():
    assert find_missing_dates(["2026-03-01", "2026-03-03"], "2026-03-01", "2026-03-04") == [
        "2026-03-02",
        "2026-03-04",
    ]


def test_empty_dates_returns_full_range():
    assert find_missing_dates([], "2026-03-01", "2026-03-03") == [
        "2026-03-01",
        "2026-03-02",
        "2026-03-03",
    ]


def test_single_day_present_returns_empty():
    assert find_missing_dates(["2026-03-05"], "2026-03-05", "2026-03-05") == []


def test_single_day_missing_returns_that_day():
    assert find_missing_dates([], "2026-03-05", "2026-03-05") == ["2026-03-05"]


def test_duplicates_and_out_of_range_entries_are_ignored():
    dates = ["2026-03-02", "2026-03-02", "2026-02-27", "2026-04-01"]
    assert find_missing_dates(dates, "2026-03-01", "2026-03-03") == ["2026-03-01", "2026-03-03"]


def test_start_after_end_raises_value_error():
    with pytest.raises(ValueError):
        find_missing_dates([], "2026-03-04", "2026-03-01")


def test_invalid_date_string_raises_value_error():
    with pytest.raises(ValueError):
        find_missing_dates(["not-a-date"], "2026-03-01", "2026-03-03")
=== FILE: outputs/coach/problems/p04.md ===
# p04: Latest Status per Pipeline

Topic: Pipeline monitoring (status summaries for internal tools)

## Statement
Write `latest_status_by_pipeline(runs)`. `runs` is a list of `(pipeline_name, status)` tuples in chronological order, oldest first. Return a dict mapping each pipeline name to the status of its last run in the list. Valid statuses are `"success"`, `"failed"` and `"running"`.

Signature:

```python
def latest_status_by_pipeline(runs: list[tuple[str, str]]) -> dict[str, str]:
```

## Examples
- `latest_status_by_pipeline([("load", "failed"), ("export", "success"), ("load", "success")])` returns `{"load": "success", "export": "success"}`.
- `latest_status_by_pipeline([])` returns `{}`.

## Constraints
- `runs` may be empty.
- `pipeline_name` must be a non-empty string. An empty name raises `ValueError`.
- `status` must be one of `"success"`, `"failed"`, `"running"`. Any other value raises `ValueError`.
- Pipelines that never appear are not in the result.

## Difficulty
medium
=== FILE: outputs/coach/solutions/p04.py ===
VALID_STATUSES = frozenset({"success", "failed", "running"})


def latest_status_by_pipeline(runs: list[tuple[str, str]]) -> dict[str, str]:
    """Map each pipeline to the status of its last run in chronological order."""
    latest: dict[str, str] = {}
    for pipeline, status in runs:
        if not pipeline:
            raise ValueError("pipeline name must not be empty")
        if status not in VALID_STATUSES:
            raise ValueError(f"invalid status: {status!r}")
        latest[pipeline] = status
    return latest
=== FILE: outputs/coach/tests/test_p04.py ===
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p04 import latest_status_by_pipeline

import pytest


def test_empty_runs_returns_empty_dict():
    assert latest_status_by_pipeline([]) == {}


def test_last_run_wins_for_one_pipeline():
    assert latest_status_by_pipeline([("load", "failed"), ("load", "success")]) == {"load": "success"}


def test_multiple_pipelines_tracked_independently():
    runs = [("load", "success"), ("export", "failed"), ("load", "running")]
    assert latest_status_by_pipeline(runs) == {"load": "running", "export": "failed"}


def test_invalid_status_raises_value_error():
    with pytest.raises(ValueError):
        latest_status_by_pipeline([("load", "done")])


def test_empty_pipeline_name_raises_value_error():
    with pytest.raises(ValueError):
        latest_status_by_pipeline([("", "success")])
=== FILE: outputs/coach/questions.md ===
# Questions for the interviewer

1. The posting says the nightly pipeline ingests point-of-sale data from 600 stores; how does the team handle late or corrected sales records?
2. The role lists Airflow or Dagster as preferred; which orchestration tool runs the nightly pipelines today, and how are failed runs surfaced?
3. The posting asks engineers to help define data quality checks; which checks exist now, and who decides whether a failing check blocks a load?
4. The posting mentions internal tools that expose pipeline status and data quality metrics; what do those tools show today, and what is still missing?
5. The posting names a cloud data warehouse alongside PostgreSQL; which warehouse does the team use, and how do engineers access it during development?
=== FILE: outputs/coach/cheat_sheet.md ===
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
