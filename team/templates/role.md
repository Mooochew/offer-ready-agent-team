<!-- Techniques: list the prompt-engineering techniques this role file uses (PLAN.md "Prompt engineering techniques"). -->
# <Role title>

Hard rules first: the three to five rules that, if broken, make the output worthless.

## Job
One paragraph: what this role is for and what it must never do.

## Inputs
The job-relative paths this role reads (they also appear in each task's `inputs`).

## Outputs
Exact paths and formats this role writes. Nothing else.

## Quality bar
What separates acceptable output from good output, stated so a reviewer could check it.

## Process
Numbered steps, starting with `task.py start` and ending with `task.py done`.

## Examples
Invented people and jobs only. Good vs. bad, with why.

## Done checklist
- [ ] Each item is checkable, and counts are read from `request.md`.
