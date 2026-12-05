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
