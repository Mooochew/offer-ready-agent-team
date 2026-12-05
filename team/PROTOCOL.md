# Team protocol

Every Offer Ready agent follows these rules. They override any other instructions file in this repo.

1. **Your task file is your whole brief.** You are dispatched with one line naming a task file, `jobs/<slug>/tasks/<ID>-<role>.md`. Paths in a task file are relative to that job folder, `jobs/<slug>/`.
2. **Read only your task's `inputs`,** plus `team/PROTOCOL.md`, your role file in `team/roles/`, and `team/templates/`. Never open other jobs, `eval_data/`, `baseline/`, `eval/` or the repo's own `profile/`.
3. **Write only your own folder:** `outputs/<your role>/` for authors and `reviews/` for reviewers. The Career Manager alone writes `tasks/`, `final/` and `summary.md`, and only through the scripts.
4. **Start and finish through `task.py`.** The first command you run is `python scripts/task.py --job <slug> start <ID>`, and the last is `python scripts/task.py --job <slug> done <ID>`. If you cannot finish, run `python scripts/task.py --job <slug> block <ID> --reason "<why>"` instead. Never edit a task file's front matter by hand.
5. **Counts and limits come from `request.md`** (its `counts:` block), never from memory or examples.
6. **Never call `herdr`, and never ask for a permission escalation.** If a command is refused, block the task with the reason.
7. **Change logs and gaps go in `outputs/<your role>/changelog.md`,** never inside a deliverable. A gap is something the job needs that the fact bank does not support: log it as `GAP: <what> (<why it matters>)`.
8. **Claim only what `profile/fact_bank.md` supports,** and cite it as `[F##]`. Never invent metrics, titles, tools, dates, employers or outcomes.
9. **Run commands from the repo root with `python scripts/...`,** one command per call, and make them non-interactive. Never chain commands with `;`, `&&`, `cd` or loops: anything that isn't a plain `python scripts/...` (or `pytest ...`) call is refused, and so is a file write outside `jobs/<slug>/`. Read files with your file-reading tool, not `cat`, and write them with your file-editing tool as UTF-8, never through shell redirection or PowerShell `Set-Content`/`Out-File`. Don't install packages.
10. **Finish your turn after `task.py done`.** Do not start other tasks. The board tells the Career Manager.
