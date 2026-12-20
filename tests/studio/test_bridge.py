"""The Studio <-> hub bridge: Studio's progress tables are a cache of the hub, and Studio's changes go through
to it, queued while the hub can't be reached. Newer wins, per exercise and per lesson."""
import json

import pytest
from fastapi.testclient import TestClient

from studio.app import create_app
from studio.db import DB
from studio.services.bridge import Bridge
from studio.services.hub import HubError

TOKEN = "test-token"


class FakeHub:
    def __init__(self, docs=None):
        self.docs = {k: json.loads(json.dumps(v)) for k, v in (docs or {}).items()}
        self.down = False
        self.puts = []

    def _check(self):
        if self.down:
            raise HubError("could not reach the hub: offline")

    def get(self, path):
        self._check()
        return json.loads(json.dumps(self.docs[path])) if path in self.docs else None

    def list(self, coll):
        self._check()
        return {p: json.loads(json.dumps(d)) for p, d in self.docs.items() if p.split("/")[0] == coll}

    def put(self, path, data):
        self._check()
        self.puts.append(path)
        self.docs[path] = json.loads(json.dumps(data))


@pytest.fixture()
def db(tmp_path):
    return DB(tmp_path / "studio.db")


@pytest.fixture()
def hub():
    return FakeHub()


@pytest.fixture()
def bridge(db, hub):
    return Bridge(db, lambda: hub, interval=0)


def ex_row(db, week, ex):
    return db.one("SELECT * FROM exercise_state WHERE week=? AND ex_id=?", (week, ex))


def test_a_tick_in_studio_reaches_the_hub_without_touching_other_ticks(bridge, hub):
    hub.docs["progress/studio-u01"] = {"item": "studio-u01", "exercises": {"E2": {"done": True, "at": "2026-12-20T10:00:00Z"}},
                                       "updated": "2026-12-20T10:00:00Z"}
    bridge.exercise_changed(1, "E1", True, "2026-12-21T09:00:00+00:00")
    assert bridge.flush() == 1
    ex = hub.docs["progress/studio-u01"]["exercises"]
    assert ex["E1"]["done"] is True and ex["E2"]["done"] is True
    assert hub.docs["progress/studio-u01"]["updated"] == "2026-12-21T09:00:00+00:00"


def test_a_first_tick_creates_the_progress_doc(bridge, hub):
    bridge.exercise_changed(3, "E1", True, "2026-12-21T09:00:00+00:00")
    bridge.flush()
    assert hub.docs["progress/studio-u03"]["item"] == "studio-u03"


def test_ticks_made_offline_wait_in_the_queue_and_survive_a_restart(db, hub):
    hub.down = True
    Bridge(db, lambda: hub, interval=0).exercise_changed(1, "E1", True, "2026-12-21T09:00:00+00:00")
    b = Bridge(db, lambda: hub, interval=0)
    assert b.flush() == 0 and b.pending() == 1 and b.status.startswith("offline")
    hub.down = False
    assert Bridge(db, lambda: hub, interval=0).flush() == 1
    assert hub.docs["progress/studio-u01"]["exercises"]["E1"]["done"] is True
    assert Bridge(db, lambda: hub, interval=0).pending() == 0


def test_an_older_queued_tick_never_undoes_a_newer_one_from_the_phone(bridge, hub):
    bridge.exercise_changed(1, "E1", True, "2026-12-21T09:00:00+00:00")  # queued while offline
    # as the hub writes it (hub/js/app.js exercise-tick)
    hub.docs["progress/studio-u01"] = {"item": "studio-u01", "exercises": {"E1": {"done": False, "at": "2026-12-21T12:00:00.000Z"}}, "updated": "2026-12-21T12:00:00.000Z"}
    bridge.flush()
    assert hub.docs["progress/studio-u01"]["exercises"]["E1"]["done"] is False
    assert hub.puts == []  # nothing newer to write


def test_pull_fills_studio_from_the_hub(bridge, hub, db):
    hub.docs.update({
        "progress/studio-u01": {"exercises": {"E1": {"done": True, "at": "2026-12-21T12:00:00.000Z"}, "E4a": {"done": False, "at": "2026-12-21T12:01:00.000Z"}}},
        "lessonlog/cs223a-2": {"track": "cs223a", "n": 2, "status": "done", "prequiz": ["Anticlockwise", "y"], "updated": "2026-12-21T13:00:00.000Z"},
        "lessonlog/cs223a-3": {"track": "cs223a", "n": 3, "status": "started", "updated": "2026-12-21T14:00:00.000Z"},
        "progress/sim-revh": {"exercises": {"E1": {"done": True, "at": "2026-12-21T12:00:00.000Z"}}},  # not a Studio week
    })
    r = bridge.pull()
    assert ex_row(db, 1, "E1")["done"] == 1 and ex_row(db, 1, "E4a")["done"] == 0
    assert db.one("SELECT status FROM lesson_progress WHERE track='cs223a' AND n=2")["status"] == "done"
    assert db.one("SELECT status FROM lesson_progress WHERE track='cs223a' AND n=3")["status"] == "in progress"
    q = db.one("SELECT * FROM study_log WHERE kind='prequiz' AND ref='cs223a:2'")
    assert json.loads(q["quiz"]) == ["Anticlockwise", "y"] and q["status"] == "done"
    assert r == {"exercises": 2, "lessons": 2, "prequiz": 1, "logs": 0}
    assert bridge.pull() == {"exercises": 0, "lessons": 0, "prequiz": 0, "logs": 0}  # already in step


def test_pull_keeps_a_newer_change_made_in_studio(bridge, hub, db):
    db.run("INSERT INTO exercise_state(week, ex_id, done, updated) VALUES(1,'E1',1,'2026-12-21T15:00:00+00:00')")
    db.run("INSERT INTO lesson_progress(track, n, status, conv_id, updated) VALUES('cs223a',2,'done','c1','2026-12-21T15:00:00+00:00')")
    hub.docs.update({
        "progress/studio-u01": {"exercises": {"E1": {"done": False, "at": "2026-12-21T12:00:00.000Z"}}},
        "lessonlog/cs223a-2": {"track": "cs223a", "n": 2, "status": "started", "updated": "2026-12-21T12:00:00.000Z"},
    })
    bridge.pull()
    assert ex_row(db, 1, "E1")["done"] == 1
    row = db.one("SELECT * FROM lesson_progress WHERE track='cs223a' AND n=2")
    assert row["status"] == "done" and row["conv_id"] == "c1"


def test_lesson_status_and_prequiz_go_up_mapped_to_the_hub_words(bridge, hub):
    hub.docs["lessonlog/cs223a-2"] = {"track": "cs223a", "n": 2, "takeaway": "Thumb on the axis.", "updated": "2026-12-20T10:00:00Z"}
    bridge.lesson_changed("cs223a", 2, "in progress", "2026-12-21T09:00:00+00:00")
    bridge.prequiz_changed("cs223a", 2, ["Anticlockwise"], "2026-12-21T09:01:00+00:00")
    bridge.lesson_changed("cs223a", 4, "not started", "2026-12-21T09:02:00+00:00")  # nothing to say
    bridge.flush()
    d = hub.docs["lessonlog/cs223a-2"]
    assert d["status"] == "started" and d["prequiz"] == ["Anticlockwise"] and d["takeaway"] == "Thumb on the axis."
    assert "lessonlog/cs223a-4" not in hub.docs


def test_a_lesson_log_goes_up_beside_the_guesses(bridge, hub):
    hub.docs["lessonlog/microros-1"] = {"track": "microros", "n": 1, "prequiz": ["7"], "updated": "2026-12-20T10:00:00Z"}
    bridge.log_changed("microros", 1, [{"q": "Why beep?", "a": "Serial is busy."}], "Static.", "", "2026-12-21T09:00:00+00:00")
    bridge.flush()
    d = hub.docs["lessonlog/microros-1"]
    assert d["prequiz"] == ["7"] and d["checks"][0]["a"] == "Serial is busy." and d["takeaway"] == "Static."


def test_code_answers_go_up_and_come_back(bridge, hub, db):
    bridge.log_changed("microros", 1, [], "", "", "2026-12-21T09:00:00+00:00", reads=[{"q": "What does it do?", "a": "Publishes."}])
    bridge.flush()
    assert hub.docs["lessonlog/microros-1"]["reads"][0]["a"] == "Publishes."
    hub.docs["lessonlog/microros-1"] = {"track": "microros", "n": 1, "reads": [{"q": "What does it do?", "a": "Counts."}],
                                        "updated": "2026-12-22T10:00:00Z"}
    assert bridge.pull()["logs"] == 1
    assert "Counts." in db.one("SELECT quiz FROM study_log WHERE kind='reads' AND ref='microros:1'")["quiz"]


def test_pull_brings_check_answers_and_notes_from_the_phone(bridge, hub, db):
    hub.docs["lessonlog/microros-1"] = {"track": "microros", "n": 1, "checks": [{"q": "Why beep?", "a": "Busy."}],
                                        "takeaway": "Static.", "confusion": "QoS", "updated": "2026-12-21T10:00:00Z"}
    assert bridge.pull()["logs"] == 1
    row = db.one("SELECT * FROM study_log WHERE kind='checks' AND ref='microros:1'")
    assert row["takeaway"] == "Static." and row["confusion"] == "QoS" and "Busy." in row["quiz"]
    assert bridge.pull()["logs"] == 0  # nothing newer the second time


def test_without_a_hub_the_bridge_is_off_and_queues_nothing(db):
    b = Bridge(db, None)
    b.exercise_changed(1, "E1", True, "2026-12-21T09:00:00+00:00")
    assert b.enabled is False and b.pending() == 0 and b.flush() == 0 and b.status == "off"


def test_a_hub_that_cannot_be_set_up_leaves_studio_working(db):
    def broken():
        raise HubError("/x/.env not found")
    b = Bridge(db, broken, interval=0)
    b.exercise_changed(1, "E1", True, "2026-12-21T09:00:00+00:00")
    assert b.flush() == 0 and "not found" in b.status and b.pending() == 1


# --- through the API --------------------------------------------------------------------------------------
@pytest.fixture()
def client_hub(tmp_path):
    hub = FakeHub()
    app = create_app(token=TOKEN, port=8765, db_path=tmp_path / "studio.db", hub_factory=lambda: hub, hub_interval=0)
    with TestClient(app, base_url="http://127.0.0.1:8765") as c:
        c.headers.update({"X-Studio-Token": TOKEN})
        yield c, app.state.svc.bridge, hub


def test_ticking_an_exercise_in_studio_goes_to_the_hub(client_hub):
    c, bridge, hub = client_hub
    assert c.put("/api/weeks/1/exercises/E1", json={"done": True}).status_code == 200
    bridge.flush()
    assert hub.docs["progress/studio-u01"]["exercises"]["E1"]["done"] is True


def test_a_prequiz_answered_in_studio_goes_to_the_hub(client_hub):
    c, bridge, hub = client_hub
    assert c.post("/api/tracks/cs223a/lessons/2/prequiz", json={"answers": ["Anticlockwise"]}).status_code == 200
    bridge.flush()
    assert hub.docs["lessonlog/cs223a-2"]["prequiz"][0] == "Anticlockwise"


def test_the_default_app_has_no_hub(app):
    assert app.state.svc.bridge.enabled is False


# --- which runs talk to the hub ------------------------------------------------------------------------------
def test_serve_uses_the_hub_only_for_the_real_database_with_a_command_center_env(tmp_path, monkeypatch):
    from studio.services import bridge as b
    env = tmp_path / ".env"
    env.write_text("HUB_SUPABASE_URL=https://x.supabase.co\n")
    monkeypatch.setenv("STUDIO_HUB_ENV", str(env))
    monkeypatch.delenv("STUDIO_DB", raising=False)
    monkeypatch.delenv("STUDIO_HUB", raising=False)
    assert b.serve_hub_factory() is not None
    monkeypatch.setenv("STUDIO_DB", "e2e")  # Playwright's database never syncs
    assert b.serve_hub_factory() is None
    monkeypatch.delenv("STUDIO_DB")
    monkeypatch.setenv("STUDIO_HUB", "off")
    assert b.serve_hub_factory() is None
    monkeypatch.delenv("STUDIO_HUB")
    monkeypatch.setenv("STUDIO_HUB_ENV", str(tmp_path / "missing.env"))
    assert b.serve_hub_factory() is None
