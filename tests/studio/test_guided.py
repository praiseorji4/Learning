"""Guided lessons: a lesson with `do` steps is done on its own page, without the tutor.

Its log (guesses, check answers, what stuck) is kept in Studio, goes to the hub's lessonlog, and Mark done
writes the progress.md entry the tutor would have written.
"""
import textwrap

import pytest

from studio.services import tracks as tracks_svc

LESSONS = """
lessons:
  - n: 1
    title: hello
    learn: One publisher, one timer.
    prequiz: ["What number does it start at?"]
    do:
      - {text: Upload it., cmd: "pio run -e yahboom -t upload", see: "[SUCCESS]",
         if: [{you_see: Failed to connect, do: "Hold BOOT, tap Reset, release BOOT, upload again."}]}
    check: ["Why does RCCHECK beep?"]
    check_answers: ["The serial line is busy carrying micro-ROS."]
    item: hw-microros-l1l2
"""


@pytest.fixture()
def guided(tmp_path, monkeypatch):
    d = tmp_path / "guided"
    d.mkdir()
    (d / "lessons.yaml").write_text(textwrap.dedent(LESSONS), encoding="utf-8")
    (d / "progress.md").write_text("# guided lessons — progress log\n", encoding="utf-8")
    t = tracks_svc.Track("guided", "Guided lessons", "Guided", "test", str(d), None, tracks_svc.STEPS)
    monkeypatch.setitem(tracks_svc.TRACKS, "guided", t)
    return d


def test_a_lesson_needs_no_script_file(client, guided):
    les = client.get("/api/tracks/guided/lessons").json()["lessons"][0]
    assert les["file_exists"] is False and les["path"] is None
    assert les["do"][0]["cmd"].startswith("pio run") and les["check_answers"][0].startswith("The serial")


def test_the_log_is_saved_and_read_back(client, guided):
    assert client.get("/api/tracks/guided/lessons/1/log").json() == {
        "prequiz": [], "checks": [], "takeaway": "", "confusion": "", "updated": None}
    client.post("/api/tracks/guided/lessons/1/prequiz", json={"answers": ["7"]})
    r = client.post("/api/tracks/guided/lessons/1/log",
                    json={"checks": ["It can't print."], "takeaway": "Static objects.", "confusion": ""})
    assert r.status_code == 200
    log = client.get("/api/tracks/guided/lessons/1/log").json()
    assert log["prequiz"] == ["7"] and log["checks"] == ["It can't print."] and log["takeaway"] == "Static objects."


def test_the_log_is_trimmed_to_the_lesson_and_rejects_unknown_lessons(client, guided):
    client.post("/api/tracks/guided/lessons/1/log", json={"checks": ["a", "b", "c"], "takeaway": "", "confusion": ""})
    assert client.get("/api/tracks/guided/lessons/1/log").json()["checks"] == ["a"]
    assert client.post("/api/tracks/guided/lessons/9/log", json={"checks": []}).status_code == 404


def test_mark_done_writes_the_progress_entry_without_the_tutor(client, guided):
    client.post("/api/tracks/guided/lessons/1/prequiz", json={"answers": ["7"]})
    client.post("/api/tracks/guided/lessons/1/log", json={"checks": ["It can't print."], "takeaway": "Static.", "confusion": "QoS"})
    assert client.put("/api/tracks/guided/lessons/1/status", json={"status": "done"}).status_code == 200
    text = (guided / "progress.md").read_text(encoding="utf-8")
    assert "## Lesson 1 — hello" in text and "1) 7" in text and "my answer: It can't print." in text
    assert "Takeaway: Static." in text and "Revisit: QoS" in text and "in Studio" in text
    client.put("/api/tracks/guided/lessons/1/status", json={"status": "in progress"})
    client.put("/api/tracks/guided/lessons/1/status", json={"status": "done"})
    assert (guided / "progress.md").read_text(encoding="utf-8").count("## Lesson 1 ") == 1  # never twice
