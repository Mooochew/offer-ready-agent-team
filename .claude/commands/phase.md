---
description: Run one build phase of Offer Ready from its agent plan
argument-hint: <phase number 0-7>
---

We're doing **Phase $ARGUMENTS** of Offer Ready.

1. Read `CLAUDE.md`, `docs/PLAN.md`, `docs/agent-plans/phase-$ARGUMENTS.md`, and `docs/DEVIATIONS.md` if it exists. Skim `git log --oneline -15` to see where the last phase ended.
2. Check every item under "You do first". If anything is missing, list exactly what I need to do and stop.
3. Propose your implementation plan as a numbered list that follows the phase plan's steps, and name any step you'll hand to a subagent. Wait for my OK.
4. Implement step by step. Where the phase plan marks steps as parallel, use subagents and give each one a self-contained brief (files to read, files it owns, done-when). Run the unit tests after each step.
5. Run every command under "Verification" and show me the real output. Fix failures and rerun until they pass. Never edit a test just to make it pass unless the test itself is wrong, and tell me when you do. Run commands marked `[stateful]` only once, and only when the phase plan says to.
6. Run the `phase-reviewer` subagent for Phase $ARGUMENTS in **agent-gate** mode. Fix its blocking issues and run it again, up to 3 rounds. If it still isn't APPROVED, stop and report what's left.
7. Tell me the "You do after" steps and wait. When I say they're done, run the `phase-reviewer` subagent in **phase-complete** mode to check the "Phase complete" items.
8. Finish with: what changed (files), anything you recorded in `docs/DEVIATIONS.md`, and a proposed commit message. Commit and tag `phase-$ARGUMENTS` only when I say so.
