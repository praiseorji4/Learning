"""SQLite store for app-only state (.studio/studio.db). Repo files remain the source of truth."""
from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS exercise_state (
  week INTEGER, ex_id TEXT, done INTEGER, updated TEXT, PRIMARY KEY (week, ex_id));
CREATE TABLE IF NOT EXISTS reading_pos (book TEXT PRIMARY KEY, page INTEGER, zoom REAL, updated TEXT);
CREATE TABLE IF NOT EXISTS bookmarks (
  id INTEGER PRIMARY KEY AUTOINCREMENT, book TEXT, page INTEGER, label TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS highlights (
  id INTEGER PRIMARY KEY AUTOINCREMENT, book TEXT, page INTEGER, rects TEXT, text TEXT, color TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS test_runs (
  id TEXT PRIMARY KEY, week INTEGER, target TEXT, started TEXT, finished TEXT,
  passed INTEGER, failed INTEGER, errors INTEGER, skipped INTEGER, total INTEGER, results TEXT);
CREATE TABLE IF NOT EXISTS study_time (day TEXT PRIMARY KEY, seconds INTEGER);
CREATE TABLE IF NOT EXISTS tutor_conversations (
  id TEXT PRIMARY KEY, week INTEGER, title TEXT, claude_session_id TEXT, created TEXT, updated TEXT);
CREATE TABLE IF NOT EXISTS tutor_messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT, conv_id TEXT, role TEXT, content TEXT, meta TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS lesson_state (n INTEGER PRIMARY KEY, status TEXT, conv_id TEXT, updated TEXT);
CREATE TABLE IF NOT EXISTS lesson_progress (
  track TEXT, n INTEGER, status TEXT, conv_id TEXT, updated TEXT, PRIMARY KEY (track, n));
CREATE TABLE IF NOT EXISTS study_log (
  kind TEXT, ref TEXT, status TEXT, takeaway TEXT, confusion TEXT, quiz TEXT, updated TEXT,
  PRIMARY KEY (kind, ref));
CREATE TABLE IF NOT EXISTS trial_sessions (
  id TEXT PRIMARY KEY, week INTEGER, policy TEXT, task TEXT, env TEXT, n INTEGER, csv_path TEXT,
  positions TEXT, created TEXT, finished TEXT, last_trial INTEGER, last_append TEXT);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class DB:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        with self._lock:
            self._conn.executescript(SCHEMA)
            self._migrate()

    def _migrate(self) -> None:
        """Additive migrations for databases created by earlier versions."""
        cols = {r[1] for r in self._conn.execute("PRAGMA table_info(tutor_conversations)")}
        if "kind" not in cols:
            self._conn.execute("ALTER TABLE tutor_conversations ADD COLUMN kind TEXT DEFAULT 'chat'")
        if "lesson" not in cols:
            self._conn.execute("ALTER TABLE tutor_conversations ADD COLUMN lesson INTEGER")
        if "track" not in cols:
            # lessons now come in tracks; every lesson conversation so far was a CS223A one
            self._conn.execute("ALTER TABLE tutor_conversations ADD COLUMN track TEXT")
            self._conn.execute("UPDATE tutor_conversations SET track='cs223a' WHERE kind='lesson'")
        # lesson_state (CS223A only) became lesson_progress (one row per track and lesson). Copy once;
        # the old table is left as it was, so an older version of the app still finds its rows.
        if not self._conn.execute("SELECT 1 FROM lesson_progress LIMIT 1").fetchone():
            self._conn.execute("INSERT INTO lesson_progress(track, n, status, conv_id, updated) "
                               "SELECT 'cs223a', n, status, conv_id, updated FROM lesson_state")

    @contextmanager
    def tx(self):
        with self._lock:
            self._conn.execute("BEGIN")
            try:
                yield self._conn
                self._conn.execute("COMMIT")
            except Exception:
                self._conn.execute("ROLLBACK")
                raise

    def all(self, sql: str, args: tuple = ()) -> list[dict]:
        with self._lock:
            return [dict(r) for r in self._conn.execute(sql, args).fetchall()]

    def one(self, sql: str, args: tuple = ()) -> dict | None:
        with self._lock:
            r = self._conn.execute(sql, args).fetchone()
            return dict(r) if r else None

    def run(self, sql: str, args: tuple = ()) -> int:
        with self._lock:
            cur = self._conn.execute(sql, args)
            return cur.lastrowid

    # --- small typed helpers -------------------------------------------------
    def kv_get(self, key: str, default=None):
        r = self.one("SELECT value FROM kv WHERE key=?", (key,))
        return json.loads(r["value"]) if r else default

    def kv_set(self, key: str, value) -> None:
        self.run("INSERT INTO kv(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                 (key, json.dumps(value)))

    def close(self) -> None:
        with self._lock:
            self._conn.close()
