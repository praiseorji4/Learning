import sqlite3

from studio.db import DB
from studio.services import tutor as tutor_svc


def test_lesson_mode_command_scopes_writes():
    cmd = tutor_svc.build_command("claude", "hi", "sys", None, {}, mode="lesson")
    assert cmd[cmd.index("--tools") + 1] == "Read,Grep,Glob,Write,Edit"
    i = cmd.index("--allowedTools")
    assert cmd[i + 1:i + 3] == ["Write(week01/lessons/**)", "Edit(week01/lessons/**)"]
    assert cmd[cmd.index("--permission-mode") + 1] == "dontAsk"
    assert "--restricted" in cmd and "--bare" not in cmd
    assert not any(t in " ".join(cmd) for t in ("Bash", "PowerShell", "bypassPermissions", "acceptEdits"))


def test_chat_mode_stays_read_only():
    cmd = tutor_svc.build_command("claude", "hi", "sys", None, {})
    assert cmd[cmd.index("--tools") + 1] == "Read,Grep,Glob"
    assert "--allowedTools" not in cmd


def test_lesson_prompt_is_your_prompt_plus_app_rules():
    p = tutor_svc.lesson_system_prompt(3, "The dot product as a shadow")
    assert p.startswith("You are my tutor for learning 3D rigid-body kinematics")
    assert "Lesson 3: The dot product as a shadow" in p
    assert "week01/lessons/progress.md" in p


def test_lesson_prompt_teaches_rich_formatting():
    p = tutor_svc.lesson_system_prompt(1, "Frames")
    assert "## Step 1 · Picture" in p and "> [!PREDICT]" in p and "```frames" in p
    assert "never draw ASCII sketches" in p
    assert "{n}" not in p and "{title}" not in p  # placeholders filled, JSON braces intact
    assert '"rotate": [["z", 90]]' in p


def test_lecture_videos_are_stanfords_uploads(client):
    lec = client.get("/api/lectures/2").json()
    assert lec["video"]["id"] == "QKyDrUonp98" and lec["video"]["duration_s"] > 3000
    vids = client.get("/api/library").json()["lectures"]["videos"]
    assert len(vids) == 16 and vids["9"][0] == "-B3cyFXrhos"


def test_db_migration_adds_columns_to_old_database(tmp_path):
    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE tutor_conversations (id TEXT PRIMARY KEY, week INTEGER, title TEXT, "
                "claude_session_id TEXT, created TEXT, updated TEXT)")
    con.execute("INSERT INTO tutor_conversations(id, week, title) VALUES('x', 1, 'old chat')")
    con.commit()
    con.close()
    db = DB(path)
    cols = {r["name"] for r in db.all("PRAGMA table_info(tutor_conversations)")}
    assert {"kind", "lesson"} <= cols
    assert db.one("SELECT kind FROM tutor_conversations WHERE id='x'")["kind"] == "chat"


def test_lessons_api(client):
    d = client.get("/api/lessons").json()
    assert [l["n"] for l in d["lessons"]] == list(range(1, 9))
    assert d["next"] == 1
    l2 = d["lessons"][1]
    assert l2["file"] == "lesson_02_elementary_rotations.py"
    assert any(r.get("book") == "mr" and r["page"] == 87 for r in l2["readings"])
    assert client.put("/api/lessons/1/status", json={"status": "done"}).json()["ok"]
    assert client.get("/api/lessons").json()["next"] == 2
    assert client.put("/api/lessons/1/status", json={"status": "bogus"}).status_code == 400


def test_lesson_start_creates_lesson_conversation(client, monkeypatch):
    sent = {}

    def fake_ask(self, cid, question, context_md, images=None, lesson_title=None):
        sent.update(cid=cid, question=question, title=lesson_title)
        return {"ok": True}

    monkeypatch.setattr(tutor_svc.Tutor, "ask", fake_ask)
    r = client.post("/api/lessons/2/start").json()
    conv = r["conversation"]
    assert r["started"] and conv["kind"] == "lesson" and conv["lesson"] == 2
    assert "Lesson 2" in sent["question"] and "warm-up" in sent["question"]
    # starting again resumes the same conversation without a new opening message
    sent.clear()
    r2 = client.post("/api/lessons/2/start").json()
    assert r2["started"] is False and r2["conversation"]["id"] == conv["id"] and not sent
    # lesson conversations don't clutter the chat drawer's list
    assert all(c["id"] != conv["id"] for c in client.get("/api/tutor/conversations").json()["conversations"])


def test_run_endpoint_is_confined_to_lesson_scripts(client):
    assert client.post("/api/lessons/run", json={"file": "week01/code/fk.py"}).status_code == 403
    assert client.post("/api/lessons/run", json={"file": "week01/lessons/../../src/studio/app.py"}).status_code == 403
    assert client.post("/api/lessons/run", json={"file": "week01/lessons/TUTOR_PROMPT.md"}).status_code == 403
    assert client.post("/api/lessons/run", json={"file": "week01/lessons/lesson_99_missing.py"}).status_code == 404


def test_guide_and_flags(client):
    g = client.get("/api/guide").json()["text"]
    assert g.startswith("# Guide") and "## 5. Week 1, day by day" in g
    assert client.get("/api/flags/guide_seen").json()["value"] is None
    client.put("/api/flags/guide_seen", json={"value": True})
    assert client.get("/api/flags/guide_seen").json()["value"] is True
    assert client.put("/api/flags/not_allowed", json={"value": 1}).json()["ok"] is False


def test_today_items(client):
    d = client.get("/api/dashboard").json()
    kinds = [i["kind"] for i in d["today_items"]]
    assert kinds[-1] == "notes" and len(kinds) <= 3
    if d["current"] <= 2:
        assert kinds[0] == "lesson" and d["today_items"][0]["link"] == "/lessons/1"
        assert "· L:" not in " ".join(i["title"] for i in d["today_items"])  # no duplicate lessons item


def test_daily_log_created_once_per_day(client):
    from studio.config import REPO_ROOT

    p = REPO_ROOT / "week12" / "notes" / "log.md"
    existed = p.exists()
    before = p.read_text(encoding="utf-8") if existed else None
    try:
        r1 = client.post("/api/notes/log", json={"week": 12}).json()
        r2 = client.post("/api/notes/log", json={"week": 12}).json()
        text = p.read_text(encoding="utf-8")
        assert r1["path"] == r2["path"] == "week12/notes/log.md"
        import datetime

        assert text.count(f"## {datetime.date.today().isoformat()}") == 1
    finally:
        if existed:
            p.write_text(before, encoding="utf-8")
        else:
            p.unlink(missing_ok=True)


def test_today_offers_the_next_lesson_when_behind_the_calendar(tmp_path):
    """The calendar can say week 8 while you are still on week 1: Today follows your next step, not the date."""
    from studio.db import DB
    from studio.routers.weeks import today_items

    db = DB(tmp_path / "s.db")
    nxt = {"week": 1, "exercise": "L", "title": "CS223A lessons 1–8", "summary": "", "where": "lessons", "overdue": True}
    items = today_items(db, 8, nxt)
    assert items[0]["kind"] == "lesson" and items[0]["link"].startswith("/lessons/")
    assert "· L:" not in " ".join(i["title"] for i in items)
