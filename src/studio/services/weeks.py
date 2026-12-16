"""Week manifests (weekNN/week.yaml), artifact checks, PROGRESS.md parsing/updating, dashboard."""
from __future__ import annotations

import glob
import re
from datetime import date
from pathlib import Path

import yaml

from studio.config import REPO_ROOT, week_dir
from studio.db import DB

N_WEEKS = 12
PROGRESS = REPO_ROOT / "PROGRESS.md"


def load_manifest(n: int) -> dict:
    p = week_dir(n) / "week.yaml"
    data = yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else {"week": n, "title": f"Week {n}"}
    for k in ("start", "end"):
        if isinstance(data.get(k), date):
            data[k] = data[k].isoformat()
    data.setdefault("objectives", [])
    data.setdefault("materials", [])
    data.setdefault("exercises", [])
    data.setdefault("artifact", {"description": "", "files": [], "tests": []})
    data["artifact"].setdefault("files", [])
    data["artifact"].setdefault("tests", [])
    return data


def artifact_status(n: int, manifest: dict) -> list[dict]:
    out = []
    for pattern in manifest["artifact"]["files"]:
        matches = sorted(glob.glob(str(week_dir(n) / pattern)))
        out.append({"pattern": pattern, "present": bool(matches),
                    "paths": [Path(m).resolve().relative_to(REPO_ROOT).as_posix() for m in matches]})
    return out


def current_week(today: date | None = None) -> int:
    today = today or date.today()
    for n in range(1, N_WEEKS + 1):
        m = load_manifest(n)
        if m.get("start") and m.get("end") and m["start"] <= today.isoformat() <= m["end"]:
            return n
    first = load_manifest(1).get("start", "")
    return 1 if today.isoformat() < first else N_WEEKS


# --- PROGRESS.md --------------------------------------------------------------------------------
def _split_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def progress_rows(path: Path | None = None) -> dict[int, dict]:
    """Rows of the main 12-week table keyed by week number, as {header: cell}."""
    path = path or PROGRESS
    if not path.exists():
        return {}
    lines = path.read_text(encoding="utf-8").splitlines()
    rows: dict[int, dict] = {}
    header: list[str] | None = None
    for line in lines:
        if not line.startswith("|"):
            if header and rows:
                break  # end of the first table
            continue
        cells = _split_row(line)
        if header is None:
            header = cells
            continue
        if set("".join(cells)) <= set("-: "):
            continue
        if cells and cells[0].isdigit():
            rows[int(cells[0])] = dict(zip(header, cells))
    return rows


def signbridge_rows() -> list[dict]:
    if not PROGRESS.exists():
        return []
    text = PROGRESS.read_text(encoding="utf-8")
    i = text.find("## SignBridge")
    if i < 0:
        return []
    out, header = [], None
    for line in text[i:].splitlines()[1:]:
        if line.startswith("## "):
            break
        if not line.startswith("|"):
            continue
        cells = _split_row(line)
        if header is None:
            header = cells
        elif not set("".join(cells)) <= set("-: "):
            out.append(dict(zip(header, cells)))
    return out


def update_progress_row(n: int, updates: dict[str, str], apply: bool, path: Path | None = None) -> dict:
    """Set cells (by header name) on week n's row. Returns {before, after, diff}; writes only if apply."""
    path = path or PROGRESS
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    header = None
    for i, line in enumerate(lines):
        if not line.startswith("|"):
            if header is not None:
                break
            continue
        cells = _split_row(line)
        if header is None:
            header = cells
            continue
        if cells and cells[0] == str(n):
            new = list(cells)
            for k, v in updates.items():
                if k in header:
                    new[header.index(k)] = v.replace("|", "/")
            after = "| " + " | ".join(new) + " |" + ("\n" if line.endswith("\n") else "")
            before = line
            if apply:
                lines[i] = after
                path.write_text("".join(lines), encoding="utf-8")
            return {"before": before.rstrip("\n"), "after": after.rstrip("\n")}
    raise KeyError(f"week {n} row not found in PROGRESS.md")


def append_progress_log(entry: str) -> None:
    text = PROGRESS.read_text(encoding="utf-8")
    if not text.endswith("\n"):
        text += "\n"
    PROGRESS.write_text(text + f"- {date.today().isoformat()}: {entry}\n", encoding="utf-8")


# --- summaries -------------------------------------------------------------------------------------
def headline_result(n: int) -> str | None:
    """First table row of results/summary.md (if any) as a one-line headline."""
    p = week_dir(n) / "results" / "summary.md"
    if not p.exists():
        return None
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.startswith("|") and not set(line) <= set("|-: ") and "mean" not in line.lower() and "policy" not in line.lower():
            return re.sub(r"\s+", " ", line.strip("| ").replace("|", " · "))[:160]
    return None


def exercise_states(db: DB, n: int) -> dict[str, bool]:
    return {r["ex_id"]: bool(r["done"]) for r in db.all("SELECT ex_id, done FROM exercise_state WHERE week=?", (n,))}


def last_test_run(db: DB, n: int) -> dict | None:
    r = db.one("SELECT id, target, finished, passed, failed, errors, skipped, total FROM test_runs "
               "WHERE week=? AND finished IS NOT NULL ORDER BY started DESC LIMIT 1", (n,))
    return r


def last_results_by_test(db: DB, n: int) -> dict[str, dict]:
    """Most recent result per test node id across runs for week n."""
    import json
    out: dict[str, dict] = {}
    for r in db.all("SELECT results FROM test_runs WHERE week=? AND finished IS NOT NULL ORDER BY started ASC", (n,)):
        for t in json.loads(r["results"] or "[]"):
            out[t["nodeid"]] = t
    return out


def week_summary(db: DB, n: int) -> dict:
    m = load_manifest(n)
    arts = artifact_status(n, m)
    ex = exercise_states(db, n)
    prog = progress_rows().get(n, {})
    tests = last_results_by_test(db, n)
    n_pass = sum(1 for t in tests.values() if t["status"] == "passed")
    return {
        "week": n,
        "title": m.get("title"),
        "start": m.get("start"),
        "end": m.get("end"),
        "artifact": m["artifact"]["description"],
        "artifacts": arts,
        "artifacts_present": sum(a["present"] for a in arts),
        "artifacts_total": len(arts),
        "exercises_done": sum(1 for e in m["exercises"] if ex.get(e["id"])),
        "exercises_total": len(m["exercises"]),
        "tests_passed": n_pass,
        "tests_total": len(tests),
        "status": (prog.get("Status") or "todo").strip(),
        "done_on": prog.get("Done on", ""),
        "result": prog.get("Result", ""),
        "blockers": prog.get("Blockers", ""),
        "headline": headline_result(n),
    }


def completion_check(db: DB, n: int) -> dict:
    m = load_manifest(n)
    arts = artifact_status(n, m)
    missing = [a["pattern"] for a in arts if not a["present"]]
    tests = last_results_by_test(db, n)
    req = m["artifact"]["tests"]
    failing = [nid for nid, t in tests.items() if any(nid.startswith(r) for r in req) and t["status"] != "passed"]
    never_run = [r for r in req if not any(nid.startswith(r) for nid in tests)]
    reasons = []
    if missing:
        reasons.append("missing artifact files: " + ", ".join(missing))
    if never_run:
        reasons.append("tests never run: " + ", ".join(never_run))
    if failing:
        reasons.append(f"{len(failing)} required test(s) not passing")
    return {"ok": not reasons, "reasons": reasons}


def next_step(db: DB) -> dict:
    n = current_week()
    for k in range(1, n + 1):
        s = week_summary(db, k)
        if s["status"].lower() != "done":
            m = load_manifest(k)
            ex = exercise_states(db, k)
            for e in m["exercises"]:
                if not ex.get(e["id"]):
                    return {"week": k, "exercise": e["id"], "title": e["title"], "summary": e.get("summary", ""),
                            "where": e.get("where"), "overdue": k < n}
            return {"week": k, "exercise": None, "title": "Produce the week's artifact and mark it done",
                    "summary": m["artifact"]["description"], "where": None, "overdue": k < n}
    return {"week": n, "exercise": None, "title": "All caught up", "summary": "", "where": None, "overdue": False}
