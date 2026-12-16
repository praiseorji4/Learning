"""Run pytest for a week (or one file/test) in a subprocess, stream output, parse JUnit XML, classify failures."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

from studio.bus import EventBus
from studio.config import REPO_ROOT, week_dir
from studio.db import DB, now_iso

TODO_RE = re.compile(r"NotImplementedError: TODO\((week\d+)\): ([\w_]+)")


def classify(status: str, message: str, text: str, file: str) -> dict:
    """Turn a raw pytest outcome into a readable explanation."""
    blob = f"{message}\n{text}"
    if status == "passed":
        return {"kind": "pass", "hint": "Passing."}
    if status == "skipped":
        return {"kind": "skip", "hint": message or "Skipped."}
    m = TODO_RE.search(blob)
    if m:
        fname = Path(file).name if file else "your code"
        target = {"test_w01_transforms.py": "transforms.py", "test_w01_fk.py": "fk.py"}.get(fname, fname)
        return {"kind": "todo", "hint": f"Not started yet: implement `{m.group(2)}` in {target}."}
    if re.search(r"DH_TABLE has 0 rows|is still None \(TODO\)", blob):
        return {"kind": "todo", "hint": (message or "").splitlines()[0].replace("AssertionError: ", "")[:300]}
    if "Add >= 3 hand-computed" in blob:
        return {"kind": "todo", "hint": "Add at least 3 hand-computed (q, position) cases to HAND_CASES in test_w01_fk.py."}
    if re.search(r"SyntaxError|IndentationError", blob):
        line = re.search(r'File "([^"]+)", line (\d+)', blob)
        where = f" ({Path(line.group(1)).name}, line {line.group(2)})" if line else ""
        return {"kind": "error", "hint": f"Your file has a syntax error{where}. Fix it and re-run."}
    if re.search(r"ImportError|ModuleNotFoundError", blob):
        return {"kind": "error", "hint": "An import failed — check names you import and that the file is saved."}
    if status == "error":
        return {"kind": "error", "hint": (message or "The test could not run.").splitlines()[0][:300]}
    first = (message or "").splitlines()[0] if message else ""
    first = re.sub(r"^AssertionError:\s*", "", first)
    return {"kind": "fail", "hint": first[:300] or "Assertion failed — see details."}


def parse_junit(path: Path) -> list[dict]:
    root = ET.parse(path).getroot()
    out = []
    for tc in root.iter("testcase"):
        file = tc.attrib.get("file", "")
        cls = tc.attrib.get("classname", "")
        name = tc.attrib.get("name", "")
        if file:
            nodeid = f"{file.replace(os.sep, '/')}::{name}"
        else:
            nodeid = f"{cls.replace('.', '/')}.py::{name}" if cls else name
        status, message, text = "passed", "", ""
        for tag in ("failure", "error", "skipped"):
            el = tc.find(tag)
            if el is not None:
                status = {"failure": "failed", "error": "error", "skipped": "skipped"}[tag]
                message = el.attrib.get("message", "")
                text = (el.text or "")[-4000:]
                break
        c = classify(status, message, text, file)
        out.append({"nodeid": nodeid, "file": file, "name": name, "status": status,
                    "time": float(tc.attrib.get("time", 0) or 0), "message": message[:2000],
                    "details": text, **c})
    return out


class TestRunner:
    def __init__(self, db: DB, bus: EventBus):
        self.db, self.bus = db, bus
        self._lock = threading.Lock()
        self._running: dict[str, subprocess.Popen] = {}
        self._watchers: dict[int, threading.Event] = {}

    # --- running ---------------------------------------------------------------------------------
    def targets_for(self, week: int, target: str | None) -> list[str]:
        if target:
            return [target]
        d = week_dir(week)
        files = sorted(p.relative_to(REPO_ROOT).as_posix() for p in d.rglob("test_*.py") if "__pycache__" not in p.parts)
        return files

    def start(self, week: int, target: str | None = None) -> dict:
        targets = self.targets_for(week, target)
        run_id = uuid.uuid4().hex[:12]
        self.db.run("INSERT INTO test_runs(id, week, target, started) VALUES(?,?,?,?)",
                    (run_id, week, target or f"week{week:02d}", now_iso()))
        if not targets:
            self._finish(run_id, week, [], "No tests in this week yet.\n")
            return {"run_id": run_id, "targets": []}
        threading.Thread(target=self._run, args=(run_id, week, targets), daemon=True).start()
        return {"run_id": run_id, "targets": targets}

    def _run(self, run_id: str, week: int, targets: list[str]) -> None:
        tmp = Path(tempfile.mkdtemp(prefix="studio-pytest-")) / "junit.xml"
        cmd = [sys.executable, "-m", "pytest", *targets, "-q", "-rN", "--color=no", "-p", "no:cacheprovider",
               f"--junitxml={tmp}", "-o", "junit_family=xunit1"]
        self.bus.publish("tests", {"run_id": run_id, "week": week, "event": "start", "targets": targets})
        env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"}
        log = []
        try:
            proc = subprocess.Popen(cmd, cwd=REPO_ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    stdin=subprocess.DEVNULL, text=True, encoding="utf-8", errors="replace", env=env,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            with self._lock:
                self._running[run_id] = proc
            for line in proc.stdout:  # type: ignore[union-attr]
                log.append(line)
                self.bus.publish("tests", {"run_id": run_id, "week": week, "event": "line", "line": line.rstrip("\n")})
            proc.wait(timeout=600)
        except Exception as e:  # noqa: BLE001
            log.append(f"\n[studio] failed to run pytest: {e}\n")
        finally:
            with self._lock:
                self._running.pop(run_id, None)
        results = parse_junit(tmp) if tmp.exists() else []
        self._finish(run_id, week, results, "".join(log))

    def _finish(self, run_id: str, week: int, results: list[dict], log: str) -> None:
        counts = {s: sum(1 for r in results if r["status"] == s) for s in ("passed", "failed", "error", "skipped")}
        self.db.run("UPDATE test_runs SET finished=?, passed=?, failed=?, errors=?, skipped=?, total=?, results=? WHERE id=?",
                    (now_iso(), counts["passed"], counts["failed"], counts["error"], counts["skipped"], len(results),
                     json.dumps(results), run_id))
        self.bus.publish("tests", {"run_id": run_id, "week": week, "event": "done", "counts": counts,
                                   "total": len(results), "results": results, "log_tail": log[-6000:]})

    def stop(self, run_id: str) -> bool:
        with self._lock:
            p = self._running.get(run_id)
        if p:
            p.kill()
            return True
        return False

    def get(self, run_id: str) -> dict | None:
        r = self.db.one("SELECT * FROM test_runs WHERE id=?", (run_id,))
        if r:
            r["results"] = json.loads(r["results"] or "[]")
        return r

    def history(self, week: int, limit: int = 50) -> list[dict]:
        return self.db.all("SELECT id, target, started, finished, passed, failed, errors, skipped, total FROM test_runs "
                           "WHERE week=? AND finished IS NOT NULL ORDER BY started DESC LIMIT ?", (week, limit))

    # --- watch mode ------------------------------------------------------------------------------
    def set_watch(self, week: int, on: bool) -> bool:
        if on and week not in self._watchers:
            ev = threading.Event()
            self._watchers[week] = ev
            threading.Thread(target=self._watch, args=(week, ev), daemon=True).start()
        elif not on and week in self._watchers:
            self._watchers.pop(week).set()
        return week in self._watchers

    def watching(self) -> list[int]:
        return sorted(self._watchers)

    def _watch(self, week: int, stop: threading.Event) -> None:
        from watchfiles import watch

        code = week_dir(week) / "code"
        if not code.exists():
            return
        for changes in watch(code, stop_event=stop, debounce=500, raise_interrupt=False,
                             watch_filter=lambda _c, p: p.endswith(".py")):
            if stop.is_set():
                break
            self.bus.publish("tests", {"week": week, "event": "watch-trigger",
                                       "files": sorted({Path(p).name for _, p in changes})})
            self.start(week)
