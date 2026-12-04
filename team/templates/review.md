# Review <review task ID> of <author task ID> (round <N>)

## Checks run
- Tool checks and their results, such as `check_citations.py` output or pytest pass and fail counts.

## Findings
The role's verification table: claim units checked against their facts (Hiring Manager), or tests and edge cases (Code QA).

## Previous issues (re-review only)
| # | Issue from the last round | Fixed? | Evidence |
| --- | --- | --- | --- |

## Rubric
| Criterion | Score (1-5) | Why |
| --- | --- | --- |

## Verdict
verdict: PASS | REVISE
1. Location: <file and line or item>. Problem: <what is wrong>. Required fix: <exactly what to change>.

<!--
Format rules (parsed by scripts):
- The verdict line is exactly `verdict: PASS` or `verdict: REVISE`, and it is the last verdict line in the file.
- After a REVISE verdict: only numbered issues, each with Location, Problem and Required fix. Most important first, at most 8.
- After a PASS verdict: nothing, or numbered optional suggestions that start with "Optional:".
-->
