# Phase 0 — Windows/WSL setup and feasibility spike

**Goal:** a working WSL environment, and proof that Herdr can drive Claude Code, Codex and plain scripts the way the design needs, before any real code is written.

**Agent gate (reviewer checks):**
- `scripts/setup.sh` exists, needs no sudo, and a second run changes nothing.
- `spike/RESULTS.md` has PASS for checks 1–9, or names the fallback for each failure.
- `.gitignore` covers `.env`, `.venv/`, `tmp/`, `.herdr/`, `spike/*.log`.

**Phase complete (after your steps):**
- You opened a page served from WSL in your Windows browser, and that's recorded in `spike/RESULTS.md`.
- Any fallback is recorded in `docs/DEVIATIONS.md`.

## You do first

1. PowerShell as admin: `wsl --install -d Ubuntu`, reboot, create your Linux user.
2. Open Ubuntu in Windows Terminal. Install git and Node (nvm), then install Claude Code inside WSL by its official instructions and log in. Your Windows install of Claude Code doesn't count; it has to be the WSL one.
3. Create an empty GitHub repo `offer-ready`, then `git clone` it to `~/offer-ready`.
4. `sudo apt install -y unzip`, then unzip the starter pack into `~/offer-ready` (CLAUDE.md, docs/, .claude/).
5. Create `~/offer-ready/.env` with `OPENAI_API_KEY=...`.
6. `cd ~/offer-ready && claude`, then `/phase 0`. Claude writes `scripts/setup_system.sh` first and asks you to run it yourself with `sudo bash scripts/setup_system.sh`, since it needs your password.

## Agent steps

1. **`.gitignore` first:** `.env`, `.venv/`, `tmp/`, `.herdr/`, `spike/*.log`, `node_modules/`, `.claude/settings.local.json`.
2. **`scripts/setup_system.sh`** (you run it with sudo): apt installs `python3-venv python3-pip pandoc build-essential jq`. It skips packages already installed (`dpkg -s`).
3. **`config/codex-worker.toml`:** profile `offer-ready-worker` with a pinned `model`, `approval_policy = "on-request"`, `sandbox_mode = "workspace-write"`.
4. **`scripts/setup.sh`** (no sudo, idempotent, prints one check per item):
   - Fails with a clear message pointing to `setup_system.sh` if apt packages are missing.
   - Node LTS via nvm if missing; `npm i -g @openai/codex` if missing; Herdr via its official install script if missing.
   - `.venv` + `pip install -r requirements.txt` (start with `openai pyyaml pytest pypdf python-docx python-dotenv`).
   - Merges the Codex profile into `~/.codex/config.toml` without clobbering other settings.
   - Codex login with `printenv OPENAI_API_KEY | codex login --with-api-key` (after loading `.env`), only if `codex login status` fails. Never echoes the key.
   - Prints versions of herdr, claude, codex, node, python, pandoc.
5. **`spike/spike_herdr.py`** runs checks 1–9 in a scratch workspace labelled `spike` and writes `spike/RESULTS.md` (PASS/FAIL, evidence, and the fallback for each failure):
   1. `herdr pane run` into a Claude Code pane makes it create `tmp/spike_claude.txt`.
   2. Same for a Codex pane (`codex --profile offer-ready-worker`) → `tmp/spike_codex.txt`.
   3. `/clear` into Claude and `/new` into Codex, then `herdr wait agent-status <pane> --status idle` returns. Then ask "what file did you create earlier?" and confirm from `herdr pane read` that the agent doesn't know (context really reset).
   4. `herdr pane list` JSON gives pane IDs and agent status for both panes.
   5. Inside the Codex sandbox, the agent can run `.venv/bin/python -c "open('tmp/spike_sandbox.txt','w').write('ok')"`. Informational: whether Codex can reach the Herdr socket.
   6. The CLI command that closes a workspace, found with `herdr --help` / `herdr workspace --help`. The spike uses it to close its own workspace at the end.
   7. `spike/node_herdr_check.mjs`, run with `node`, calls `herdr pane list` through `child_process.execFile` and prints the pane count. This is the same mechanism the Next.js routes will use.
   8. CLI flags from `claude --help` and `codex --help` for later phases, each confirmed with one tiny real call: `claude` print mode, model pinning and turning tools off (Phase 6 baseline and judge), and `codex exec` (R1 fallback).
   9. What `herdr pane list` and `herdr wait agent-status` report for a plain Python process reading stdin (the Phase 2 fake agents). If Herdr gives it no idle/working state, record that Phase 2 must use the status-file fallback described there.

Steps 2–4 and step 5 are independent; a subagent can write the spike while the main session writes setup.

## Verification

```bash
bash scripts/setup.sh && bash scripts/setup.sh                   # second run must change nothing
.venv/bin/python spike/spike_herdr.py            # [stateful] real agents, run once
cat spike/RESULTS.md
git status --porcelain                           # .env and .venv must not appear
```

## You do after

- Run `python3 -m http.server 3000` in WSL and open `http://localhost:3000` in your Windows browser. Tell Claude whether it loaded, and it adds that to `spike/RESULTS.md`.
- Read `spike/RESULTS.md`. Claude records any fallback in `docs/DEVIATIONS.md`:
  - check 3 failed → relaunch the team per job
  - check 1 or 2 failed → build the R1 `worker_loop.py` fallback in Phase 2
  - check 9 → the fake-agent status method for Phase 2

## Review checklist

- `setup.sh` is idempotent, needs no sudo, and never prints the API key.
- The Codex profile merge keeps existing `~/.codex/config.toml` content.
- Every spike check has evidence (file contents or `pane read` excerpts), not just a claimed PASS.
- The spike workspace is closed at the end.
- `.env` and `.venv/` are ignored before anything is committed.

## Watch out for

- Claude Code and Codex may ask "trust this folder?" the first time they start in a directory. Answer once by hand in the spike panes; the spike should detect a blocked pane and tell you rather than hang.
- If the agents are installed on Windows but not in WSL, the panes will fail to start.
