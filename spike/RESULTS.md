# Phase 0 spike results

**Status: NOT RUN.** Herdr, Claude Code and Codex are not installed on this machine yet, and installing them was outside what the build agent could do (docs/DEVIATIONS.md D-2).

What was verified instead, with no Herdr:
- `scripts/setup.ps1` runs twice and the second run changes nothing (see the Phase 0 section of the build log).
- The local pane backend (`scripts/local_pane.py`) carries the whole Phase 2 fake run (`tests/integration/test_fake_run.py`).

To run the spike for real:
1. Install Herdr, Claude Code and Codex (`setup.ps1` prints the commands), log in to Claude Code, and put `OPENAI_API_KEY` and `CLAUDE_MODEL` in `.env`.
2. `powershell -File scripts/setup.ps1`
3. `.venv/Scripts/python spike/spike_herdr.py` [stateful: real agents, run once]. It overwrites this file with PASS/FAIL, evidence and fallbacks.
4. `.venv/Scripts/python -m pytest -m herdr` (the fake team on real Herdr).

Check 9 (a plain Python process in Herdr) needs no decision: fake agents already use the `.herdr/status/<role>` fallback.
