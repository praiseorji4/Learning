"""Append-only CSV log of evaluation trials.

One row per trial. Fix the trial count *before* running and log every trial,
including aborted ones (log them as failures with a note) - no silent re-runs.

    log = TrialLog("week05/results/trials.csv")
    log.append(run_id="act-v1", policy="ACT", task="pick_cube", env="real",
               trial=3, success=1, false_action=0, notes="slight regrasp")
"""
from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path

FIELDS = ("ts", "run_id", "policy", "task", "env", "trial", "seed", "success", "false_action", "notes")
ENVS = ("real", "sim", "twin")


class TrialLog:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def append(
        self,
        *,
        run_id: str,
        policy: str,
        task: str,
        env: str,
        trial: int,
        success: int | bool,
        false_action: int | bool = 0,
        seed: int | str = "",
        notes: str = "",
    ) -> dict:
        if env not in ENVS:
            raise ValueError(f"env must be one of {ENVS}, got {env!r}")
        row = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "run_id": run_id,
            "policy": policy,
            "task": task,
            "env": env,
            "trial": int(trial),
            "seed": seed,
            "success": int(bool(success)),
            "false_action": int(bool(false_action)),
            "notes": notes,
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        new = not self.path.exists() or self.path.stat().st_size == 0
        with self.path.open("a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            if new:
                w.writeheader()
            w.writerow(row)
        return row


def load_trials(*paths: str | Path) -> list[dict]:
    rows: list[dict] = []
    for p in paths:
        with Path(p).open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                r["trial"] = int(r["trial"])
                r["success"] = int(r["success"])
                r["false_action"] = int(r.get("false_action") or 0)
                rows.append(r)
    return rows
