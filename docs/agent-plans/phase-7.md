# Phase 7 — Write-up and video

**Goal:** a README that lets someone on Windows run the project and see the results, and a 1–2 minute video, both honest about where the team did better and worse.

**Agent gate (reviewer checks):**
- The fresh-clone check passes.
- The README's results come from `results_table.py`.
- `docs/VIDEO.md` exists with timed voiceover.

**Phase complete (after your steps):**
- No `[CHECK]` markers remain in the README.
- The video is uploaded and both links are ready to submit.
- Nothing private is tracked.

## You do first

- Phase 6 is done, including the human check and the committed public copy.
- Know whether there's a live demo in class.

## Agent steps

1. **`scripts/results_table.py --job <viasat-slug>-public`:** a markdown table from `metrics.json`, the judge files and `human_check.json`. The README embeds its output and never retypes numbers.
2. **Architecture image:** you save the plan doc's diagram as `docs/architecture.png`, or Claude recreates it as a Mermaid block in the README.
3. **README.md:**
   - What it is: one paragraph and the diagram.
   - Which parts are agents and which are scripts (six agents; intake, baseline and judges are scripts).
   - Windows setup step by step: WSL, `setup_system.sh`, Claude Code, Codex, `setup.sh`, `.env`.
   - How to run: launch the team, `npm run dev`, Profile → New job.
   - The team: a roles table linking each role file, the prompt-engineering techniques each uses, and the assignment requirements they meet.
   - Results: the generated table plus 2–3 side-by-side excerpts from the public job.
   - What the team did better, what it did worse (time, cost, failure modes), and limitations.
   - The comparison protocol (dev vs. showcase, freeze tags, blind judging).
   - Claude drafts it from the data and marks any sentence it can't support with a number or a file as `[CHECK]` for you to confirm or cut.
4. **`docs/VIDEO.md`:** shot list with timestamps (PLAN.md 7), voiceover per shot (about 230 words for 100 s), and a recording checklist (window sizes, font zoom, which job to open, no `.env` or private job visible on screen).
5. **`docs/LIVE_DEMO.md`** (if there's a live demo): the exact clicks for short mode and the replay pages.
6. **`scripts/fresh_clone_check.sh`:** clones the repo to `/tmp/offer-ready-check`, follows the README setup in a new venv without the API key, runs unit tests (fake models) and `npm run build`, and reports every unclear or broken step. Claude fixes the README until it passes.

## Verification

```bash
.venv/bin/python scripts/results_table.py --job <viasat-slug>-public
bash scripts/fresh_clone_check.sh
git ls-files | grep -E "^profile/|^\.env$"                       # prints nothing
git ls-files jobs eval_data | grep -v -- "-public/"              # prints nothing
```

## You do after

1. Resolve every `[CHECK]` in the README (`grep -n "\[CHECK\]" README.md` prints nothing).
2. Record using `docs/VIDEO.md`, edit to 1–2 minutes, and upload to YouTube as unlisted.
3. Make the GitHub repo public (or share it with the grader).
4. Submit the repo URL and the video URL.

## Review checklist

- Every number in the README comes from `results_table.py` output.
- The better/worse section includes at least one way the team did worse (at minimum time and cost).
- The setup steps were actually run by the fresh-clone check.
- No personal data or secrets are tracked.
- The README links each role file and names the assignment requirements it meets.
- The voiceover fits the timing (about 2.3 words per second).

## Watch out for

- Overclaiming from one team run. Say "on this posting" and give the numbers. The grade rewards honest comparison.
