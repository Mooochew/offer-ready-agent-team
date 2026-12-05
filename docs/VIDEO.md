# Demo video: shot list, voiceover and recording checklist

Target length 100 s (the assignment allows 1-2 minutes). The voiceover is about 230 words, read at about 2.3 words per second. Numbers in `{braces}` come from the README's results table (`scripts/results_table.py`); fill them in from that output, never from memory.

## Shots and voiceover

Each shot names the assignment requirement it proves (`assignment.txt`). Target about 115 s.

| Time | Shot | Proves | Voiceover |
| --- | --- | --- | --- |
| 0-8 s | Home page: the six-role team table and the flow bar. | Scenario | "Offer Ready is a one-person career agency. I'm the boss; six AI agents tailor a job application, and I test them against one prompt to one AI." (27 words) |
| 8-18 s | Editor: `team/roles/` (six files), then `writer.md` scrolled through Hard rules, Job, Inputs, Outputs, Quality bar; pause on the `Techniques:` comment on line 1. | 1. Team roles; prompt engineering | "Every role has its own instruction file: job, inputs, outputs and a quality bar, with the prompting techniques listed at the top: grounding with citations, few-shot examples, chain-of-verification." (29 words) |
| 18-28 s | Profile page: Jordan's resume and the fact bank with source quotes. New job: paste the Tidewater posting, review keywords, click Start. | Scenario, input | "The client's resume becomes a fact bank, each fact with its source quote. I paste a posting and hand it to the manager." (23 words) |
| 28-48 s | Herdr `offer-ready` space, all six panes; zoom on the Manager pane receiving "New client job" and on one Claude Code and one Codex pane header. Then the Job page Task board filling in (T01, then T02 and T03 in parallel). | 1. Herdr, own terminal each, two tools, one coordinator; 2. Task handoff | "Herdr runs each agent in its own terminal: Claude Code for the manager, writer and code reviewer, Codex for the analyst, coach and hiring manager. I only talk to the manager. It writes a task file per role and dispatches it; agents save their work and mark the task done." (50 words) |
| 48-55 s | Editor or file browser: `jobs/<slug>/tasks/` (T01-analyst.md ... ) and `outputs/analyst`, `outputs/writer`, `outputs/coach`. | 2. Task files, output folder, no hand copying | "These task files and output folders are the only handoff. Nothing is copied by hand." (15 words) |
| 55-72 s | Job page Review loop: a REVISE with its numbered issues, the revision task (T02r2 or T03r2), then the re-review. | 3. Review loop, sent back and improved | "Reviewers run on the other tool. Here Code QA runs its own edge tests, sends the coach's problems back with numbered issues, the coach fixes exactly those, and the re-review passes." (32 words) |
| 72-80 s | Package: the resume DOCX open, showing each job as its own heading with rephrased bullets. | Deliverable quality | "The package: a tailored resume, cover letter, outreach and interview prep, every claim traced to a fact." (17 words) |
| 80-100 s | Compare page: Metrics table, then Side by side with a baseline's unsupported claim. | 4. Baseline and comparison | "Same request, one prompt, two model families, judged by an OpenAI and a Claude judge. Quality came out close: the blind rubric scored tailoring and specificity the same. The team's edge is reliability: it kept every rule, while both OpenAI baselines left a claim uncited, and its reviewer got the practice problems fixed." (52 words) |
| 100-115 s | End card: Better / Worse, three lines each. | 4. Explain better or worse | "Worse: it's slower and costs more, about seven minutes against under three for one prompt. One run on one posting: evidence, not proof." (24 words) |

Total: about 265 words, read at about 2.3 words per second with short pauses (about 1:55). Numbers are from the showcase run (README Results). If the cut runs past 2:00, shorten the Profile shot first.

**If neither track gets a REVISE,** the review loop shot uses a dev run, said on screen ("review loop from a dev run"). Code QA usually sends the Coach's problems back at least once.

## Recording checklist

- [ ] Screen at 1920x1080; browser zoom 110%; Herdr font size raised so pane text is readable at 1080p.
- [ ] Split screen (browser left, Herdr right) for the 28-72 s shots; full-screen browser for Profile, Package and Compare; full-screen editor for the role and task files. Record at the screen's full resolution and zoom into single panes in the edit: six panes in half a 1080p screen are too small to read.
- [ ] Browser at 100% zoom in the split: half of 1920 px is just above the app's 900 px breakpoint, so the Job page keeps its two columns (at 110% it stacks into one long column).
- [ ] Open only the showcase job (Tidewater) and its Compare page. No other job, no `profile/` folder in a file browser.
- [ ] Never show `.env`, an editor with `.env` open, or a terminal that prints environment variables. Close VS Code's `.env` tab before recording.
- [ ] The fact bank on screen is the invented client (Jordan Avery); check that no real name, email or phone is visible.
- [ ] Herdr: the `offer-ready` space selected, all six panes visible, no other spaces open.
- [ ] Run the team ahead of time and record the board as a replay; agent turns take minutes, so speed up the 25-65 s footage and say so on screen ("sped up 10x").
- [ ] Record the voiceover separately and cut the video to it; check the final length is 1:00-2:00.
- [ ] Upload to YouTube as unlisted; open the link in a private window to confirm it plays.
