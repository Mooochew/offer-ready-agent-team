"""Print the team's online status as JSON (used by the web app's header badge).

  team_status.py

Online means every pane in .herdr/panes.json exists and its agent is idle, working or done
(fake panes report through their status files). Herdr is reached only through herdr_client.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).absolute().parent))

import herdr_client  # noqa: E402

ONLINE_STATUSES = {"idle", "working", "done"}


def team_status() -> dict:
    panes = herdr_client.load_panes()
    if not panes:
        return {"online": False, "reason": "team not launched", "backend": herdr_client.backend_name(), "panes": {}}

    report = {}
    for role, info in panes.get("panes", {}).items():
        try:
            status = herdr_client.pane_status(info["pane_id"])
        except herdr_client.HerdrError as error:
            status = f"error: {error}"
        report[role] = {"pane_id": info["pane_id"], "kind": info.get("kind"), "status": status}

    offline = [role for role, info in report.items() if info["status"] not in ONLINE_STATUSES]
    return {
        "online": not offline,
        "reason": "" if not offline else "not ready: " + ", ".join(f"{role} ({report[role]['status']})" for role in offline),
        "backend": panes.get("backend"),
        "panes": report,
    }


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description="Print the team's online status as JSON.").parse_args(argv)
    print(json.dumps(team_status()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
