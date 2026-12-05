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
