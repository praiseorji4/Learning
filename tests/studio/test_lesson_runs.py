"""Lesson tracks and running lesson scripts (matplotlib, ManimGL live window, ManimGL render).

Uses throwaway track folders under .studio/ and a fake Popen: nothing is really launched."""
import shutil
import sqlite3
import subprocess
import sys
import time
import uuid

import pytest

from manip.manim_run import media_dir_for
from studio.config import REPO_ROOT
from studio.db import DB
from studio.routers import lessons as lessons_router
from studio.services import tracks as tracks_svc
from studio.services import tutor as tutor_svc
from studio.services.tracks import Track

MANIM_ONE = "from manimlib import *\nclass TurnAboutZ(InteractiveScene):\n    pass\n"
MANIM_TWO = "from manimlib import *\nfrom manip.anim import LessonScene\nclass A(LessonScene): pass\nclass B(A): pass\n"
PLAIN = "import matplotlib.pyplot as plt\n"
LESSONS = "lessons:\n  - {n: 1, title: First, learn: x, file: lesson_01_x.py}\n  - {n: 2, title: Second, learn: y, file: lesson_02_y.py}\n"


class FakeProc:
    calls: list = []
    lines: list = []
    hold = False  # keep "running" until terminate()

    def __init__(self, cmd, **kw):
        FakeProc.calls.append((cmd, kw))
        self.cmd, self.kw = cmd, kw
        self.stdout = iter(list(FakeProc.lines))
        self.returncode = None

    def poll(self):
        return self.returncode

    def wait(self, timeout=None):
        if not FakeProc.hold and self.returncode is None:
            self.returncode = 0
        return self.returncode

    def terminate(self):
        self.returncode = -15


@pytest.fixture()
def fake_tracks(monkeypatch):
    rel = f".studio/pytest-tracks-{uuid.uuid4().hex[:6]}"
    root = REPO_ROOT / rel
    for sub in ("a", "b"):
        (root / sub).mkdir(parents=True)
        (root / sub / "lessons.yaml").write_text(LESSONS, encoding="utf-8")
    (root / "b" / "TUTOR_PROMPT.md").write_text("You teach ManimGL from its source.\n", encoding="utf-8")
    fake = {
        "cs223a": Track("cs223a", "CS223A lessons", "CS223A", "s", f"{rel}/a", 1, tracks_svc.STEPS),
        "manim": Track("manim", "Learn ManimGL", "ManimGL", "s", f"{rel}/b", None, tracks_svc.STEPS),
    }
    monkeypatch.setattr(tracks_svc, "TRACKS", fake)
    monkeypatch.setattr(lessons_router.subprocess, "Popen", FakeProc)
    monkeypatch.setattr(lessons_router, "RUN_LOG_DIR", root / "runs")
    FakeProc.calls, FakeProc.lines, FakeProc.hold = [], [], False
    lessons_router._runs.clear()
    yield root, rel
    lessons_router._runs.clear()
    shutil.rmtree(root, ignore_errors=True)


def put(root, sub, name, src):
    (root / sub / name).write_text(src, encoding="utf-8")


def wait_done(client, path, kind="run", scene=None):
    for _ in range(100):
        q = {"file": path, **({"scene": scene} if scene else {})}
        d = client.get(f"/api/lessons/{kind}", params=q).json()
        if d["status"] != "running":
            return d
        time.sleep(0.02)
    raise AssertionError("still running")


# --- tracks ---------------------------------------------------------------------------------------------

def test_tracks_api(client, fake_tracks):
    d = client.get("/api/tracks").json()
    assert [t["id"] for t in d["tracks"]] == ["cs223a", "manim"]
    assert d["tracks"][1]["count"] == 2 and d["tracks"][1]["next"] == 1
    assert client.get("/api/lessons").json() == client.get("/api/tracks/cs223a/lessons").json()
    assert client.get("/api/tracks/nope/lessons").status_code == 404


def test_track_progress_is_independent(client, fake_tracks):
    assert client.put("/api/tracks/manim/lessons/1/status", json={"status": "done"}).json()["ok"]
    assert client.get("/api/tracks/manim/lessons").json()["next"] == 2
    assert client.get("/api/lessons").json()["next"] == 1
    assert client.put("/api/tracks/manim/lessons/9/status", json={"status": "done"}).status_code == 404


def test_track_start_uses_track_folder(client, fake_tracks, monkeypatch):
    root, rel = fake_tracks
    seen = {}
    monkeypatch.setattr(tutor_svc.Tutor, "ask", lambda self, cid, q, ctx, images=None, lesson_title=None:
                        seen.update(cid=cid, ctx=ctx) or {"ok": True})
    conv = client.post("/api/tracks/manim/lessons/1/start").json()["conversation"]
    assert conv["track"] == "manim" and conv["kind"] == "lesson" and conv["lesson"] == 1
    assert "Learn ManimGL, lesson 1" in seen["ctx"]
    prompt = tutor_svc.lesson_system_prompt(1, "First", "manim")
    assert prompt.startswith("You teach ManimGL from its source.")
    assert f"{rel}/b/progress.md" in prompt and "Step 4 is **Source**" in prompt
    assert f".studio/runs/manim/" in prompt


def test_lesson_write_rules_follow_the_track():
    cmd = tutor_svc.build_command("claude", "hi", "sys", None, {}, mode="lesson", lesson_dir="learn_manim/lessons")
    i = cmd.index("--allowedTools")
    assert cmd[i + 1:i + 3] == ["Write(learn_manim/lessons/**)", "Edit(learn_manim/lessons/**)"]


def test_cs223a_prompt_teaches_manim_and_frames():
    p = tutor_svc.lesson_system_prompt(2, "Elementary rotations")
    assert "```manim" in p and "```frames" in p and "src/manip/anim/STYLE.md" in p
    assert "week01/lessons/progress.md" in p and ".studio/runs/cs223a/" in p


def test_db_migration_copies_lesson_state(tmp_path):
    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE tutor_conversations (id TEXT PRIMARY KEY, week INTEGER, title TEXT, "
                "claude_session_id TEXT, created TEXT, updated TEXT, kind TEXT, lesson INTEGER)")
    con.execute("INSERT INTO tutor_conversations(id, kind, lesson) VALUES('l1', 'lesson', 1)")
    con.execute("INSERT INTO tutor_conversations(id, kind) VALUES('c1', 'chat')")
    con.execute("CREATE TABLE lesson_state (n INTEGER PRIMARY KEY, status TEXT, conv_id TEXT, updated TEXT)")
    con.execute("INSERT INTO lesson_state VALUES(1, 'done', 'l1', 'x')")
    con.commit()
    con.close()
    db = DB(path)
    assert db.all("SELECT track, n, status, conv_id FROM lesson_progress") == [
        {"track": "cs223a", "n": 1, "status": "done", "conv_id": "l1"}]
    assert db.one("SELECT track FROM tutor_conversations WHERE id='l1'")["track"] == "cs223a"
    assert db.one("SELECT track FROM tutor_conversations WHERE id='c1'")["track"] is None
    db.close()
    # opening it again doesn't copy twice, and the old table is left alone
    db = DB(path)
    assert len(db.all("SELECT * FROM lesson_progress")) == 1
    assert len(db.all("SELECT * FROM lesson_state")) == 1


# --- running --------------------------------------------------------------------------------------------

def test_run_manim_scene_opens_live_window(client, fake_tracks):
    root, rel = fake_tracks
    put(root, "a", "lesson_01_x.py", MANIM_ONE)
    r = client.post("/api/lessons/run", json={"file": f"{rel}/a/lesson_01_x.py"}).json()
    assert r["status"] == "running"
    cmd, kw = FakeProc.calls[-1]
    assert cmd == [sys.executable, "-m", "manip.manim_run", f"{rel}/a/lesson_01_x.py", "TurnAboutZ"]
    assert kw["cwd"] == REPO_ROOT and kw["stdin"] == subprocess.DEVNULL
    assert kw["env"]["PYTHONUTF8"] == "1" and kw["env"]["PYTHONUNBUFFERED"] == "1"
    assert wait_done(client, f"{rel}/a/lesson_01_x.py")["scene"] == "TurnAboutZ"


def test_run_plain_script_as_before(client, fake_tracks):
    root, rel = fake_tracks
    put(root, "a", "lesson_01_x.py", PLAIN)
    client.post("/api/lessons/run", json={"file": f"{rel}/a/lesson_01_x.py"})
    cmd, _ = FakeProc.calls[-1]
    assert cmd == [sys.executable, str(root / "a" / "lesson_01_x.py")]


def test_scene_must_be_named_and_real(client, fake_tracks):
    root, rel = fake_tracks
    put(root, "a", "lesson_02_y.py", MANIM_TWO)
    f = f"{rel}/a/lesson_02_y.py"
    r = client.post("/api/lessons/run", json={"file": f})
    assert r.status_code == 400 and "pick one: A, B" in r.json()["detail"]
    for bad in ("C", "-o", "A --uhd"):
        assert client.post("/api/lessons/run", json={"file": f, "scene": bad}).status_code == 400
    assert client.post("/api/lessons/run", json={"file": f, "scene": "B"}).json()["status"] == "running"
    assert FakeProc.calls[-1][0][-1] == "B"


def test_same_file_name_in_two_tracks_does_not_collide(client, fake_tracks):
    root, rel = fake_tracks
    put(root, "a", "lesson_01_x.py", MANIM_ONE)
    put(root, "b", "lesson_01_x.py", MANIM_ONE)
    FakeProc.hold = True
    assert client.post("/api/lessons/run", json={"file": f"{rel}/a/lesson_01_x.py"}).json()["status"] == "running"
    r = client.post("/api/lessons/run", json={"file": f"{rel}/b/lesson_01_x.py"}).json()
    assert r["status"] == "running" and "note" not in r and len(FakeProc.calls) == 2
    # the same file again is refused while it's still open
    assert "note" in client.post("/api/lessons/run", json={"file": f"{rel}/a/lesson_01_x.py"}).json()
    client.post("/api/lessons/run/stop", json={"file": f"{rel}/a/lesson_01_x.py"})
    assert client.get("/api/lessons/run", params={"file": f"{rel}/a/lesson_01_x.py"}).json()["status"] == "error"


def test_scripts_are_confined_to_track_folders(client, fake_tracks):
    root, rel = fake_tracks
    assert client.post("/api/lessons/run", json={"file": "third_party/manim/example_scenes.py"}).status_code == 403
    assert client.post("/api/lessons/run", json={"file": f"{rel}/b/../../../week01/code/fk.py"}).status_code == 403
    assert client.post("/api/lessons/run", json={"file": f"{rel}/b/media/lesson_01_x.py"}).status_code == 403
    assert client.post("/api/lessons/run", json={"file": f"{rel}/b/lessons.yaml"}).status_code == 403
    assert client.post("/api/lessons/run", json={"file": f"{rel}/b/lesson_99_none.py"}).status_code == 404
    assert client.get("/api/lessons/scenes", params={"file": f"{rel}/b/lesson_99_none.py"}).status_code == 404
    assert client.post("/api/lessons/render", json={"file": "week01/code/fk.py"}).status_code == 403
    # odd paths in status queries are just "idle"
    assert client.get("/api/lessons/run", params={"file": "../../etc/x.py"}).json()["status"] == "idle"


# --- rendering ------------------------------------------------------------------------------------------

def test_render_reports_progress_output_and_video(client, fake_tracks):
    root, rel = fake_tracks
    put(root, "a", "lesson_02_y.py", MANIM_TWO)
    f = f"{rel}/a/lesson_02_y.py"
    media = media_dir_for(root / "a" / "lesson_02_y.py")
    media.mkdir(parents=True)
    (media / "B_temp.mp4").write_bytes(b"half")
    FakeProc.lines = ["\x1b[32mManimGL v1.7.2\x1b[0m\n", "  0%|          | 0/90 [00:00<?, ?it/s]\n",
                      "B.mp4 1 Waiting :  52%|#####2    | 47/90 [00:01<00:01, 40.0it/s]\n",
                      "File ready at media\\B.mp4\n"]
    r = client.post("/api/lessons/render", json={"file": f, "scene": "B", "quality": "medium"}).json()
    assert r["scene"] == "B" and r["status"] == "running"
    cmd, _ = FakeProc.calls[-1]
    assert cmd[4:] == ["B", "-w", "-m", "--prerun"]
    assert not (media / "B_temp.mp4").exists()  # a half-written video from before is cleared
    (media / "B.mp4").write_bytes(b"video")
    d = wait_done(client, f, "render", "B")
    assert d["status"] == "ok" and d["progress"] == 52
    assert d["output"] == "ManimGL v1.7.2\nFile ready at media\\B.mp4\n"  # no colour codes, no progress lines
    assert d["outputs"]["video"]["path"].endswith("media/lesson_02_y/B.mp4")
    log = (root / "runs" / "cs223a" / "lesson_02_y.log").read_text(encoding="utf-8")
    assert "manip.manim_run" in log and "File ready" in log and "[exit code 0]" in log
    sc = client.get("/api/lessons/scenes", params={"file": f}).json()
    assert sc["manim"] and [s["name"] for s in sc["scenes"]] == ["A", "B"]
    assert sc["scenes"][1]["video"]["size"] == 5 and sc["scenes"][0]["video"] is None


def test_render_still_and_bad_quality(client, fake_tracks):
    root, rel = fake_tracks
    put(root, "a", "lesson_01_x.py", MANIM_ONE)
    f = f"{rel}/a/lesson_01_x.py"
    client.post("/api/lessons/render", json={"file": f, "still": True})
    assert FakeProc.calls[-1][0][-3:] == ["-w", "-l", "-s"]
    wait_done(client, f, "render")
    assert client.post("/api/lessons/render", json={"file": f, "quality": "ultra"}).status_code == 400


def test_one_render_at_a_time(client, fake_tracks):
    root, rel = fake_tracks
    put(root, "a", "lesson_01_x.py", MANIM_ONE)
    put(root, "b", "lesson_01_x.py", MANIM_ONE)
    FakeProc.hold = True
    assert client.post("/api/lessons/render", json={"file": f"{rel}/a/lesson_01_x.py"}).status_code == 200
    r = client.post("/api/lessons/render", json={"file": f"{rel}/b/lesson_01_x.py"})
    assert r.status_code == 409 and "TurnAboutZ" in r.json()["detail"]
    client.post("/api/lessons/render/stop", json={"file": f"{rel}/a/lesson_01_x.py"})
    FakeProc.hold = False
    assert client.post("/api/lessons/render", json={"file": f"{rel}/b/lesson_01_x.py"}).status_code == 200


def test_plain_scripts_cannot_be_rendered(client, fake_tracks):
    root, rel = fake_tracks
    put(root, "a", "lesson_01_x.py", PLAIN)
    r = client.post("/api/lessons/render", json={"file": f"{rel}/a/lesson_01_x.py"})
    assert r.status_code == 400 and "Run" in r.json()["detail"]
    assert client.get("/api/lessons/scenes", params={"file": f"{rel}/a/lesson_01_x.py"}).json()["manim"] is False


# --- videos as files ------------------------------------------------------------------------------------

def test_results_list_videos_and_raw_supports_seeking(client):
    d = REPO_ROOT / "week12" / "results"
    made = not d.exists()
    clip = d / "pytest_clip.mp4"
    try:
        d.mkdir(parents=True, exist_ok=True)
        clip.write_bytes(bytes(range(256)) * 4)
        files = client.get("/api/weeks/12/results").json()["files"]
        assert next(f for f in files if f["name"] == "pytest_clip.mp4")["kind"] == "video"
        r = client.get("/api/files/raw", params={"path": "week12/results/pytest_clip.mp4"},
                       headers={"Range": "bytes=10-19"})
        assert r.status_code == 206 and r.content == bytes(range(10, 20))
        assert r.headers["cache-control"] == "no-cache" and r.headers["content-type"] == "video/mp4"
        # checking back for an unchanged file is a cheap 304, not the whole file again
        etag = r.headers["etag"]
        again = client.get("/api/files/raw", params={"path": "week12/results/pytest_clip.mp4"},
                           headers={"If-None-Match": etag})
        assert again.status_code == 304 and again.content == b""
        clip.write_bytes(b"re-rendered, and longer than before")
        assert client.get("/api/files/raw", params={"path": "week12/results/pytest_clip.mp4"},
                          headers={"If-None-Match": etag}).status_code == 200
    finally:
        clip.unlink(missing_ok=True)
        if made:
            shutil.rmtree(d, ignore_errors=True)
