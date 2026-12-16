"""Evaluation sessions on top of manip.eval.TrialLog: fixed n, append-only, 10 s undo of a mis-click."""
from __future__ import annotations

import csv
import json
import time
import uuid
from pathlib import Path

import yaml

from manip.eval.report import compare_rows, summary_rows
from manip.eval.stats import wilson_ci
from manip.eval.trials import ENVS, FIELDS, TrialLog, load_trials
from studio.config import REPO_ROOT, week_dir
from studio.db import DB, now_iso

UNDO_WINDOW_S = 10.0


def find_logs() -> list[dict]:
    """Every trial CSV in the repo (weekNN/results/*trials*.csv, signbridge/**/trials*.csv)."""
    out = []
    for p in sorted(list(REPO_ROOT.glob("week*/results/*trials*.csv")) + list(REPO_ROOT.glob("signbridge/**/trials*.csv"))):
        try:
            rows = load_trials(p)
        except Exception as e:  # noqa: BLE001
            out.append({"path": p.relative_to(REPO_ROOT).as_posix(), "rows": 0, "error": str(e)})
            continue
        out.append({"path": p.relative_to(REPO_ROOT).as_posix(), "rows": len(rows),
                    "policies": sorted({r["policy"] for r in rows}), "tasks": sorted({r["task"] for r in rows})})
    return out


def summarize(paths: list[str], metric: str = "success") -> dict:
    rows = load_trials(*[REPO_ROOT / p for p in paths])
    return {"rows": summary_rows(rows, metric), "policies": sorted({r["policy"] for r in rows})}


def compare(paths: list[str], a: str, b: str, metric: str = "success", seed: int = 0) -> list[dict]:
    rows = load_trials(*[REPO_ROOT / p for p in paths])
    return compare_rows(rows, a, b, metric, seed=seed)


def load_positions(rel_path: str | None) -> list[dict]:
    """eval_positions.yaml: a list of {id, label?, photo?} or plain strings."""
    if not rel_path:
        return []
    p = REPO_ROOT / rel_path
    if not p.exists():
        raise FileNotFoundError(rel_path)
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or []
    if isinstance(data, dict):
        data = data.get("positions", [])
    out = []
    for i, item in enumerate(data):
        if isinstance(item, dict):
            out.append({"id": item.get("id", i), "label": item.get("label", str(item.get("id", i))),
                        "photo": item.get("photo")})
        else:
            out.append({"id": i, "label": str(item), "photo": None})
    return out


class EvalSessions:
    def __init__(self, db: DB):
        self.db = db

    def create(self, week: int, policy: str, task: str, env: str, n: int, csv_path: str | None = None,
               positions_path: str | None = None) -> dict:
        if env not in ENVS:
            raise ValueError(f"env must be one of {ENVS}")
        if not (1 <= n <= 1000):
            raise ValueError("n must be between 1 and 1000")
        if not policy.strip() or not task.strip():
            raise ValueError("policy and task are required")
        rel = csv_path or (week_dir(week) / "results" / "trials.csv").relative_to(REPO_ROOT).as_posix()
        path = (REPO_ROOT / rel).resolve()
        if REPO_ROOT not in path.parents:
            raise ValueError("csv path must be inside the repo")
        existing = load_trials(path) if path.exists() else []
        clash = [r for r in existing if r["policy"] == policy and r["task"] == task and r["env"] == env]
        if clash:
            raise ValueError(f"{len(clash)} trials already logged for {policy}/{task}/{env} in {rel}. "
                             "Use a different policy name (e.g. add a version) — never top up an existing run.")
        positions = load_positions(positions_path)
        if positions and len(positions) != n:
            raise ValueError(f"positions file has {len(positions)} entries but n = {n}")
        sid = f"{policy}-{uuid.uuid4().hex[:6]}"
        self.db.run("INSERT INTO trial_sessions(id, week, policy, task, env, n, csv_path, positions, created, last_trial) "
                    "VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (sid, week, policy.strip(), task.strip(), env, n, rel, json.dumps(positions), now_iso(), -1))
        return self.get(sid)

    def get(self, sid: str) -> dict:
        s = self.db.one("SELECT * FROM trial_sessions WHERE id=?", (sid,))
        if not s:
            raise KeyError(sid)
        s["positions"] = json.loads(s["positions"] or "[]")
        path = REPO_ROOT / s["csv_path"]
        trials = [r for r in (load_trials(path) if path.exists() else []) if r["run_id"] == sid]
        k = sum(r["success"] for r in trials)
        fa = sum(r["false_action"] for r in trials)
        done = len(trials)
        lo, hi = wilson_ci(k, done) if done else (0.0, 1.0)
        s.update({"trials": trials, "done": done, "k": k, "false_actions": fa, "ci": [lo, hi],
                  "finished": s["finished"] or (now_iso() if done >= s["n"] else None),
                  "can_undo": bool(s["last_append"]) and time.time() - float(s["last_append"]) < UNDO_WINDOW_S})
        return s

    def list(self) -> list[dict]:
        out = []
        for r in self.db.all("SELECT id FROM trial_sessions ORDER BY created DESC LIMIT 100"):
            try:
                g = self.get(r["id"])
                g.pop("trials", None)
                out.append(g)
            except Exception:  # noqa: BLE001
                continue
        return out

    def record(self, sid: str, success: bool, false_action: bool = False, notes: str = "") -> dict:
        s = self.get(sid)
        if s["done"] >= s["n"]:
            raise ValueError(f"session complete: {s['n']} trials were fixed in advance")
        trial = s["done"]
        TrialLog(REPO_ROOT / s["csv_path"]).append(
            run_id=sid, policy=s["policy"], task=s["task"], env=s["env"], trial=trial,
            success=success, false_action=false_action, notes=notes,
            seed=s["positions"][trial]["id"] if s["positions"] else "")
        self.db.run("UPDATE trial_sessions SET last_trial=?, last_append=?, finished=? WHERE id=?",
                    (trial, str(time.time()), now_iso() if trial + 1 >= s["n"] else None, sid))
        return self.get(sid)

    def undo(self, sid: str) -> dict:
        """Remove this session's last row if it was written < 10 s ago (mis-click correction)."""
        s = self.get(sid)
        if not s["can_undo"]:
            raise ValueError("undo is only possible within 10 s of the last trial")
        path = REPO_ROOT / s["csv_path"]
        with path.open(newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        if not rows or rows[-1]["run_id"] != sid or int(rows[-1]["trial"]) != s["last_trial"]:
            raise ValueError("the last row in the CSV is not this session's last trial; not undoing")
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows[:-1])
        self.db.run("UPDATE trial_sessions SET last_trial=?, last_append=NULL, finished=NULL WHERE id=?",
                    (s["last_trial"] - 1, sid))
        return self.get(sid)

    def delete_empty(self, sid: str) -> None:
        s = self.get(sid)
        if s["done"]:
            raise ValueError("a session with logged trials can't be deleted — the CSV is the record")
        self.db.run("DELETE FROM trial_sessions WHERE id=?", (sid,))


def export_comparison(paths: list[str], a: str, b: str, out_rel: str, metric: str = "success") -> str:
    from manip.eval.report import compare_table, summary_table

    rows = load_trials(*[REPO_ROOT / p for p in paths])
    text = "\n".join([
        f"# Comparison: {a} vs {b}", "",
        f"Sources: {', '.join(f'`{p}`' for p in paths)} · metric: {metric}", "",
        "## Summary", "", summary_table(rows, metric), "",
        "## Comparison", "", compare_table(rows, a, b, metric), "",
        "## Interpretation", "", "_Write 5 sentences. Say whether the CI excludes 0._", "",
    ])
    out = (REPO_ROOT / out_rel).resolve()
    if REPO_ROOT not in out.parents:
        raise ValueError("output must be inside the repo")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    return out.relative_to(REPO_ROOT).as_posix()


def preflight(path: str, strict: bool = False) -> dict:
    from manip.v100.preflight import scan

    p = Path(path)
    if not p.is_absolute():
        p = REPO_ROOT / p
    if not p.exists():
        raise FileNotFoundError(str(p))
    findings = scan([p], strict=strict)
    return {
        "path": str(p),
        "findings": [{"path": str(f.path), "line": f.line, "rule": f.rule, "severity": f.severity,
                      "message": f.message, "text": f.text.strip()[:240]} for f in findings],
        "errors": sum(f.severity == "ERROR" for f in findings),
        "review": sum(f.severity == "REVIEW" for f in findings),
    }
