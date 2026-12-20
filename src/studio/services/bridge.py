"""Studio <-> the Command Center hub.

The hub carries the plan on every device, so the progress that matters on the phone lives there:
    exercise_state (week, ex_id)        <-> progress/studio-uNN   {exercises: {E1: {done, at}}, updated}
    lesson_progress (track, n)          <-> lessonlog/<track>-<n> {status: started | done, updated}
    study_log ('prequiz', '<track>:<n>') <-> lessonlog/<track>-<n> {prequiz: [guess, ...], updated}
    study_log ('checks', '<track>:<n>')  <-> lessonlog/<track>-<n> {checks: [{q, a}], takeaway, confusion, updated}
    study_log ('reads', '<track>:<n>')   <-> lessonlog/<track>-<n> {reads: [{q, a}], updated} (the code questions)
Studio's own tables are the cache it reads from. Each change Studio makes is queued in hub_queue (in the
same SQLite file, so it survives a restart and a dropped connection) and written to the hub when it can be.
pull() brings the hub's changes in. Newer wins: per exercise by its "at", per lesson by "updated".
Bookmarks, highlights, chats, test runs and study time stay local.
"""
from __future__ import annotations

import json
import re
import threading
from datetime import datetime, timezone
from typing import Callable

from studio.db import DB

TO_HUB = {"in progress": "started", "done": "done"}  # "not started" says nothing worth sending
FROM_HUB = {"started": "in progress", "done": "done"}
OLD = datetime.min.replace(tzinfo=timezone.utc)


def ts(s) -> datetime:
    if not s:
        return OLD
    try:
        t = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return OLD
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def merge_newer(remote: dict, patch: dict) -> dict:
    """The hub doc with the patch applied where the patch is newer."""
    out = json.loads(json.dumps(remote or {}))
    newer = ts(patch.get("updated")) >= ts(out.get("updated"))
    for k, v in patch.items():
        if k == "exercises":
            ex = out.setdefault("exercises", {})
            for eid, e in v.items():
                if eid not in ex or ts(e.get("at")) >= ts(ex[eid].get("at")):
                    ex[eid] = e
        elif k == "updated":
            continue
        elif newer or k not in out:
            out[k] = v
    if newer:
        out["updated"] = patch.get("updated")
    return out


class Bridge:
    def __init__(self, db: DB, hub_factory: Callable | None = None, interval: float = 30.0):
        self.db, self._factory, self.interval = db, hub_factory, interval
        self.enabled = hub_factory is not None
        self.status = "off" if not self.enabled else "starting"
        self._hub = None
        self._lock = threading.Lock()
        self._wake, self._stop = threading.Event(), threading.Event()
        self._thread: threading.Thread | None = None
        db.run("CREATE TABLE IF NOT EXISTS hub_queue (id INTEGER PRIMARY KEY AUTOINCREMENT, path TEXT, patch TEXT, created TEXT)")

    # --- changes made in Studio -------------------------------------------------------------------------------
    def exercise_changed(self, week: int, ex_id: str, done: bool, at: str) -> None:
        item = f"studio-u{int(week):02d}"
        self._enqueue(f"progress/{item}", {"item": item, "exercises": {ex_id: {"done": bool(done), "at": at}}, "updated": at})

    def lesson_changed(self, track: str, n: int, status: str, at: str) -> None:
        if status in TO_HUB:
            self._enqueue(f"lessonlog/{track}-{n}", {"track": track, "n": n, "status": TO_HUB[status], "updated": at})

    def prequiz_changed(self, track: str, n: int, answers: list[str], at: str) -> None:
        self._enqueue(f"lessonlog/{track}-{n}", {"track": track, "n": n, "prequiz": list(answers), "updated": at})

    def log_changed(self, track: str, n: int, checks: list[dict], takeaway: str, confusion: str, at: str,
                    reads: list[dict] | None = None) -> None:
        patch = {"track": track, "n": n, "checks": [dict(c) for c in checks], "takeaway": takeaway,
                 "confusion": confusion, "updated": at}
        if reads is not None:
            patch["reads"] = [dict(c) for c in reads]
        self._enqueue(f"lessonlog/{track}-{n}", patch)

    def _enqueue(self, path: str, patch: dict) -> None:
        if not self.enabled:
            return
        self.db.run("INSERT INTO hub_queue(path, patch, created) VALUES(?,?,?)",
                    (path, json.dumps(patch), patch.get("updated", "")))
        self._wake.set()

    def pending(self) -> int:
        return self.db.one("SELECT COUNT(*) AS c FROM hub_queue")["c"]

    # --- talking to the hub -----------------------------------------------------------------------------------
    def _get_hub(self):
        if self._hub is None:
            self._hub = self._factory()
        return self._hub

    def _offline(self, e: Exception) -> None:
        self.status = f"offline: {e}"

    def flush(self) -> int:
        """Write queued changes to the hub, oldest first. Stops at the first failure. Returns how many went."""
        if not self.enabled:
            return 0
        sent = 0
        with self._lock:
            try:
                hub = self._get_hub()
                for row in self.db.all("SELECT * FROM hub_queue ORDER BY id"):
                    remote = hub.get(row["path"]) or {}
                    merged = merge_newer(remote, json.loads(row["patch"]))
                    if merged != remote:
                        hub.put(row["path"], merged)
                    self.db.run("DELETE FROM hub_queue WHERE id=?", (row["id"],))
                    sent += 1
                self.status = "ok"
            except Exception as e:  # noqa: BLE001  (HubError, or a network error the client did not wrap)
                self._offline(e)
        return sent

    def pull(self) -> dict:
        """Bring the hub's newer progress into Studio's tables. Returns how many rows changed."""
        n = {"exercises": 0, "lessons": 0, "prequiz": 0, "logs": 0}
        if not self.enabled:
            return n
        with self._lock:
            try:
                hub = self._get_hub()
                progress, logs = hub.list("progress"), hub.list("lessonlog")
            except Exception as e:  # noqa: BLE001
                self._offline(e)
                return n
            for path, doc in progress.items():
                m = re.fullmatch(r"progress/studio-u(\d+)", path)
                if not m:
                    continue
                week = int(m.group(1))
                for eid, e in (doc.get("exercises") or {}).items():
                    cur = self.db.one("SELECT * FROM exercise_state WHERE week=? AND ex_id=?", (week, eid))
                    if cur is None or (ts(e.get("at")) > ts(cur["updated"]) and bool(cur["done"]) != bool(e.get("done"))):
                        self.db.run("INSERT INTO exercise_state(week, ex_id, done, updated) VALUES(?,?,?,?) "
                                    "ON CONFLICT(week, ex_id) DO UPDATE SET done=excluded.done, updated=excluded.updated",
                                    (week, eid, int(bool(e.get("done"))), e.get("at") or ""))
                        n["exercises"] += 1
            for doc in logs.values():
                track, num, when = doc.get("track"), doc.get("n"), doc.get("updated")
                if not track or num is None:
                    continue
                status = FROM_HUB.get(doc.get("status") or "")
                cur = self.db.one("SELECT * FROM lesson_progress WHERE track=? AND n=?", (track, num))
                if status and (cur is None or (ts(when) > ts(cur["updated"]) and cur["status"] != status)):
                    self.db.run("INSERT INTO lesson_progress(track, n, status, conv_id, updated) VALUES(?,?,?,?,?) "
                                "ON CONFLICT(track, n) DO UPDATE SET status=excluded.status, updated=excluded.updated",
                                (track, num, status, None, when or ""))
                    n["lessons"] += 1
                guesses = doc.get("prequiz") or []
                if any(str(g).strip() for g in guesses):
                    ref = f"{track}:{num}"
                    q = self.db.one("SELECT * FROM study_log WHERE kind='prequiz' AND ref=?", (ref,))
                    quiz = json.dumps([str(g)[:2000] for g in guesses])
                    if q is None or (ts(when) > ts(q["updated"]) and q["quiz"] != quiz):
                        self.db.run("INSERT INTO study_log(kind, ref, status, takeaway, confusion, quiz, updated) "
                                    "VALUES('prequiz',?,'done',NULL,NULL,?,?) ON CONFLICT(kind, ref) DO UPDATE SET "
                                    "status='done', quiz=excluded.quiz, updated=excluded.updated", (ref, quiz, when or ""))
                        n["prequiz"] += 1
                checks = doc.get("checks") or []
                if checks or doc.get("takeaway") or doc.get("confusion"):
                    ref = f"{track}:{num}"
                    answers = json.dumps([str((c or {}).get("a", ""))[:2000] for c in checks])
                    row = (str(doc.get("takeaway") or "")[:2000], str(doc.get("confusion") or "")[:2000], answers)
                    q = self.db.one("SELECT * FROM study_log WHERE kind='checks' AND ref=?", (ref,))
                    if q is None or (ts(when) > ts(q["updated"]) and (q["takeaway"], q["confusion"], q["quiz"]) != row):
                        self.db.run("INSERT INTO study_log(kind, ref, status, takeaway, confusion, quiz, updated) "
                                    "VALUES('checks',?,'done',?,?,?,?) ON CONFLICT(kind, ref) DO UPDATE SET "
                                    "takeaway=excluded.takeaway, confusion=excluded.confusion, quiz=excluded.quiz, "
                                    "updated=excluded.updated", (ref, *row, when or ""))
                        n["logs"] += 1
                reads = doc.get("reads") or []
                if reads:
                    ref = f"{track}:{num}"
                    answers = json.dumps([str((c or {}).get("a", ""))[:2000] for c in reads])
                    q = self.db.one("SELECT * FROM study_log WHERE kind='reads' AND ref=?", (ref,))
                    if q is None or (ts(when) > ts(q["updated"]) and q["quiz"] != answers):
                        self.db.run("INSERT INTO study_log(kind, ref, status, quiz, updated) VALUES('reads',?,'done',?,?) "
                                    "ON CONFLICT(kind, ref) DO UPDATE SET quiz=excluded.quiz, updated=excluded.updated",
                                    (ref, answers, when or ""))
                        n["logs"] += 1
            self.status = "ok"
        return n

    # --- in the background while Studio runs --------------------------------------------------------------------
    def start(self) -> None:
        if not self.enabled or not self.interval or self._thread:
            return
        self._thread = threading.Thread(target=self._run, name="hub-bridge", daemon=True)
        self._thread.start()

    def _run(self) -> None:
        while not self._stop.is_set():
            self.flush()
            self.pull()
            self._wake.wait(self.interval)
            self._wake.clear()

    def stop(self) -> None:
        self._stop.set()
        self._wake.set()
        if self._thread:
            self._thread.join(timeout=5)
            self._thread = None


def serve_hub_factory():
    """The hub connection `studio serve` uses: none for test databases (STUDIO_DB), with STUDIO_HUB=off, or
    without the Command Center .env. The .env is read when the bridge first connects, never printed."""
    import os

    from studio.services.hub import Hub, env_path

    if os.environ.get("STUDIO_DB") or os.environ.get("STUDIO_HUB", "").lower() == "off" or not env_path().exists():
        return None
    return Hub.from_env
