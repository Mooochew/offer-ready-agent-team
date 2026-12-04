# Phase 4 — Web app

**Goal:** the Next.js front end — Profile, New job, live Job page, Jobs list, and a Compare shell — built and tested entirely against the fake team in a sandbox repo root.

**Agent gate (reviewer checks):**
- `npm run lint` and `npm run build` pass.
- `scripts/smoke_web.sh` passes against a sandbox root with the fake team and fake models.

**Phase complete (after your steps):**
- From the Windows browser, in the `/tmp/or-ui` sandbox, you've updated the profile, submitted a job, watched it finish, downloaded the DOCX and cancelled a job, all with the fake team.

## You do first

- Phase 3 is tagged.
- Tell Claude: Tailwind or plain CSS modules (whatever Offer Desk used).

## Agent steps

1. **Scaffold** `web/` with create-next-app: TypeScript, App Router, ESLint, plus your styling choice. `.env.local` provides `REPO_ROOT` and `PYTHON_BIN`.
2. **Shared server libs** (`web/lib/`):
   - **`paths.ts`:** mirrors `common.py`. The repo root comes from `REPO_ROOT`, slugs are checked against `^[a-z0-9-]+$`, and every resolved path must stay inside the root.
   - **`py.ts`:** `runScript(name, args)` via `execFile(PYTHON_BIN, [...])` with a timeout and `REPO_ROOT` passed through. `startOp(name, args)` spawns a detached process that writes `tmp/ops/<id>.json` (`running|done|failed`, last output lines).
   - **`files.ts`:** reads task front matter, review verdicts, `log.md` and `request.md`.
   - **`team.ts`:** online status from a tiny `scripts/team_status.py`, so Herdr calls still go through `herdr_client.py` (including the fake-pane fallback).
3. **API routes** (`web/app/api/`):
   - `GET team/status`
   - `GET/POST profile`: upload multipart → `parse_resume`; `draft` op; fact `add`, `edit`, `delete`, `accept`; `render`; `approve`
   - `POST keywords`: draft from posting text as a background op
   - `GET/POST jobs`: list / submit with `--origin ui` (mode, keywords; Showcase and Frozen flags are added in Phase 5)
   - `GET jobs/[slug]`: tasks, reviews with parsed issues, log tail, gaps, outputs list
   - `POST jobs/[slug]/cancel`
   - `GET jobs/[slug]/file?path=`: download, restricted to that job folder
   - `GET ops/[id]`: poll a background op
   - Compare routes are stubs that return 501 until Phase 6.
4. **Pages:**
   - **Header:** nav plus a Team online/offline badge (polls every 5 s).
   - **Profile:** upload or paste → parsed text → Draft facts (background op; if a fact bank exists, a confirm dialog explains it will be backed up and replaced, then passes `--force`) → fact table with source quote, verified/unverified badge, inline edit, accept, add, delete → Approve (disabled while any fact is unverified and not accepted).
   - **New job:** posting textarea, optional URL and company notes, Full/Short toggle, Draft keywords → editable chip list → Start. Disabled with the reason shown when the profile isn't approved, the team is offline, or a job is active.
   - **Job:** board table (polls every 2 s; status colors; each agent's state); review timeline (round → verdict → issues → revision task); log feed; gaps list; Cancel with a confirm; when done, a tab per deliverable (rendered markdown), Coach test results, and MD/DOCX downloads.
   - **Jobs:** table of past jobs (slug, date, mode, status, rounds).
   - **Compare:** a placeholder naming the Phase 6 features.
5. **`scripts/smoke_web.sh`:**
   - Builds a sandbox with `make_sandbox.py` and sets `OFFER_READY_FAKE_MODELS=1`.
   - Launches the fake team in that root, starts the app with `REPO_ROOT` pointing at the sandbox, and curls every API route (including a full submit → done → download → cancel cycle), checking status codes and JSON shape.
   - Tears everything down. It never touches the real `profile/` or `jobs/`.

Parallel: after steps 1–3, the Profile, New job + Jobs, and Job pages can go to three subagents. Each gets the API contract and owns only its page folder.

## Verification

```bash
cd web && npm run lint && npm run build && cd ..
bash scripts/smoke_web.sh
```

## You do after

- Click through in a sandbox, so your real profile and jobs are never touched: `.venv/bin/python scripts/make_sandbox.py /tmp/or-ui`, then start `launch.py --fake` and `npm run dev`, both with `REPO_ROOT=/tmp/or-ui OFFER_READY_FAKE_MODELS=1`. Open `http://localhost:3000` in Windows and go through every flow: upload, draft facts, edit, approve, submit, watch, download DOCX, cancel a second job mid-run, check the Jobs list.
- Give Claude any layout or wording changes you want.

## Review checklist

- No route builds a shell string. Every script call uses `execFile` with an argument array.
- Slugs are validated, and the download route can't read outside the job folder (test `path=../../.env` and a bad slug in the smoke script).
- The app never talks to a worker pane. The only Herdr-facing actions are status (read) and submit/cancel (through the Python scripts).
- Start's disabled states all work and show their reason.
- Polling stops when a job is done or cancelled.
- The UI shows the review loop clearly enough to film (round, verdict, issues, revision).
- `smoke_web.sh` runs entirely in a sandbox root.

## Watch out for

- Next.js dev-server file watching on large folders: keep `jobs/` and `eval_data/` out of any watcher, and read them only in route handlers.
- Long model calls inside a request: always use background ops for draft facts, draft keywords, baselines and evaluation.
