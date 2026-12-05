# Phase 0 spike results

Run 2026-12-04T16:26:51 on win32, Herdr backend `hc`.

## Check 1: PASS - `herdr pane run` makes claude create a file

```
spike_claude.txt: 'ok'
```

## Check 2: FAIL - `herdr pane run` makes codex create a file

```
file not created
```

**Fallback:** Build the R1 worker_loop.py fallback in Phase 2 (codex exec per task).

## Check 3: PASS - /clear and /new reset context; idle wait returns

```
claude: idle after /clear=True; forgot the file=True
acked
  assignment.txt, but I can't confirm who created it).

✻ Cooked for 1s · done 4:24 PM





















────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
❯
────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────
  ⏵⏵ accept edits on (shift+tab to cycle)


codex: idle after /new=True; forgot the file=True
                               ⠻⣿⣿⣿⣤⣀ ⠈⠉ ⢀⣤⣶⣿⣿⣿⠿⠟⠁ ⣰⣿⣿⡟⠋⠁
                                                ⠈⠿⣿⣿⣿⣿⣶⣾⣿⣿⣿⣿⠟⠋⠁  ⣠⣼⣿⣿⡟
                                                   ⠙⠛⠛⠛⠻⠛⢿⣿⣿⣿⣿⣷⣾⣿⣿⣿⡿⠏
                                                          ⠈⠙⠛⠿⠿⠿⠿⠛⠉








› Ask Codex to do anything

  GPT-6-Luna default · ~\Documents\Prompt Engineering\homework5
  ← for agents · ? for shortcuts
```

## Check 4: PASS - `herdr pane list` gives pane IDs and agent status

```
[
 {
  "pane_id": "t1r",
  "workspace_id": "spdbe94b02955e8d8e63ab7b13afddbb80",
  "alive": true,
  "status": "done"
 },
 {
  "pane_id": "t1s",
  "workspace_id": "spdbe94b02955e8d8e63ab7b13afddbb80",
  "alive": true,
  "status": "idle"
 },
 {
  "pane_id": "t1t",
  "workspace_id": "spdbe94b02955e8d8e63ab7b13afddbb80",
  "alive": true,
  "status": "unknown"
 }
]
```

## Check 5: FAIL - Codex sandbox can run the venv Python

```
not created
```

**Fallback:** Agents can't run scripts in the Codex sandbox: loosen config/codex-worker.toml sandbox_mode.

## Check 6: PASS - `herdr workspace close <id>` closes the spike workspace

```
herdr workspace close spdbe94b02955e8d8e63ab7b13afddbb80; panes left: 0
```

## Check 7: PASS - Node execFile reaches Herdr

```
ls --json: ok, 4 pane(s)/terminal(s) listed
```

## Check 8: PASS - claude print mode / no tools / model pin; codex exec

```
claude -p Reply with the single word pong. --tools 
-> rc 0: pong 
codex exec -> rc 0: pong
```

## Check 9: PASS - What Herdr reports for a plain Python process

```
pane list status: unknown; agent wait idle returned: False. Herdr gives no idle/working state: Phase 2 uses the status-file fallback (already built).
```

## Browser check

Not yet recorded: run a local server and open http://localhost:3000.

## Addendum (2026-12-04): checks 2 and 5 failed by design, not by Herdr or Codex

Reproduced by hand in a hidden `hc` terminal running `codex --profile offer-ready-worker`:

- **Check 2.** Codex received the typed line, worked for 7 s and reported `done` to Herdr. It refused the write and explained why: "team/PROTOCOL.md restricts writes to an assigned task's output folder, and no task assignment was provided." `AGENTS.md` sends Codex to the team protocol, so a free-form "create tmp/…" request is correctly refused. File work under a real task is proven by the Phase 3 dry runs (`dry_run.py analyst …`), which dispatch a task the protocol allows.
- **Check 5.** Asked to run `python scripts/task.py --help`, Codex reported exit code 0 and the first line `usage: task.py [-h] [--job JOB]`. So the `workspace-write` sandbox runs the venv Python and the repo scripts, and no sandbox change is needed.
- **Codex status.** Herdr reports `{"app": "codex", "state": "idle" | "done"}`, the same as Claude Code. Checks 3 and 4 pass, so nudges to Codex panes wait on real status and need no fallback.
- **Run 1** failed every Codex check because of a setup bug: a legacy profile table, and a model refused for ChatGPT logins. Both were fixed in commit 3d6c1a6. Run 1's results are kept in tmp/spike_RESULTS_run1.md.
