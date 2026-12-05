## Q1. Tell me about a time you improved data quality in a data pipeline.

**Situation:** At Fernhill Health Partners, I wrote Python scripts that load daily appointment exports from 14 clinics into a PostgreSQL reporting database [F26].

**Task:** The nightly load needed to catch missing and duplicate visit records [F27].

**Action:** I added validation checks that flag those records before each nightly load [F27].

**Result:** The checks caught about 300 bad rows a week [F28].

## Q2. Tell me about a time you made a slow SQL query faster.

**Situation:** At Fernhill Health Partners, the clinic dashboard took 9 seconds to load [F30].

**Task:** Five slow reporting queries needed to be rewritten [F29].

**Action:** I rewrote them with indexes and common table expressions [F29].

**Result:** The dashboard's load time dropped from 9 seconds to 2 seconds [F30].

## Q3. Tell me about a time you optimized a job that ran too long.

**Situation:** At Pinecrest Supply, a nightly inventory reconciliation job took 40 minutes to run [F13].

**Task:** The job was rewritten in SQL and Python to cut its runtime [F12].

**Action:** I rewrote the nightly inventory reconciliation job in SQL and Python [F12].

**Result:** Its runtime went from 40 minutes to 12 minutes [F13].

## Q4. Tell me about how you test your code.

**Situation:** At Pinecrest Supply, the order-import service had 52% line coverage [F15].

**Task:** The service needed unit tests [F14].

**Action:** I wrote 85 pytest unit tests for the order-import service [F14].

**Result:** Its line coverage went from 52% to 81% [F15].

## Q5. Tell me about a time you taught technical material to others.

**Situation:** At Lakeshore State University, I led two weekly lab sections of about 30 students each [F20].

**Task:** The labs covered linked lists, trees, graphs and hashing [F20].

**Action:** I held four office hours a week and graded programming assignments in Java and Python [F23][F24].

**Result:** The autograder I wrote runs student submissions against hidden test cases and was used by 240 students per semester [F21][F22].
