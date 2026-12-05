=== FILE: outputs/writer/resume.md ===
# Jordan Avery

[email] | [phone] | github.com/jordan-avery-dev | Madison, WI

## Education

### B.S. in Computer Science, Lakeshore State University | expected May 2027 [F05]
- GPA: 3.6 / 4.0; Dean's List for five semesters [F06][F07]
- Relevant coursework: Data Structures and Algorithms, Operating Systems, Database Systems, Computer Networks, Software Engineering, Distributed Systems [F08]

## Experience

### Software Engineering Intern, Pinecrest Supply Co. | May 2026 – August 2026 [F09]
- Built a Python FastAPI REST endpoint for warehouse stock levels, used by three internal dashboards [F10][F11]
- Rewrote the nightly inventory reconciliation job in SQL and Python, reducing runtime from 40 minutes to 12 minutes [F12][F13]
- Added 85 pytest unit tests for the order-import service, raising line coverage from 52% to 81% [F14][F15]
- Added structured logging to two services and set up a Grafana dashboard for their error rates [F16][F17]
- Participated in code reviews and a weekly on-call shadow rotation with a team of six engineers [F18]

### Teaching Assistant, Data Structures, Lakeshore State University | January 2025 – May 2026 [F19]
- Led two weekly lab sections of about 30 students each on linked lists, trees, graphs and hashing [F20]
- Wrote a Python autograder that runs submissions against hidden test cases, used by 240 students per semester [F21][F22]
- Held four office hours a week and graded programming assignments in Java and Python [F23][F24]

### Data Engineering Intern, Fernhill Health Partners | May 2025 – August 2025 [F25]
- Wrote Python scripts to load daily appointment exports from 14 clinics into a PostgreSQL reporting database [F26]
- Added pre-load checks for missing and duplicate visit records, catching about 300 bad rows a week [F27][F28]
- Rewrote five slow reporting queries using indexes and common table expressions, reducing clinic dashboard load time from 9 seconds to 2 seconds [F29][F30]
- Wrote a nightly-load runbook used by the analytics team's on-call analyst when a load fails [F31]

## Projects

### CampusEats: food truck locator, team of four | Spring 2026 [F32]
- Designed the PostgreSQL schema and wrote the Node.js API for truck locations and menus [F33]
- Deployed the app with Docker on a university-provided Linux VM; about 400 students used it during the semester [F34][F35]

### Raft consensus implementation, Distributed Systems course | Fall 2025 [F36]
- Implemented leader election and log replication for a five-node Raft cluster [F37]
- Wrote tests simulating network partitions and node crashes; passed all course test suites [F38][F39]

### Personal finance tracker, personal project | 2024 [F40]
- Built a Flask app in Python that imports bank CSV exports and categorizes spending with simple rules [F41]
- Added monthly spending charts with Chart.js [F42]

## Skills

- **Languages:** Python, Java, Go, JavaScript, SQL [F43]
- **Frameworks and tools:** FastAPI, Flask, React, Node.js, pytest, Git, Docker, Linux, PostgreSQL, SQLite, Grafana [F44]
- **Practices:** unit testing, code review, REST API design, CI with GitHub Actions [F45]

## Activities

- Member of the Lakeshore State ACM chapter; organized a 24-hour hackathon with 120 participants in 2025 [F46]
- Volunteer tutor at the Madison Public Library coding club for high school students, 2024 – present [F47]
=== FILE: outputs/writer/cover_letter.md ===
Dear Hiring Team,

My experience includes writing Python scripts to load daily exports from 14 clinics into PostgreSQL and adding checks for missing and duplicate records that caught about 300 bad rows a week [F26][F27][F28]. I also rewrote five reporting queries with indexes and common table expressions, reducing dashboard load time from 9 seconds to 2 seconds [F29][F30].

In a software engineering internship, I rewrote a nightly SQL and Python reconciliation job, reducing its runtime from 40 minutes to 12 minutes [F12][F13]. I wrote 85 pytest unit tests for an order-import service, raising line coverage from 52% to 81% [F14][F15].

I have also built a Python FastAPI endpoint used by three internal dashboards and added structured logging and a Grafana error-rate dashboard for two services [F10][F11][F16][F17]. As a Data Structures teaching assistant, I led two weekly lab sections and wrote a Python autograder used by 240 students per semester [F19][F20][F21][F22].

Sincerely,  
Jordan Avery
=== FILE: outputs/writer/outreach.md ===
## LinkedIn note
Hi, I’m a CS student with Python data-loading and PostgreSQL experience, including validation checks that caught about 300 bad rows a week. I’d be glad to connect and learn more about the Associate Software Engineer, Data Platform role. [F05][F26][F27][F28]

## Follow-up
Hello,

My Python scripts loaded daily exports from 14 clinics into PostgreSQL, and my validation checks caught about 300 bad rows a week [F26][F27][F28]. I also rewrote five reporting queries with indexes and common table expressions, reducing dashboard load time from 9 seconds to 2 seconds [F29][F30].

Best,  
Jordan Avery
=== FILE: outputs/writer/star_answers.md ===
## Q1. Tell me about a time you improved a data pipeline or job.

**Situation:** At Pinecrest Supply Co., I worked on a nightly inventory reconciliation job written in SQL and Python [F09][F12].  
**Task:** My work included rewriting that nightly inventory reconciliation job [F12].  
**Action:** I rewrote the job using SQL and Python [F12].  
**Result:** Its runtime went from 40 minutes to 12 minutes [F13].

## Q2. Tell me about a time you improved data quality.

**Situation:** At Fernhill Health Partners, daily appointment exports from 14 clinics were loaded into a PostgreSQL reporting database [F25][F26].  
**Task:** My work included adding checks for missing and duplicate visit records before each nightly load [F27].  
**Action:** I added those validation checks before the nightly load [F27].  
**Result:** The checks caught about 300 bad rows a week [F28].

## Q3. How have you used tests to improve software quality?

**Situation:** At Pinecrest Supply Co., I worked on the order-import service [F09][F14].  
**Task:** My work included adding pytest unit tests for that service [F14].  
**Action:** I wrote 85 pytest unit tests [F14].  
**Result:** Line coverage rose from 52% to 81% [F15].

## Q4. Tell me about a time you investigated or helped respond to operational issues.

**Situation:** At Pinecrest Supply Co., I took part in a weekly on-call shadow rotation with a team of six engineers [F18].  
**Task:** My work included adding structured logging to two services and setting up a Grafana dashboard for their error rates [F16][F17].  
**Action:** I added structured logging to the two services and set up the dashboard [F16][F17].  
**Result:** The two services had structured logging and a Grafana dashboard for their error rates [F16][F17].

## Q5. Tell me about a time you explained technical topics or supported others.

**Situation:** As a Data Structures teaching assistant, I worked with students on linked lists, trees, graphs and hashing [F19][F20].  
**Task:** My work included leading two weekly lab sections of about 30 students each [F20].  
**Action:** I led the lab sections and held four office hours a week [F20][F23].  
**Result:** The autograder I wrote in Python was used by 240 students per semester [F21][F22].
=== FILE: outputs/writer/changelog.md ===
GAP: Airflow or Dagster experience (the posting prefers workflow orchestration tools, and none is evidenced).
GAP: AWS, GCP, Azure, or cloud data warehouse experience (the posting prefers cloud familiarity and mentions a cloud data warehouse; none is evidenced).
GAP: Retail point-of-sale data experience (the role centers on nightly ingestion of retail sales data; the documented data-loading work is for clinic appointment exports).
GAP: Completed bachelor's degree (the posting requires a bachelor's degree, while the degree is expected May 2027).
=== FILE: outputs/coach/problems/p01.md ===
# p01: Aggregate validated sales rows

Topic: Python data transformation and sales pipeline aggregation

## Statement

Implement `aggregate_sales(rows: list[dict[str, object]]) -> dict[tuple[str, str], int]`.

Each row represents a store's sales total for one date. Aggregate `amount_cents` by the `(store_id, business_date)` pair. Skip a row unless `store_id` is a nonempty string, `business_date` is a string, and `amount_cents` is a nonnegative integer. Treat booleans as invalid amounts even though `bool` is a subclass of `int`.

## Examples

```python
aggregate_sales([
    {"store_id": "S1", "business_date": "2026-06-01", "amount_cents": 1200},
    {"store_id": "S1", "business_date": "2026-06-01", "amount_cents": 300},
    {"store_id": "S2", "business_date": "2026-06-01", "amount_cents": 700},
])
# {("S1", "2026-06-01"): 1500, ("S2", "2026-06-01"): 700}
```

## Constraints

- `rows` contains 0 to 100,000 dictionaries.
- Dictionary values may have any Python type.
- A valid store ID is a nonempty string; whitespace-only strings count as nonempty.
- A valid business date is any string, including an empty string; date-format validation is outside this function's scope.
- Amounts must be integers greater than or equal to zero; booleans and other types are invalid.
- Invalid rows are skipped. Empty input returns an empty dictionary.
- Output key insertion order follows the first valid occurrence of each store/date pair.

## Difficulty

easy
=== FILE: outputs/coach/solutions/p01.py ===
def aggregate_sales(rows: list[dict[str, object]]) -> dict[tuple[str, str], int]:
    totals: dict[tuple[str, str], int] = {}

    for row in rows:
        store_id = row.get("store_id")
        business_date = row.get("business_date")
        amount_cents = row.get("amount_cents")

        if not isinstance(store_id, str) or not store_id:
            continue
        if not isinstance(business_date, str):
            continue
        if isinstance(amount_cents, bool) or not isinstance(amount_cents, int):
            continue
        if amount_cents < 0:
            continue

        key = (store_id, business_date)
        totals[key] = totals.get(key, 0) + amount_cents

    return totals
=== FILE: outputs/coach/tests/test_p01.py ===
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p01 import aggregate_sales


def test_aggregates_matching_store_and_date():
    rows = [
        {"store_id": "S1", "business_date": "2026-06-01", "amount_cents": 1200},
        {"store_id": "S1", "business_date": "2026-06-01", "amount_cents": 300},
        {"store_id": "S2", "business_date": "2026-06-01", "amount_cents": 700},
    ]
    assert aggregate_sales(rows) == {
        ("S1", "2026-06-01"): 1500,
        ("S2", "2026-06-01"): 700,
    }


def test_empty_input_returns_empty_dictionary():
    assert aggregate_sales([]) == {}


def test_skips_invalid_rows():
    rows = [
        {"store_id": "", "business_date": "2026-06-01", "amount_cents": 2},
        {"store_id": "S1", "business_date": 20260601, "amount_cents": 2},
        {"store_id": "S1", "business_date": "2026-06-01", "amount_cents": -1},
        {"store_id": "S1", "business_date": "2026-06-01", "amount_cents": True},
        {"store_id": "S1", "business_date": "2026-06-01"},
    ]
    assert aggregate_sales(rows) == {}


def test_zero_amount_is_valid_and_whitespace_store_is_nonempty():
    rows = [
        {"store_id": " ", "business_date": "", "amount_cents": 0},
    ]
    assert aggregate_sales(rows) == {(" ", ""): 0}


def test_keys_keep_first_valid_occurrence_order():
    rows = [
        {"store_id": "B", "business_date": "d", "amount_cents": 1},
        {"store_id": "A", "business_date": "d", "amount_cents": 1},
        {"store_id": "B", "business_date": "d", "amount_cents": 2},
    ]
    assert list(aggregate_sales(rows)) == [("B", "d"), ("A", "d")]
=== FILE: outputs/coach/problems/p02.md ===
# p02: Find invalid sales records

Topic: Python data validation for pipeline ingestion

## Statement

Implement `find_invalid_sales(rows: list[dict[str, object]]) -> list[int]`.

Return the zero-based indexes of rows that fail validation. A valid row has a nonempty string `store_id`, a valid ISO date string in `business_date` in `YYYY-MM-DD` format, and a nonnegative integer `amount_cents`.

## Examples

```python
find_invalid_sales([
    {"store_id": "S1", "business_date": "2026-06-01", "amount_cents": 1200},
    {"store_id": "S2", "business_date": "not-a-date", "amount_cents": 50},
])
# [1]
```

## Constraints

- `rows` contains 0 to 100,000 dictionaries.
- Dictionary values may have any Python type.
- `store_id` must be a nonempty string; whitespace-only strings count as nonempty.
- `business_date` must be a string accepted by `datetime.date.fromisoformat` and use the `YYYY-MM-DD` form.
- `amount_cents` must be an integer greater than or equal to zero; booleans and other types are invalid.
- A row is invalid if any required key is missing or any required value is invalid.
- Return invalid indexes in input order. Empty input returns an empty list.

## Difficulty

easy
=== FILE: outputs/coach/solutions/p02.py ===
from datetime import date


def find_invalid_sales(rows: list[dict[str, object]]) -> list[int]:
    invalid_indexes: list[int] = []

    for index, row in enumerate(rows):
        store_id = row.get("store_id")
        business_date = row.get("business_date")
        amount_cents = row.get("amount_cents")

        valid_store = isinstance(store_id, str) and bool(store_id)
        valid_date = False
        if isinstance(business_date, str):
            try:
                parsed_date = date.fromisoformat(business_date)
                valid_date = parsed_date.isoformat() == business_date
            except ValueError:
                valid_date = False
        valid_amount = (
            isinstance(amount_cents, int)
            and not isinstance(amount_cents, bool)
            and amount_cents >= 0
        )

        if not (valid_store and valid_date and valid_amount):
            invalid_indexes.append(index)

    return invalid_indexes
=== FILE: outputs/coach/tests/test_p02.py ===
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p02 import find_invalid_sales


def test_all_valid_rows():
    rows = [
        {"store_id": "S1", "business_date": "2026-06-01", "amount_cents": 1200},
        {"store_id": "S2", "business_date": "2024-02-29", "amount_cents": 0},
    ]
    assert find_invalid_sales(rows) == []


def test_empty_input():
    assert find_invalid_sales([]) == []


def test_reports_invalid_rows_in_input_order():
    rows = [
        {"store_id": "S1", "business_date": "2026-06-01", "amount_cents": 1200},
        {"store_id": "", "business_date": "2026-06-01", "amount_cents": 1},
        {"store_id": "S2", "business_date": "2026-02-30", "amount_cents": 1},
        {"store_id": "S3", "business_date": "2026-06-01", "amount_cents": -1},
    ]
    assert find_invalid_sales(rows) == [1, 2, 3]


def test_missing_fields_and_wrong_types_are_invalid():
    rows = [
        {"store_id": "S1", "business_date": "2026-06-01"},
        {"store_id": 7, "business_date": "2026-06-01", "amount_cents": 1},
        {"store_id": "S1", "business_date": "2026-06-01", "amount_cents": True},
    ]
    assert find_invalid_sales(rows) == [0, 1, 2]


def test_whitespace_store_id_is_nonempty():
    assert find_invalid_sales([
        {"store_id": " ", "business_date": "2026-06-01", "amount_cents": 1}
    ]) == []
=== FILE: outputs/coach/problems/p03.md ===
# p03: Keep the latest event per ID

Topic: Python data transformation and duplicate handling

## Statement

Implement `deduplicate_events(events: list[dict[str, str]]) -> list[dict[str, str]]`.

Keep the event with the latest `updated_at` timestamp for each nonempty `event_id`. Timestamps must be ISO-formatted strings accepted by `datetime.fromisoformat`. When timestamps tie, keep the event appearing later in the input. Return selected events in the order their event IDs first appeared in the input.

## Examples

```python
deduplicate_events([
    {"event_id": "e1", "updated_at": "2026-06-01T10:00:00"},
    {"event_id": "e1", "updated_at": "2026-06-01T11:00:00"},
    {"event_id": "e2", "updated_at": "2026-06-01T09:00:00"},
])
# [
#     {"event_id": "e1", "updated_at": "2026-06-01T11:00:00"},
#     {"event_id": "e2", "updated_at": "2026-06-01T09:00:00"},
# ]
```

## Constraints

- `events` contains 0 to 100,000 dictionaries.
- Each row is expected to contain string values; rows with missing or non-string required values are invalid and ignored.
- `event_id` must be a nonempty string; whitespace-only strings count as nonempty.
- `updated_at` must be accepted by `datetime.fromisoformat`; timestamps with or without a timezone are permitted, but timestamps for all valid events must be mutually comparable (do not mix timezone-aware and timezone-naive values).
- Invalid rows are ignored. Empty input returns an empty list.
- Ties choose the later row in the input.
- Output order follows the first valid occurrence of each event ID.

## Difficulty

medium
=== FILE: outputs/coach/solutions/p03.py ===
from datetime import datetime


def deduplicate_events(events: list[dict[str, str]]) -> list[dict[str, str]]:
    latest: dict[str, tuple[datetime, int, dict[str, str]]] = {}

    for index, event in enumerate(events):
        event_id = event.get("event_id")
        updated_at = event.get("updated_at")
        if not isinstance(event_id, str) or not event_id:
            continue
        if not isinstance(updated_at, str):
            continue

        try:
            timestamp = datetime.fromisoformat(updated_at)
        except ValueError:
            continue

        current = latest.get(event_id)
        if current is None or timestamp >= current[0]:
            latest[event_id] = (timestamp, index, event)

    return [item[2] for item in latest.values()]
=== FILE: outputs/coach/tests/test_p03.py ===
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p03 import deduplicate_events


def test_keeps_latest_event_and_preserves_first_id_order():
    events = [
        {"event_id": "e1", "updated_at": "2026-06-01T10:00:00"},
        {"event_id": "e2", "updated_at": "2026-06-01T09:00:00"},
        {"event_id": "e1", "updated_at": "2026-06-01T11:00:00"},
    ]
    assert deduplicate_events(events) == [events[2], events[1]]


def test_later_input_wins_timestamp_tie():
    first = {"event_id": "e1", "updated_at": "2026-06-01T10:00:00", "value": "a"}
    later = {"event_id": "e1", "updated_at": "2026-06-01T10:00:00", "value": "b"}
    assert deduplicate_events([first, later]) == [later]


def test_invalid_rows_are_ignored():
    events = [
        {"event_id": "", "updated_at": "2026-06-01T10:00:00"},
        {"event_id": "e1", "updated_at": "not-a-timestamp"},
        {"event_id": "e2"},
    ]
    assert deduplicate_events(events) == []


def test_empty_input():
    assert deduplicate_events([]) == []


def test_timezone_aware_timestamps_are_supported():
    events = [
        {"event_id": "e1", "updated_at": "2026-06-01T10:00:00+00:00"},
        {"event_id": "e1", "updated_at": "2026-06-01T11:00:00+00:00"},
    ]
    assert deduplicate_events(events) == [events[1]]
=== FILE: outputs/coach/problems/p04.md ===
# p04: Rank products by sales

Topic: Python aggregation and deterministic pipeline output

## Statement

Implement `top_products(sales: list[tuple[str, int]], limit: int) -> list[tuple[str, int]]`.

Aggregate units sold for each product and return up to `limit` products ordered by total units sold descending, then product name ascending for ties. Ignore rows with an empty product name, a non-integer or boolean unit count, or a negative unit count.

## Examples

```python
top_products([("Tea", 4), ("Coffee", 5), ("Tea", 3)], 2)
# [("Tea", 7), ("Coffee", 5)]
```

## Constraints

- `sales` contains 0 to 100,000 pairs.
- Each pair is expected to contain a product name and a unit count; malformed pairs are ignored.
- Product names must be nonempty strings; whitespace-only strings count as nonempty.
- Unit counts must be nonnegative integers; booleans and other types are invalid.
- If `limit` is zero or negative, return an empty list.
- Invalid rows are ignored. Empty input returns an empty list.
- Products tied on total units are ordered by product name using Python's case-sensitive string ordering.

## Difficulty

easy
=== FILE: outputs/coach/solutions/p04.py ===
def top_products(sales: list[tuple[str, int]], limit: int) -> list[tuple[str, int]]:
    if limit <= 0:
        return []

    totals: dict[str, int] = {}
    for row in sales:
        if not isinstance(row, (tuple, list)) or len(row) != 2:
            continue

        product, units = row
        if not isinstance(product, str) or not product:
            continue
        if isinstance(units, bool) or not isinstance(units, int) or units < 0:
            continue

        totals[product] = totals.get(product, 0) + units

    ranked = sorted(totals.items(), key=lambda item: (-item[1], item[0]))
    return ranked[:limit]
=== FILE: outputs/coach/tests/test_p04.py ===
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solutions"))
from p04 import top_products


def test_aggregates_and_ranks_products():
    assert top_products([("Tea", 4), ("Coffee", 5), ("Tea", 3)], 2) == [
        ("Tea", 7),
        ("Coffee", 5),
    ]


def test_ties_use_case_sensitive_product_name_order():
    assert top_products([("b", 2), ("A", 2), ("a", 2)], 3) == [
        ("A", 2),
        ("a", 2),
        ("b", 2),
    ]


def test_invalid_rows_are_skipped():
    sales = [
        ("", 2),
        ("Tea", -1),
        ("Tea", True),
        ("Coffee", 1.5),
        ("Tea", 1),
    ]
    assert top_products(sales, 10) == [("Tea", 1)]


def test_empty_input_and_nonpositive_limit():
    assert top_products([], 3) == []
    assert top_products([("Tea", 2)], 0) == []
    assert top_products([("Tea", 2)], -1) == []


def test_zero_units_and_whitespace_name_are_valid():
    assert top_products([(" ", 0)], 1) == [(" ", 0)]
=== FILE: outputs/coach/questions.md ===
1. The platform ingests point-of-sale data from 600 stores nightly; what are the most common causes of failed runs, and how does the team investigate them?
2. How does the team define and monitor data quality checks for retail sales data?
3. Which workflow orchestration tools, if any, does the team use to schedule and recover pipeline runs?
4. How are PostgreSQL and the cloud data warehouse divided between transactional, transformation, and reporting workloads?
5. What internal tools or web services does the team use to expose pipeline status and data quality metrics?
=== FILE: outputs/coach/cheat_sheet.md ===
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