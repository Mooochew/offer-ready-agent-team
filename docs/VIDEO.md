# Demo video: shot list, voiceover and recording checklist

Target length 100 s (the assignment allows 1-2 minutes). The voiceover is about 230 words, read at about 2.3 words per second. Numbers in `{braces}` come from the README's results table (`scripts/results_table.py`); fill them in from that output, never from memory.

## Shots and voiceover

| Time | Shot | Voiceover |
| --- | --- | --- |
| 0-10 s | Title card, then the app's home page. | "Offer Ready is a one-person career agency. I'm the boss; six AI agents do the work, and I test them against one prompt to one AI." (26 words) |
| 10-25 s | Profile page: facts beside their source quotes. New job: paste the Tidewater posting, review the keywords, click Start. | "The client's resume becomes a fact bank once, with a source quote for every fact. Then I paste a posting and start the job." (24 words) |
| 25-50 s | Split screen: Herdr's `offer-ready` space (six panes: Claude Code and Codex) beside the Job page board. T01 runs, then T02 and T03 in parallel. | "Herdr runs every agent in its own terminal: Claude Code for the manager, writer and code reviewer, Codex for the analyst, coach and hiring manager. The manager only talks to me. It writes a task file for each role, and agents save their work and mark tasks done; nothing is copied by hand." (51 words) |
| 50-65 s | The review timeline: the Hiring Manager's REVISE with numbered issues, the writer's revision T02r2, then PASS. One frame of a Code QA edge test failing. | "Reviewers sit on the opposite tool. Here the hiring manager rejects a claim the facts don't support, the writer revises, and it passes. Code QA writes its own edge tests and caught real bugs." (34 words) |
| 65-85 s | Compare page: the metrics table, then the side-by-side with a baseline's unsupported claim highlighted. | "Same inputs, one prompt, two model families. On this posting the team had {team unsupported rate} unsupported claims against {baseline unsupported rate} for the best baseline, judged blind by two judges, and every practice problem passed its tests." (39 words) |
| 85-100 s | Download the DOCX; end card with three takeaways. | "The team is slower and costs more: {team minutes} minutes against under {baseline minutes} for one prompt. It's one run on one posting, so read it as evidence, not proof." (31 words) |

Total: about 205 words plus pauses; adjust the `{...}` sentences to the real numbers and keep the whole read under 100 s.

**If the showcase run passed review on round 1,** use the review loop from a dev run for the 50-65 s shot and say so on screen ("review loop from a dev run").

## Recording checklist

- [ ] Screen at 1920x1080; browser zoom 110%; Herdr font size raised so pane text is readable at 1080p.
- [ ] Open only the showcase job (Tidewater) and its Compare page. No other job, no `profile/` folder in a file browser.
- [ ] Never show `.env`, an editor with `.env` open, or a terminal that prints environment variables. Close VS Code's `.env` tab before recording.
- [ ] The fact bank on screen is the invented client (Jordan Avery); check that no real name, email or phone is visible.
- [ ] Herdr: the `offer-ready` space selected, all six panes visible, no other spaces open.
- [ ] Run the team ahead of time and record the board as a replay; agent turns take minutes, so speed up the 25-65 s footage and say so on screen ("sped up 10x").
- [ ] Record the voiceover separately and cut the video to it; check the final length is 1:00-2:00.
- [ ] Upload to YouTube as unlisted; open the link in a private window to confirm it plays.
