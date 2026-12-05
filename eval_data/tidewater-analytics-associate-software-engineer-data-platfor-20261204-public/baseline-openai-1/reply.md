=== FILE: outputs/writer/resume.md ===
# Jordan Avery

[email] | [phone] | github.com/jordan-avery-dev | Madison, WI

## Education

### B.S. in Computer Science, Lakeshore State University | expected May 2027 [F05]
- GPA: 3.6 / 4.0; Dean's List for five semesters [F06][F07]
- Relevant coursework: Data Structures and Algorithms, Operating Systems, Database Systems, Computer Networks, Software Engineering, Distributed Systems [F08]

## Experience

### Software Engineering Intern, Pinecrest Supply Co. (Madison, WI) | May 2026 – August 2026 [F09]
- Rewrote a nightly inventory reconciliation job in SQL and Python, reducing runtime from 40 minutes to 12 minutes [F12][F13]
- Wrote 85 pytest unit tests for the order-import service, raising line coverage from 52% to 81% [F14][F15]
- Built a Python FastAPI REST endpoint returning warehouse stock levels for three internal dashboards [F10][F11]
- Added structured logging to two services and set up a Grafana dashboard for their error rates [F16][F17]
- Participated in code reviews and a weekly on-call shadow rotation with a team of six engineers [F18]

### Teaching Assistant, Data Structures, Lakeshore State University | January 2025 – May 2026 [F19]
- Led two weekly lab sections of about 30 students each on linked lists, trees, graphs and hashing [F20]
- Wrote a Python autograder that tests student submissions against hidden test cases; it was used by 240 students per semester [F21][F22]
- Held four office hours a week and graded programming assignments in Java and Python [F23][F24]

### Data Engineering Intern, Fernhill Health Partners (Milwaukee, WI) | May 2025 – August 2025 [F25]
- Wrote Python scripts to load daily appointment exports from 14 clinics into a PostgreSQL reporting database [F26]
- Added pre-load checks for missing and duplicate visit records, catching about 300 bad rows a week [F27][F28]
- Rewrote five reporting queries with indexes and common table expressions, reducing clinic dashboard load time from 9 seconds to 2 seconds [F29][F30]
- Wrote a nightly-load runbook used by the analytics team's on-call analyst when a load fails [F31]

## Projects

### CampusEats: food truck locator | Spring 2026 [F32]
- Designed the PostgreSQL schema and wrote the Node.js API for truck locations and menus [F33]
- Deployed the app with Docker on a university-provided Linux VM; about 400 students used it during the semester [F34][F35]

### Raft consensus implementation | Fall 2025 [F36]
- Implemented leader election and log replication for a five-node Raft cluster [F37]
- Wrote tests simulating network partitions and node crashes; the tests passed all course test suites [F38][F39]

### Personal finance tracker | 2024 [F40]
- Built a Flask app in Python that imports bank CSV exports and categorizes spending with simple rules [F41]
- Added monthly spending charts with Chart.js [F42]

## Skills

- **Languages:** Python, Java, Go, JavaScript, SQL [F43]
- **Frameworks and tools:** FastAPI, Flask, React, Node.js, pytest, Git, Docker, Linux, PostgreSQL, SQLite, Grafana [F44]
- **Practices:** unit testing, code review, REST API design, CI with GitHub Actions [F45]

## Activities

- Member of Lakeshore State ACM chapter; organized a 24-hour hackathon with 120 participants in 2025 [F46]
- Volunteer tutor at the Madison Public Library coding club for high school students, 2024 – present [F47]

=== FILE: outputs/writer/cover_letter.md ===
Dear Hiring Team,

I am applying for the Associate Software Engineer, Data Platform role. My experience includes building Python data loads into PostgreSQL and adding checks that caught about 300 bad rows a week [F26][F27][F28].

At Pinecrest Supply Co., I rewrote a nightly SQL and Python reconciliation job, reducing runtime from 40 minutes to 12 minutes [F12][F13]. I also wrote 85 pytest tests for an order-import service, raising line coverage from 52% to 81% [F14][F15].

I have also improved reporting query performance by rewriting five queries with indexes and common table expressions, reducing dashboard load time from 9 seconds to 2 seconds [F29][F30]. For pipeline support, I wrote a nightly-load runbook used by the analytics team's on-call analyst when a load fails [F31].

Sincerely,  
Jordan Avery

=== FILE: outputs/writer/outreach.md ===
## LinkedIn note

I wrote Python scripts to load daily exports from 14 clinics into PostgreSQL and added checks that caught about 300 bad rows a week [F26][F27][F28]. I’m interested in applying that experience to data pipelines as an Associate Software Engineer at Tidewater Analytics [F26][F27].

## Follow-up

Hello,

I rewrote five reporting queries with indexes and common table expressions, reducing dashboard load time from 9 seconds to 2 seconds [F29][F30]. I also wrote a runbook for a nightly load that the analytics team's on-call analyst uses when a load fails [F31].

Best,  
Jordan Avery

=== FILE: outputs/writer/star_answers.md ===
## Q1. Tell me about a time you improved a data pipeline or job.

**Situation:** At Pinecrest Supply Co., a nightly inventory reconciliation job was written in SQL and Python [F09][F12].  
**Task:** The job's runtime was 40 minutes before it was rewritten [F13].  
**Action:** I rewrote the nightly inventory reconciliation job in SQL and Python [F12].  
**Result:** Its runtime went from 40 minutes to 12 minutes [F13].

## Q2. Tell me about a time you found and addressed data quality problems.

**Situation:** At Fernhill Health Partners, daily appointment exports from 14 clinics were loaded into a PostgreSQL reporting database [F25][F26].  
**Task:** Missing and duplicate visit records were flagged before each nightly load [F27].  
**Action:** I added validation checks for missing and duplicate visit records [F27].  
**Result:** The checks caught about 300 bad rows a week [F28].

## Q3. How have you improved SQL query performance?

**Situation:** At Fernhill Health Partners, the clinic dashboard had a 9-second load time [F25][F30].  
**Task:** I rewrote five slow reporting queries [F29].  
**Action:** I used indexes and common table expressions in the rewritten queries [F29].  
**Result:** The clinic dashboard's load time went from 9 seconds to 2 seconds [F30].

## Q4. How do you approach testing?

**Situation:** At Pinecrest Supply Co., the order-import service had 52% line coverage [F09][F15].  
**Task:** I wrote unit tests for the order-import service [F14].  
**Action:** I wrote 85 pytest unit tests [F14].  
**Result:** Line coverage rose from 52% to 81% [F15].

## Q5. Tell me about a time you communicated technical information or supported others.

**Situation:** As a Data Structures teaching assistant, I led two weekly lab sections of about 30 students each [F19][F20].  
**Task:** I held four office hours a week and graded programming assignments in Java and Python [F23][F24].  
**Action:** I wrote a Python autograder that ran student submissions against hidden test cases [F21].  
**Result:** The autograder was used by 240 students per semester [F22].

=== FILE: outputs/writer/changelog.md ===
GAP: Experience with workflow orchestration tools such as Airflow or Dagster (no orchestration tools are listed in the fact bank).
GAP: Experience with a cloud platform such as AWS, GCP or Azure (no cloud platform is listed in the fact bank).
GAP: Experience with a cloud data warehouse (no cloud data warehouse is listed in the fact bank).
GAP: Experience ingesting retail point-of-sale data or working with data at the posting's scale of 600 stores (the fact bank describes clinic appointment exports and warehouse inventory, not retail POS data or that scale).
GAP: Bachelor's degree completed (the degree is expected May 2027, so completion is not established in the fact bank).

=== FILE: outputs/coach/problems/p01.md ===
# p01: Aggregate sales by store and SKU

Topic: Data pipeline aggregation

## Statement

Implement `aggregate_sales(rows: list[tuple[str, str, int, float]]) -> dict[tuple[str, str], tuple[int, float]]`.

Each row contains a store ID, SKU, unit count, and unit price. Aggregate rows by `(store_id, sku)`, returning each group's total units and total revenue.

## Examples

```python
aggregate_sales([
    ("s1", "tea", 2, 3.5),
    ("s1", "tea", 1, 3.5),
    ("s2", "tea", 4, 2.0),
])
# {("s1", "tea"): (3, 10.5), ("s2", "tea"): (4, 8.0)}
```

## Constraints

- `rows` contains 0 to 100,000 rows.
- Each row must have exactly four fields: non-empty string store ID, non-empty string SKU, non-negative integer units, and a finite non-negative integer or float unit price.
- Boolean values are not accepted as integers or prices.
- Raise `ValueError` on any invalid row; do not return a partial result.
- Empty input returns an empty dictionary.
- Repeated `(store_id, sku)` pairs are aggregated; output ordering is unspecified.

## Difficulty

easy

=== FILE: outputs/coach/solutions/p01.py ===
from math import isfinite
from typing import TypeAlias

SalesRow: TypeAlias = tuple[str, str, int, float]


def aggregate_sales(rows: list[SalesRow]) -> dict[tuple[str, str], tuple[int, float]]:
    """Aggregate units and revenue for each store and SKU."""
    totals: dict[tuple[str, str], tuple[int, float]] = {}

    for row in rows:
        if not isinstance(row, tuple) or len(row) != 4:
            raise ValueError("each row must contain four fields")

        store_id, sku, units, unit_price = row
        if not isinstance(store_id, str) or not store_id:
            raise ValueError("store ID must be a non-empty string")
        if not isinstance(sku, str) or not sku:
            raise ValueError("SKU must be a non-empty string")
        if type(units) is not int or units < 0:
            raise ValueError("units must be a non-negative integer")
        if isinstance(unit_price, bool) or not isinstance(unit_price, (int, float)):
            raise ValueError("unit price must be a number")
        if not isfinite(unit_price) or unit_price < 0:
            raise ValueError("unit price must be finite and non-negative")

        key = (store_id, sku)
        old_units, old_revenue = totals.get(key, (0, 0.0))
        totals[key] = (old_units + units, old_revenue + units * unit_price)

    return totals

=== FILE: outputs/coach/tests/test_p01.py ===
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p01 import aggregate_sales

import pytest


def test_aggregates_rows_for_each_store_and_sku():
    result = aggregate_sales([
        ("s1", "tea", 2, 3.5),
        ("s1", "tea", 1, 3.5),
        ("s2", "tea", 4, 2.0),
    ])
    assert result == {("s1", "tea"): (3, 10.5), ("s2", "tea"): (4, 8.0)}


def test_empty_input_returns_empty_dict():
    assert aggregate_sales([]) == {}


def test_zero_units_produce_zero_revenue():
    assert aggregate_sales([("s1", "tea", 0, 3.5)]) == {("s1", "tea"): (0, 0.0)}


@pytest.mark.parametrize("row", [
    ("", "tea", 1, 2.0),
    ("s1", "", 1, 2.0),
    ("s1", "tea", -1, 2.0),
    ("s1", "tea", True, 2.0),
    ("s1", "tea", 1, float("inf")),
    ("s1", "tea", 1, -1.0),
    ("s1", "tea", 1),
])
def test_invalid_rows_raise_value_error(row):
    with pytest.raises(ValueError):
        aggregate_sales([row])

=== FILE: outputs/coach/problems/p02.md ===
# p02: Identify invalid and duplicate sales rows

Topic: Data quality validation

## Statement

Implement `invalid_sales_row_indices(rows: list[tuple[str, str, int]]) -> list[int]`.

Each row contains a store ID, SKU, and unit count. Return the zero-based indices of invalid rows. A row is invalid if it does not contain exactly three fields, has an empty or non-string store ID or SKU, has a negative or non-integer unit count, or duplicates a prior valid `(store_id, sku)` pair.

## Examples

```python
invalid_sales_row_indices([
    ("s1", "tea", 2),
    ("s1", "tea", 3),
    ("s2", "rice", 0),
])
# [1]
```

## Constraints

- `rows` contains 0 to 100,000 rows.
- Valid rows have exactly three fields: non-empty string store ID, non-empty string SKU, and non-negative integer units.
- Boolean values are not accepted as integers.
- A duplicate is invalid only when an earlier row with the same key was valid; invalid rows do not reserve their keys.
- Each invalid row index appears once, in input order.
- Empty input returns an empty list.

## Difficulty

easy

=== FILE: outputs/coach/solutions/p02.py ===
from typing import TypeAlias

SalesValidationRow: TypeAlias = tuple[str, str, int]


def invalid_sales_row_indices(rows: list[SalesValidationRow]) -> list[int]:
    """Return indices of malformed, invalid, or duplicate sales rows."""
    invalid: list[int] = []
    seen: set[tuple[str, str]] = set()

    for index, row in enumerate(rows):
        if not isinstance(row, tuple) or len(row) != 3:
            invalid.append(index)
            continue

        store_id, sku, units = row
        if (
            not isinstance(store_id, str)
            or not store_id
            or not isinstance(sku, str)
            or not sku
            or type(units) is not int
            or units < 0
        ):
            invalid.append(index)
            continue

        key = (store_id, sku)
        if key in seen:
            invalid.append(index)
        else:
            seen.add(key)

    return invalid

=== FILE: outputs/coach/tests/test_p02.py ===
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p02 import invalid_sales_row_indices

import pytest


def test_valid_unique_rows_have_no_invalid_indices():
    assert invalid_sales_row_indices([("s1", "tea", 2), ("s2", "rice", 0)]) == []


def test_duplicate_key_marks_later_valid_row():
    assert invalid_sales_row_indices([("s1", "tea", 2), ("s1", "tea", 3)]) == [1]


def test_invalid_row_does_not_reserve_duplicate_key():
    rows = [("s1", "tea", -1), ("s1", "tea", 3)]
    assert invalid_sales_row_indices(rows) == [0]


def test_empty_input_returns_empty_list():
    assert invalid_sales_row_indices([]) == []


@pytest.mark.parametrize("row", [
    ("", "tea", 1),
    ("s1", "", 1),
    ("s1", "tea", -1),
    ("s1", "tea", True),
    ("s1", "tea"),
])
def test_malformed_or_invalid_rows_are_reported(row):
    assert invalid_sales_row_indices([row]) == [0]

=== FILE: outputs/coach/problems/p03.md ===
# p03: Deduplicate pipeline events

Topic: Pipeline idempotency and duplicate handling

## Statement

Implement `deduplicate_events(events: list[tuple[str, int]]) -> list[tuple[str, int]]`.

Each event is `(event_id, timestamp)`. Keep the event with the greatest timestamp for each ID, then return the retained events sorted by timestamp and event ID.

## Examples

```python
deduplicate_events([("a", 3), ("b", 2), ("a", 5)])
# [("b", 2), ("a", 5)]
```

## Constraints

- `events` contains 0 to 100,000 events.
- Each event must be a two-field tuple with a non-empty string ID and a non-negative integer timestamp.
- Boolean values are not accepted as timestamps.
- Raise `ValueError` on any invalid event; do not return a partial result.
- Empty input returns an empty list.
- For repeated IDs, retain the event with the greatest timestamp; if timestamps tie, the first occurrence is retained.
- Sort output by ascending timestamp, then ascending event ID.

## Difficulty

medium

=== FILE: outputs/coach/solutions/p03.py ===
from typing import TypeAlias

Event: TypeAlias = tuple[str, int]


def deduplicate_events(events: list[Event]) -> list[Event]:
    """Keep the latest event per ID and sort the retained events."""
    latest: dict[str, int] = {}

    for event in events:
        if not isinstance(event, tuple) or len(event) != 2:
            raise ValueError("each event must contain an ID and timestamp")

        event_id, timestamp = event
        if not isinstance(event_id, str) or not event_id:
            raise ValueError("event ID must be a non-empty string")
        if type(timestamp) is not int or timestamp < 0:
            raise ValueError("timestamp must be a non-negative integer")

        if event_id not in latest or timestamp > latest[event_id]:
            latest[event_id] = timestamp

    return sorted(
        ((event_id, timestamp) for event_id, timestamp in latest.items()),
        key=lambda event: (event[1], event[0]),
    )

=== FILE: outputs/coach/tests/test_p03.py ===
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p03 import deduplicate_events

import pytest


def test_keeps_latest_event_and_sorts_results():
    assert deduplicate_events([("a", 3), ("b", 2), ("a", 5)]) == [("b", 2), ("a", 5)]


def test_equal_timestamps_sort_by_event_id():
    assert deduplicate_events([("z", 4), ("a", 4)]) == [("a", 4), ("z", 4)]


def test_tied_duplicate_timestamp_keeps_one_event():
    assert deduplicate_events([("a", 4), ("a", 4)]) == [("a", 4)]


def test_empty_input_returns_empty_list():
    assert deduplicate_events([]) == []


@pytest.mark.parametrize("event", [
    ("", 1),
    ("a", -1),
    ("a", True),
    ("a",),
])
def test_invalid_events_raise_value_error(event):
    with pytest.raises(ValueError):
        deduplicate_events([event])

=== FILE: outputs/coach/problems/p04.md ===
# p04: Summarize pipeline data quality

Topic: Pipeline status and data quality metrics

## Statement

Implement `quality_metrics(loaded: int, rejected: int) -> dict[str, int | float]`.

Return the number of loaded and rejected records and the rejection rate as a fraction of all records. For example, a rejection rate of 0.25 means 25 percent.

## Examples

```python
quality_metrics(75, 25)
# {"loaded": 75, "rejected": 25, "rejection_rate": 0.25}
```

## Constraints

- `loaded` and `rejected` must be non-negative integers; booleans are invalid.
- Raise `ValueError` if either input is invalid.
- If both counts are zero, rejection rate is 0.0.
- If total records are greater than zero, rejection rate is `rejected / (loaded + rejected)`.
- Counts are not otherwise bounded.

## Difficulty

easy

=== FILE: outputs/coach/solutions/p04.py ===
def quality_metrics(loaded: int, rejected: int) -> dict[str, int | float]:
    """Return loaded/rejected counts and the fraction of records rejected."""
    if type(loaded) is not int or loaded < 0:
        raise ValueError("loaded must be a non-negative integer")
    if type(rejected) is not int or rejected < 0:
        raise ValueError("rejected must be a non-negative integer")

    total = loaded + rejected
    rejection_rate = rejected / total if total else 0.0
    return {
        "loaded": loaded,
        "rejected": rejected,
        "rejection_rate": rejection_rate,
    }

=== FILE: outputs/coach/tests/test_p04.py ===
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p04 import quality_metrics

import pytest


def test_calculates_rejection_fraction():
    assert quality_metrics(75, 25) == {
        "loaded": 75,
        "rejected": 25,
        "rejection_rate": 0.25,
    }


def test_zero_records_have_zero_rejection_rate():
    assert quality_metrics(0, 0) == {
        "loaded": 0,
        "rejected": 0,
        "rejection_rate": 0.0,
    }


def test_all_rejected_has_rate_one():
    assert quality_metrics(0, 8)["rejection_rate"] == 1.0


@pytest.mark.parametrize("loaded,rejected", [
    (-1, 0),
    (0, -1),
    (True, 0),
    (0, False),
    (1.5, 2),
])
def test_invalid_counts_raise_value_error(loaded, rejected):
    with pytest.raises(ValueError):
        quality_metrics(loaded, rejected)

=== FILE: outputs/coach/questions.md ===
1. How does the team orchestrate the nightly ingestion pipelines, and what would an associate engineer own in that workflow?
2. What data quality checks are most important for the point-of-sale data, and how does the team respond when a check fails?
3. Which PostgreSQL and cloud data warehouse query or schema improvements would make the biggest difference for planners?
4. What internal tools or web services does the team use to expose pipeline status and data quality metrics?
5. How does the team document pipeline systems and share knowledge during incident investigation and onboarding?

=== FILE: outputs/coach/cheat_sheet.md ===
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

