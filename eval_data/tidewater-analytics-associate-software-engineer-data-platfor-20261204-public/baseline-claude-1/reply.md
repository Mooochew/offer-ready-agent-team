=== FILE: outputs/writer/resume.md ===
# Jordan Avery

[email] | [phone] | github.com/jordan-avery-dev | Madison, WI

## Education

### Bachelor of Science in Computer Science, Lakeshore State University | Expected May 2027 [F05]
- GPA: 3.6 / 4.0; Dean's List for five semesters [F06][F07]
- Relevant coursework: Database Systems, Data Structures and Algorithms, Software Engineering, Distributed Systems, Operating Systems, Computer Networks [F08]

## Experience

### Software Engineering Intern, Pinecrest Supply Co | May 2026 – August 2026 [F09]
- Built a FastAPI REST endpoint in Python that returns warehouse stock levels, used by three internal dashboards [F10][F11]
- Rewrote a nightly inventory reconciliation job in SQL and Python, cutting its runtime from 40 minutes to 12 minutes [F12][F13]
- Wrote 85 pytest unit tests for the order-import service, raising its line coverage from 52% to 81% [F14][F15]
- Added structured logging to two services and set up a Grafana dashboard for their error rates [F16][F17]
- Took part in code reviews and a weekly on-call shadow rotation with a team of six engineers [F18]

### Teaching Assistant, Data Structures, Lakeshore State University | January 2025 – May 2026 [F19]
- Led two weekly lab sections of about 30 students each on linked lists, trees, graphs and hashing [F20]
- Wrote a Python autograder that runs student submissions against hidden test cases, used by 240 students per semester [F21][F22]
- Held four office hours a week and graded programming assignments in Java and Python [F23][F24]

### Data Engineering Intern, Fernhill Health Partners | May 2025 – August 2025 [F25]
- Wrote Python scripts that load daily appointment exports from 14 clinics into a PostgreSQL reporting database [F26]
- Added validation checks that flag missing and duplicate visit records before each nightly load, catching about 300 bad rows a week [F27][F28]
- Rewrote five slow reporting queries with indexes and common table expressions, cutting the clinic dashboard's load time from 9 seconds to 2 seconds [F29][F30]
- Wrote a runbook for the nightly load that the analytics team's on-call analyst uses when a load fails [F31]

## Projects

### Team project, CampusEats: food truck locator (React, Node.js, PostgreSQL) | Spring 2026 [F32]
- Designed the PostgreSQL schema and wrote the Node.js API for truck locations and menus [F33]
- Deployed the app with Docker on a university-provided Linux VM; about 400 students used it during the semester [F34][F35]

### Distributed Systems course, Raft consensus implementation (Go) | Fall 2025 [F36]
- Implemented leader election and log replication for a five-node Raft cluster [F37]
- Wrote tests that simulate network partitions and node crashes; the tests passed all course test suites [F38][F39]

### Personal project, Personal finance tracker (Python, SQLite, Flask) | 2024 [F40]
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

I am a Computer Science student at Lakeshore State University, expected May 2027, with a GPA of 3.6 out of 4.0 [F05][F06][F07]. I write Python and SQL, and I have used both to load and report on data [F43][F26][F29].

At Fernhill Health Partners, I wrote Python scripts that load daily appointment exports from 14 clinics into a PostgreSQL reporting database [F25][F26]. I added validation checks that flag missing and duplicate visit records before each nightly load, catching about 300 bad rows a week [F27][F28]. I also rewrote five slow reporting queries with indexes and common table expressions, cutting the clinic dashboard's load time from 9 seconds to 2 seconds [F29][F30].

At Pinecrest Supply Co, I rewrote a nightly inventory reconciliation job in SQL and Python, cutting its runtime from 40 minutes to 12 minutes [F09][F12][F13]. I built a REST endpoint in Python with FastAPI that returns warehouse stock levels, used by three internal dashboards [F10][F11]. I also set up a Grafana dashboard for the error rates of two services [F16][F17].

As a Teaching Assistant for Data Structures at Lakeshore State University, I led two weekly lab sections of about 30 students each [F19][F20]. I also wrote a Python autograder used by 240 students per semester [F21][F22]. For a team project, I designed the PostgreSQL schema and wrote the Node.js API for a food truck locator that about 400 students used during the semester [F32][F33][F35].

Sincerely,
Jordan Avery
=== FILE: outputs/writer/outreach.md ===
## LinkedIn note
I write Python and SQL for data loads and reporting, and at Pinecrest Supply Co I cut a nightly inventory reconciliation job from 40 minutes to 12 minutes [F09][F12][F13][F26][F29][F43].

## Follow-up
Hello,

At Pinecrest Supply Co, I built a FastAPI REST endpoint in Python that returns warehouse stock levels, used by three internal dashboards [F09][F10][F11]. I also wrote 85 pytest unit tests for an order-import service, raising its line coverage from 52% to 81% [F14][F15]. At Fernhill Health Partners, I added validation checks that flag missing and duplicate visit records before each nightly load [F25][F27].

Best regards,
Jordan Avery
=== FILE: outputs/writer/star_answers.md ===
## Q1. Tell me about a time you made a slow data job faster.
**Situation:** At Pinecrest Supply Co, a nightly inventory reconciliation job took 40 minutes to run [F09][F13].
**Task:** Bring the job's runtime down [F13].
**Action:** I rewrote the job in SQL and Python [F12].
**Result:** Its runtime dropped from 40 minutes to 12 minutes [F13].

## Q2. Tell me about a time you handled a failed data load.
**Situation:** At Fernhill Health Partners, I wrote Python scripts that load daily appointment exports from 14 clinics into a PostgreSQL reporting database [F25][F26].
**Task:** Give the analytics team a procedure for recovering when the nightly load fails [F31].
**Action:** I wrote a runbook for the nightly load [F31].
**Result:** The analytics team's on-call analyst uses the runbook when a load fails [F31].

## Q3. Describe how you tested code that others depend on.
**Situation:** At Pinecrest Supply Co, the order-import service had line coverage of 52% [F09][F15].
**Task:** Raise the order-import service's test coverage [F14][F15].
**Action:** I wrote 85 pytest unit tests for the service [F14].
**Result:** Its line coverage rose from 52% to 81% [F15].

## Q4. Describe a time you taught or mentored others.
**Situation:** As a Teaching Assistant for Data Structures at Lakeshore State University, I led two weekly lab sections of about 30 students each [F19][F20].
**Task:** Support students on linked lists, trees, graphs and hashing [F20].
**Action:** I held four office hours a week and graded programming assignments in Java and Python [F23][F24].
**Result:** I also wrote a Python autograder used by 240 students per semester [F21][F22].

## Q5. Tell me about a data quality problem you prevented.
**Situation:** At Fernhill Health Partners, daily appointment exports from 14 clinics could contain missing and duplicate visit records [F25][F26][F27].
**Task:** Catch bad visit records before each nightly load [F27].
**Action:** I added validation checks that flag missing and duplicate visit records before each nightly load [F27].
**Result:** The checks caught about 300 bad rows a week [F28].
=== FILE: outputs/writer/changelog.md ===
GAP: Workflow orchestration experience with Airflow or Dagster (preferred qualification; the posting ties orchestration to pipeline work)
GAP: Cloud platform experience with AWS, GCP or Azure (preferred qualification)
GAP: Cloud data warehouse experience (a responsibility names one; the fact bank shows only PostgreSQL and SQLite)
GAP: SQL joins and aggregations (explicit requirement; the fact bank shows indexes and common table expressions but no join or aggregation work)
GAP: Clear written and verbal communication stated directly (requirement; the fact bank shows teaching, a runbook and code reviews but no direct statement about communication)
GAP: Methodical debugging and root-cause fixes (requirement; the fact bank shows a runbook and validation checks but no root-cause investigation)
GAP: Pipeline-specific tests (responsibility; the tests in the fact bank cover an order-import service, an autograder and a Raft implementation, not pipeline code)
GAP: Stated interest in Tidewater Analytics or this role (no fact supplies a motivation sentence, so the cover letter and follow-up contain none)
GAP: Retail sales or demand-forecasting experience (the posting's data comes from retail point-of-sale systems; the fact bank shows health-clinic and inventory work)
=== FILE: outputs/coach/problems/p01.md ===
# p01: Flag invalid visit rows

Topic: Data validation

## Statement

Write `find_invalid_rows(rows: list[dict[str, str | None]]) -> list[int]`.

Each element of `rows` is one visit record. A row is invalid when:
- its `"visit_id"` key is missing, its value is `None`, or its value is empty after stripping whitespace; or
- its stripped `"visit_id"` already appeared in an earlier valid row. The first occurrence stays valid.

Return the 0-based indexes of the invalid rows in ascending order.

## Examples

```python
find_invalid_rows([]) == []
find_invalid_rows([{"visit_id": "A1"}, {"visit_id": " A1 "}, {"visit_id": None}]) == [1, 2]
find_invalid_rows([{"visit_id": "B2"}, {}, {"visit_id": "  "}]) == [1, 2]
```

## Constraints
- `0 <= len(rows) <= 100000`.
- Each row is a dict. The `"visit_id"` key may be absent.
- A `"visit_id"` value must be `str` or `None`. Any other type raises `TypeError`.
- Use `str.strip()` for whitespace. Comparison is case-sensitive.
- Requires Python 3.10 or later. Standard library only.

## Difficulty
easy
=== FILE: outputs/coach/solutions/p01.py ===
def find_invalid_rows(rows: list[dict[str, str | None]]) -> list[int]:
    """Return ascending 0-based indexes of invalid visit rows."""
    seen: set[str] = set()
    invalid: list[int] = []
    for index, row in enumerate(rows):
        value = row.get("visit_id")
        if value is not None and not isinstance(value, str):
            raise TypeError(f"visit_id at row {index} must be str or None")
        if value is None:
            invalid.append(index)
            continue
        cleaned = value.strip()
        if not cleaned or cleaned in seen:
            invalid.append(index)
        else:
            seen.add(cleaned)
    return invalid
=== FILE: outputs/coach/tests/test_p01.py ===
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p01 import find_invalid_rows

import pytest


def test_empty_input_returns_empty_list():
    assert find_invalid_rows([]) == []


def test_clean_rows_are_valid():
    rows = [{"visit_id": "A1"}, {"visit_id": "B2"}]
    assert find_invalid_rows(rows) == []


def test_missing_none_and_blank_ids_are_flagged():
    rows = [{"visit_id": None}, {}, {"visit_id": "   "}, {"visit_id": "C3"}]
    assert find_invalid_rows(rows) == [0, 1, 2]


def test_duplicates_flag_later_occurrences_only():
    rows = [{"visit_id": "A1"}, {"visit_id": " A1 "}, {"visit_id": "A1"}, {"visit_id": "B2"}]
    assert find_invalid_rows(rows) == [1, 2]


def test_comparison_is_case_sensitive():
    rows = [{"visit_id": "a1"}, {"visit_id": "A1"}]
    assert find_invalid_rows(rows) == []


def test_non_string_value_raises_type_error():
    with pytest.raises(TypeError):
        find_invalid_rows([{"visit_id": 7}])
=== FILE: outputs/coach/problems/p02.md ===
# p02: Total sales per store

Topic: Grouped aggregation (SQL GROUP BY in Python)

## Statement

Write `total_sales_by_store(sales: list[tuple[str, int]]) -> dict[str, int]`.

Each tuple is `(store_id, amount_cents)`. Return a dict mapping each `store_id` to the sum of its amounts. The keys must be in ascending order.

## Examples

```python
total_sales_by_store([]) == {}
total_sales_by_store([("S2", 500), ("S1", 250), ("S2", 125)]) == {"S1": 250, "S2": 625}
```

## Constraints
- `0 <= len(sales) <= 1000000`.
- `store_id` must be a non-empty string. Otherwise raise `ValueError`.
- `amount_cents` must be an `int` that is `>= 0`. Bools and negative values raise `ValueError`.
- Use integer arithmetic only, with no floats.
- Standard library only.

## Difficulty
easy
=== FILE: outputs/coach/solutions/p02.py ===
def total_sales_by_store(sales: list[tuple[str, int]]) -> dict[str, int]:
    """Sum amount_cents per store_id and return the totals with keys in ascending order."""
    totals: dict[str, int] = {}
    for store_id, cents in sales:
        if not store_id or not isinstance(store_id, str):
            raise ValueError("store_id must be a non-empty string")
        if not isinstance(cents, int) or isinstance(cents, bool) or cents < 0:
            raise ValueError(f"invalid amount for store {store_id!r}: {cents!r}")
        totals[store_id] = totals.get(store_id, 0) + cents
    return dict(sorted(totals.items()))
=== FILE: outputs/coach/tests/test_p02.py ===
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p02 import total_sales_by_store

import pytest


def test_empty_input_returns_empty_dict():
    assert total_sales_by_store([]) == {}


def test_amounts_are_summed_per_store():
    sales = [("S2", 500), ("S1", 250), ("S2", 125)]
    assert total_sales_by_store(sales) == {"S1": 250, "S2": 625}


def test_keys_are_in_ascending_order():
    result = total_sales_by_store([("S3", 1), ("S1", 2), ("S2", 3)])
    assert list(result) == ["S1", "S2", "S3"]


def test_zero_amounts_are_allowed():
    assert total_sales_by_store([("S1", 0)]) == {"S1": 0}


def test_negative_amount_raises_value_error():
    with pytest.raises(ValueError):
        total_sales_by_store([("S1", -5)])


def test_empty_store_id_raises_value_error():
    with pytest.raises(ValueError):
        total_sales_by_store([("", 10)])


def test_bool_amount_raises_value_error():
    with pytest.raises(ValueError):
        total_sales_by_store([("S1", True)])
=== FILE: outputs/coach/problems/p03.md ===
# p03: Keep the latest record per key

Topic: Deduplication with ordering rules

## Statement

Write `keep_latest(records: list[tuple[str, int, int]]) -> list[tuple[str, int, int]]`.

Each record is `(key, updated_at, value)`, where `updated_at` is epoch seconds. For each key, keep the record with the largest `updated_at`. On a tie, keep the record that appears later in the input. Return the kept records sorted by `key` in ascending order.

## Examples

```python
keep_latest([]) == []
keep_latest([("b", 5, 1), ("a", 3, 9), ("b", 7, 2)]) == [("a", 3, 9), ("b", 7, 2)]
keep_latest([("a", 4, 1), ("a", 4, 2)]) == [("a", 4, 2)]
```

## Constraints
- `0 <= len(records) <= 500000`.
- `key` must be a non-empty string. Otherwise raise `ValueError`.
- `updated_at` must be an `int` that is `>= 0`. Otherwise raise `ValueError`. Validate every record, including ones that are later superseded.
- `value` is any `int`.
- Standard library only.

## Difficulty
medium
=== FILE: outputs/coach/solutions/p03.py ===
def keep_latest(records: list[tuple[str, int, int]]) -> list[tuple[str, int, int]]:
    """Keep the newest record per key; on ties the later input record wins."""
    latest: dict[str, tuple[str, int, int]] = {}
    for record in records:
        key, updated_at, _value = record
        if not key or not isinstance(key, str):
            raise ValueError("key must be a non-empty string")
        if not isinstance(updated_at, int) or updated_at < 0:
            raise ValueError("updated_at must be a non-negative int")
        current = latest.get(key)
        if current is None or updated_at >= current[1]:
            latest[key] = record
    return [latest[key] for key in sorted(latest)]
=== FILE: outputs/coach/tests/test_p03.py ===
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p03 import keep_latest

import pytest


def test_empty_input_returns_empty_list():
    assert keep_latest([]) == []


def test_newest_record_wins_regardless_of_order():
    records = [("b", 5, 1), ("a", 3, 9), ("b", 7, 2)]
    assert keep_latest(records) == [("a", 3, 9), ("b", 7, 2)]


def test_tie_keeps_later_input_record():
    assert keep_latest([("a", 4, 1), ("a", 4, 2)]) == [("a", 4, 2)]


def test_output_is_sorted_by_key():
    records = [("c", 1, 0), ("a", 1, 0), ("b", 1, 0)]
    assert [r[0] for r in keep_latest(records)] == ["a", "b", "c"]


def test_empty_key_raises_value_error():
    with pytest.raises(ValueError):
        keep_latest([("", 1, 0)])


def test_negative_timestamp_raises_even_if_superseded():
    with pytest.raises(ValueError):
        keep_latest([("a", -1, 0), ("a", 5, 1)])
=== FILE: outputs/coach/problems/p04.md ===
# p04: Inner join on a key

Topic: Joins and lookup performance

## Statement

Write `inner_join(left: list[dict[str, object]], right: list[dict[str, object]], key: str) -> list[dict[str, object]]`.

For each left row, in order, output one merged row for every right row, in order, whose `key` value equals the left row's `key` value. The merged row is `{**left_row, **right_row}`, so the key column appears once.

Rules:
- A row that lacks `key`, or whose `key` is `None`, never matches and is skipped.
- If a joined pair shares any non-key column name, raise `ValueError`.
- Duplicate keys on the right produce every combination (many-to-many).

## Examples

```python
inner_join(
    [{"id": 1, "name": "Ann"}, {"id": 2, "name": "Ben"}],
    [{"id": 1, "clinic": "North"}, {"id": 1, "clinic": "South"}],
    "id",
) == [
    {"id": 1, "name": "Ann", "clinic": "North"},
    {"id": 1, "name": "Ann", "clinic": "South"},
]
inner_join([{"id": 1, "v": 1}], [{"id": 1, "v": 2}], "id")  # raises ValueError
```

## Constraints
- `0 <= len(left), len(right) <= 100000`.
- Key values must be hashable.
- Build a dict index on `right` so the run time is roughly `O(n + m + output)`, not a nested loop.
- Do not mutate the inputs.
- Standard library only.

## Difficulty
medium
=== FILE: outputs/coach/solutions/p04.py ===
def inner_join(
    left: list[dict[str, object]],
    right: list[dict[str, object]],
    key: str,
) -> list[dict[str, object]]:
    """Hash-join left and right on key, preserving left then right order."""
    index: dict[object, list[dict[str, object]]] = {}
    for rrow in right:
        value = rrow.get(key)
        if value is not None:
            index.setdefault(value, []).append(rrow)

    result: list[dict[str, object]] = []
    for lrow in left:
        value = lrow.get(key)
        if value is None:
            continue
        for rrow in index.get(value, []):
            collisions = (set(lrow) & set(rrow)) - {key}
            if collisions:
                raise ValueError(f"column collision on {sorted(collisions)}")
            result.append({**lrow, **rrow})
    return result
=== FILE: outputs/coach/tests/test_p04.py ===
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p04 import inner_join

import pytest


def test_empty_left_returns_empty_list():
    assert inner_join([], [{"id": 1, "b": 2}], "id") == []


def test_one_to_one_join_merges_rows():
    left = [{"id": 1, "a": "x"}]
    right = [{"id": 1, "b": "p"}]
    assert inner_join(left, right, "id") == [{"id": 1, "a": "x", "b": "p"}]


def test_many_to_many_yields_all_pairs_in_order():
    left = [{"id": 1, "a": "x"}, {"id": 2, "a": "y"}]
    right = [{"id": 1, "b": "p"}, {"id": 1, "b": "q"}, {"id": 2, "b": "r"}]
    assert inner_join(left, right, "id") == [
        {"id": 1, "a": "x", "b": "p"},
        {"id": 1, "a": "x", "b": "q"},
        {"id": 2, "a": "y", "b": "r"},
    ]


def test_rows_with_missing_or_none_key_are_skipped():
    left = [{"a": 1}, {"id": None, "a": 2}, {"id": 3, "a": 3}]
    right = [{"id": 3, "b": 4}, {"b": 5}]
    assert inner_join(left, right, "id") == [{"id": 3, "a": 3, "b": 4}]


def test_no_matches_returns_empty_list():
    assert inner_join([{"id": 1, "a": 1}], [{"id": 2, "b": 2}], "id") == []


def test_shared_non_key_column_raises_value_error():
    with pytest.raises(ValueError):
        inner_join([{"id": 1, "v": 1}], [{"id": 1, "v": 2}], "id")
=== FILE: outputs/coach/questions.md ===
1. Your posting says the platform ingests point-of-sale data from 600 stores every night. Which stages of that nightly run fail most often, and how does the team find out a run has failed? (Posting: nightly ingestion and "investigate failed pipeline runs")
2. The posting lists Airflow or Dagster as preferred. How does the team schedule, retry and monitor pipeline runs today? (Posting: preferred qualification on workflow orchestration)
3. The role includes helping define data quality checks. Which checks run today, and who decides whether a failing check blocks a load? (Posting: "help define data quality checks")
4. The posting mentions a cloud data warehouse alongside PostgreSQL. Which warehouse does the team use, and how are its schemas and queries kept performant? (Posting: "PostgreSQL and our cloud data warehouse")
5. The role includes internal tools that expose pipeline status and data quality metrics. Who uses those tools day to day, and what does a typical week of building them look like? (Posting: "small web services that expose pipeline status")
=== FILE: outputs/coach/cheat_sheet.md ===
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
