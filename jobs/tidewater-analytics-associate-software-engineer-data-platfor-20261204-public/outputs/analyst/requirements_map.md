# Requirements map: Associate Software Engineer, Data Platform at Tidewater Analytics

## Must-haves
| # | Requirement (posting's words) | Evidence | Note |
| --- | --- | --- | --- |
| M1 | Bachelor's degree in Computer Science, Data Science, Engineering or a related field (new graduates welcome) | [F05] | B.S. in Computer Science, expected May 2027 |
| M2 | Proficiency in Python | [F10][F21][F26][F43] | Python endpoint, autograder, data loads |
| M3 | Strong SQL skills, including joins, aggregations and query performance basics | [F12][F29] | SQL rewrites and query tuning; joins and aggregations unshown |
| M4 | Experience with version control (Git) | [F44] | Git listed in tools |
| M5 | Clear written and verbal communication | [F20][F31][F47] | Led labs, wrote runbook, volunteer tutor |
| M6 | Ability to debug problems methodically | [F27][F31] | Validation checks and failure runbook |

## Nice-to-haves
| # | Requirement (posting's words) | Evidence | Note |
| --- | --- | --- | --- |
| N1 | Experience with workflow orchestration tools such as Airflow or Dagster | GAP | No orchestration tool named |
| N2 | Familiarity with cloud platforms (AWS, GCP or Azure) | GAP | No cloud platform named |
| N3 | Experience with Docker and Linux | [F34][F44] | Deployed with Docker on Linux VM |
| N4 | Experience building dashboards or visualizations | [F11][F17][F42] | Internal dashboards and spending charts |
| N5 | Teaching, tutoring or mentoring experience | [F19][F20][F47] | TA and volunteer tutor |

## Keywords
Python data pipelines, ingest, validate, transform, retail sales data, SQL queries, schemas, PostgreSQL, cloud data warehouse, internal tools, web services, pipeline status, data quality metrics, tests, data quality checks, failed pipeline runs, root causes, Git, query performance, Airflow, Dagster, AWS, GCP, Azure, Docker, Linux

## Interview topics
| # | Topic | Why (posting's words) | Evidence |
| --- | --- | --- | --- |
| T1 | Python pipeline validation and transformation | "ingest, validate and transform retail sales data" | [F26][F27] |
| T2 | SQL query performance and schema design | "Design and optimize SQL queries and schemas in PostgreSQL and our cloud data warehouse" | [F12][F29][F33] |
| T3 | Python web service for pipeline status | "Build internal tools and small web services that expose pipeline status and data quality metrics" | [F10][F11] |
| T4 | Python automated tests and data quality checks | "Write tests for pipeline code and help define data quality checks" | [F14][F27] |
| T5 | Debugging failed data loads | "Investigate failed pipeline runs and fix root causes" | [F27][F31] |
| T6 | Python dashboard metrics and visualizations | "expose pipeline status and data quality metrics" | [F17][F42] |

## Strongest matches
- Rewrote a nightly SQL and Python reconciliation job, reducing runtime from 40 to 12 minutes. [F12][F13]
- Loaded daily clinic exports into PostgreSQL and added checks that caught about 300 bad rows weekly. [F26][F27][F28]
- Built a Python FastAPI endpoint used by three internal dashboards. [F10][F11]
- Wrote 85 pytest tests, raising order-import service coverage from 52% to 81%. [F14][F15]
- Tuned five reporting queries, cutting dashboard load time from 9 seconds to 2 seconds. [F29][F30]
