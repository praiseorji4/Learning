"""The study flow: study log, each lesson's unit, lecture minutes, the lesson context, progress.md check,
and the section videos list."""
from types import SimpleNamespace

from studio.services import library, study, tutor as tutor_svc, videos


def _unit(client, n=2):
    return client.get(f"/api/tracks/cs223a/lessons/{n}/unit").json()


def test_unit_is_in_study_order_craig_first(client):
    u = _unit(client, 2)
    kinds = [s["kind"] for s in u["steps"]]
    assert kinds[0] == "prequiz" and kinds[-1] == "lesson"
    # section videos come before the reading, and the reading before the lecture minutes
    assert kinds.index("video") < kinds.index("book") < kinds.index("lecture")
    required = [s for s in u["steps"] if s["kind"] in ("book", "lecture") and not s["optional"]]
    assert required[0]["kind"] == "book" and required[0]["book"] == "craig"
    # optional readings come after every required one
    opt = [i for i, s in enumerate(u["steps"]) if s.get("optional")]
    req = [i for i, s in enumerate(u["steps"]) if s["kind"] in ("book", "lecture") and not s.get("optional")]
    assert not opt or min(opt) > max(req)
    assert u["done"] == 0 and u["total"] == sum(1 for s in u["steps"] if s["kind"] != "lesson" and not s.get("optional"))


def test_marking_items_counts_toward_the_unit(client):
    before = _unit(client, 2)
    craig = next(s for s in before["steps"] if s["kind"] == "book" and s["book"] == "craig")
    r = client.put("/api/study", json={"kind": "craig", "ref": craig["ref"], "takeaway": "X-Y-Z fixed = Z-Y-X Euler",
                                       "confusion": "why the order reverses"})
    assert r.status_code == 200
    after = _unit(client, 2)
    assert after["done"] == before["done"] + 1
    step = next(s for s in after["steps"] if s["kind"] == "book" and s["ref"] == craig["ref"])
    assert step["status"] == "done" and step["confusion"] == "why the order reverses"
    # the lesson list shows the same count
    l2 = client.get("/api/lessons").json()["lessons"][1]
    assert l2["unit"] == {"done": after["done"], "total": after["total"]}
    # un-marking keeps the notes
    client.put("/api/study", json={"kind": "craig", "ref": craig["ref"], "status": "todo"})
    again = next(s for s in _unit(client, 2)["steps"] if s["kind"] == "book" and s["ref"] == craig["ref"])
    assert again["status"] == "todo" and again["takeaway"] == "X-Y-Z fixed = Z-Y-X Euler"


def test_study_api_rejects_bad_input(client):
    assert client.put("/api/study", json={"kind": "netflix", "ref": "1"}).status_code == 400
    assert client.put("/api/study", json={"kind": "craig", "ref": ""}).status_code == 400
    assert client.put("/api/study", json={"kind": "craig", "ref": "2.3", "status": "maybe"}).status_code == 400
    assert client.get("/api/tracks/cs223a/lessons/99/unit").status_code == 404


def test_prequiz_answers_are_saved(client):
    q = _unit(client, 3)["steps"][0]
    assert q["kind"] == "prequiz" and len(q["questions"]) == 3 and q["status"] == "todo"
    client.post("/api/tracks/cs223a/lessons/3/prequiz", json={"answers": ["a", "", "c"]})
    q = _unit(client, 3)["steps"][0]
    assert q["status"] == "done" and q["answers"] == ["a", "", "c"]


def test_lecture_minutes_become_seconds_inside_the_lecture(client):
    lec = [s for s in _unit(client, 2)["steps"] if s["kind"] == "lecture"]
    assert lec, "lesson 2 points at lecture minutes"
    for s in lec:
        assert s["approx"] and 0 <= s["start_s"] < s["end_s"] <= s["video"]["duration_s"]
        assert s["ref"].startswith(f"{s['lecture']}:")
    # the lecture page lists the same minutes, tagged with their lesson
    seg = client.get(f"/api/lectures/{lec[0]['lecture']}/segments").json()
    assert any(g["ref"] == lec[0]["ref"] and g["lesson"] == 2 for g in seg["segments"])
    assert [g["start_s"] for g in seg["segments"]] == sorted(g["start_s"] for g in seg["segments"])
    assert seg["whole"]["status"] == "todo"


def test_whole_lecture_reading_has_no_estimate():
    s = study.segment({"lecture": 2})
    assert s["approx"] is False and s["start_s"] == 0
    assert study.lecture_ref({"lecture": 2}) == "2"
    assert study.lecture_ref({"lecture": 3, "from_min": 47, "to_min": 55}) == "3:47-55"


def test_lesson_context_lists_what_was_covered(client, monkeypatch):
    client.post("/api/tracks/cs223a/lessons/2/prequiz", json={"answers": ["counter-clockwise from above"]})
    vid = next(s for s in _unit(client, 2)["steps"] if s["kind"] == "video")
    client.put("/api/study", json={"kind": "video", "ref": vid["ref"], "takeaway": "curl x into y",
                                   "confusion": "which way is negative"})
    client.put("/api/study", json={"kind": "craig", "ref": "9.9", "confusion": "an older confusion"})
    sent = {}

    def fake_ask(self, cid, question, context_md, images=None, lesson_title=None):
        sent.update(question=question, context=context_md)
        return {"ok": True}

    monkeypatch.setattr(tutor_svc.Tutor, "ask", fake_ask)
    client.post("/api/lessons/2/start")
    ctx = sent["context"]
    assert "counter-clockwise from above" in ctx
    assert "curl x into y" in ctx and "which way is negative" in ctx
    assert "an older confusion" in ctx  # confusions from other items carry over
    assert "Step 0" in sent["question"] and "at most 3 questions" in sent["question"]


def test_progress_entry_check(tmp_path, client):
    track = SimpleNamespace(path=tmp_path)
    assert not study.has_progress_entry(track, 2)
    (tmp_path / "progress.md").write_text(
        "# Progress\n<!--\n## Lesson 2 — (format example)\n-->\n## Lesson 1 — Frames\nwarm-ups…\n", encoding="utf-8")
    assert study.has_progress_entry(track, 1)
    assert not study.has_progress_entry(track, 2)  # the example inside the comment doesn't count
    (tmp_path / "progress.md").write_text("## Lesson 12 — x\n", encoding="utf-8")
    assert not study.has_progress_entry(track, 1)  # "Lesson 12" isn't lesson 1
    r = client.get("/api/tracks/cs223a/lessons/2/progress-entry").json()
    assert set(r) == {"exists", "path"} and r["path"].endswith("progress.md")


def test_section_videos_are_listed_with_their_scenes(client):
    vs = videos.load("craig")
    assert len(vs) >= 9
    sections = next(b for b in library.books() if b["id"] == "craig").get("sections") or {}
    for v in vs:
        assert v["exists"], v["file"]
        assert v["scenes"], f"{v['id']} has no scenes"
        assert v["book"] == "craig" and v["section"].startswith("2.")
        assert v["section"] in sections, f"{v['id']}: no Craig section {v['section']} in library.yaml"
    ids = {v["id"] for v in client.get("/api/videos", params={"book": "craig"}).json()["videos"]}
    assert {"right-hand-rule", "angle-sets"} <= ids
    # every lesson's video id exists
    for les in client.get("/api/lessons").json()["lessons"]:
        for vid in les.get("videos") or []:
            assert vid in ids, f"lesson {les['n']} lists unknown video {vid}"


def test_video_render_api_validates(client):
    assert client.post("/api/videos/render", json={"id": "nope"}).status_code == 404
    assert client.post("/api/videos/render", json={"id": "right-hand-rule", "quality": "8k"}).status_code == 400
    assert client.get("/api/videos/render", params={"id": "right-hand-rule"}).json()["status"] == "idle"
    assert client.post("/api/videos/render/stop", json={"id": "right-hand-rule"}).json()["ok"]


def test_only_top_level_scene_files_are_videos():
    root = videos.VIDEO_ROOT
    assert videos.is_video_file(root / "craig" / "s2_3_mappings.py")
    assert not videos.is_video_file(root / "craig" / "_draft.py")
    assert not videos.is_video_file(root / "craig" / "media" / "x.py")


# --- web readings (the MuJoCo docs, paper PDFs on arXiv) ------------------------------------------------------
def _db_with(tmp_path):
    from studio.db import DB
    return DB(tmp_path / "s.db")


LINK_LESSON = {"n": 1, "title": "Mental model", "prequiz": [], "readings": [
    {"url": "https://mujoco.readthedocs.io/en/stable/overview.html", "id": "mj-overview", "label": "MuJoCo Overview"},
    {"url": "javascript:alert(1)", "id": "bad", "label": "never shown"},
    {"url": "https://arxiv.org/abs/2310.16828", "label": "TD-MPC2", "optional": True},
]}


def test_a_web_reading_is_a_link_step_that_can_be_marked_read(tmp_path):
    db = _db_with(tmp_path)
    track = SimpleNamespace(id="mujoco")
    u = study.unit(db, track, LINK_LESSON)
    links = [s for s in u["steps"] if s["kind"] == "link"]
    assert [s["url"] for s in links] == ["https://mujoco.readthedocs.io/en/stable/overview.html", "https://arxiv.org/abs/2310.16828"]
    assert links[0]["ref"] == "mj-overview" and links[0]["status"] == "todo" and links[0]["label"] == "MuJoCo Overview"
    assert len(links[1]["ref"]) <= 40 and links[1]["optional"] is True
    assert u["total"] == 1  # the optional one does not count
    study.mark(db, "link", "mj-overview", "done", takeaway="mjModel is fixed, mjData changes")
    u = study.unit(db, track, LINK_LESSON)
    assert u["done"] == 1 and u["steps"][0]["takeaway"] == "mjModel is fixed, mjData changes"


def test_the_study_api_accepts_link_readings(client):
    assert client.put("/api/study", json={"kind": "link", "ref": "mj-overview"}).status_code == 200
