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
    read:
      - file: src/hello.cpp
        start: "static void timer_cb(rcl_timer_t *t) {"
        end: "}"
        q: ["What does the timer callback do?", "Why NULL-check t?"]
        a: ["Publishes, then adds one.", "rclc can call it with no timer."]
    make: {text: "Write it yourself.", skeleton: skeletons/hello.cpp}
"""
CODE = "// hello\r\n#include <x.h>\r\n\r\nstatic void timer_cb(rcl_timer_t *t) {\r\n  publish();\r\n}\r\n"


@pytest.fixture()
def guided(tmp_path, monkeypatch):
    d = tmp_path / "guided"
    d.mkdir()
    code = tmp_path / "code"
    (code / "src").mkdir(parents=True)
    (code / "src" / "hello.cpp").write_bytes(CODE.encode())
    (d / "lessons.yaml").write_text(f"code_root: {code}\n" + textwrap.dedent(LESSONS), encoding="utf-8")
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
        "prequiz": [], "checks": [], "reads": [], "takeaway": "", "confusion": "", "updated": None}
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


# --- reading the code -----------------------------------------------------------------------------------------
from studio.services import guided as guided_svc  # noqa: E402


def test_a_read_block_is_cut_from_the_real_file_between_its_anchor_lines(tmp_path):
    (tmp_path / "a.cpp").write_bytes(CODE.encode())
    b = guided_svc.cut(tmp_path, {"file": "a.cpp", "start": "static void timer_cb(rcl_timer_t *t) {", "end": "}"})
    assert b["code"] == "static void timer_cb(rcl_timer_t *t) {\n  publish();\n}" and b["first_line"] == 4
    assert b["last_line"] == 6 and "problem" not in b


def test_a_read_block_says_what_is_wrong_instead_of_failing(tmp_path):
    (tmp_path / "a.cpp").write_text("x;\nx;\n}\n")
    assert "not found" in guided_svc.cut(tmp_path, {"file": "a.cpp", "start": "nope", "end": "}"})["problem"]
    assert "twice" in guided_svc.cut(tmp_path, {"file": "a.cpp", "start": "x;", "end": "}"})["problem"]
    assert "no such file" in guided_svc.cut(tmp_path, {"file": "b.cpp", "start": "x;", "end": "}"})["problem"]
    assert guided_svc.cut(tmp_path, {"file": "a.cpp", "start": "x;", "end": "}"})["code"] is None


def test_code_lines_skip_blanks_and_comments():
    text = "// c\n#include <a>\n\n  // indented\nint x; // trailing\n/* block */\n"
    assert guided_svc.code_lines(text) == [2, 5]


def test_a_guided_lesson_lists_its_code_and_the_make_step(client, guided):
    les = client.get("/api/tracks/guided/lessons").json()["lessons"][0]
    assert les["read"][0]["code"].startswith("static void timer_cb") and les["read"][0]["first_line"] == 4
    assert les["make"]["skeleton"] == "skeletons/hello.cpp"


def test_code_answers_are_saved_trimmed_and_go_into_the_progress_entry(client, guided):
    client.post("/api/tracks/guided/lessons/1/log", json={"checks": [], "reads": ["Publishes.", "No timer.", "extra"]})
    assert client.get("/api/tracks/guided/lessons/1/log").json()["reads"] == ["Publishes.", "No timer."]
    client.put("/api/tracks/guided/lessons/1/status", json={"status": "done"})
    text = (guided / "progress.md").read_text(encoding="utf-8")
    assert "Code questions: 1) What does the timer callback do? — my answer: Publishes." in text


def test_a_closing_brace_end_means_the_brace_that_closes_the_function(tmp_path):
    (tmp_path / "a.cpp").write_text(
        "void f() {\n  while (x) {  // {\n    y();\n  }\n  z();\n}\nint after;\n}\n")
    b = guided_svc.cut(tmp_path, {"file": "a.cpp", "start": "void f() {", "end": "}"})
    assert (b["first_line"], b["last_line"]) == (1, 6)  # not line 4, the while's brace; comments don't count
    c = guided_svc.cut(tmp_path, {"file": "a.cpp", "start": "int after;", "end": "}"})
    assert c["last_line"] == 8  # a start line with no brace: the first "}" line after it


def test_an_anchor_can_be_the_start_of_a_line_so_break_it_edits_dont_break_the_page(tmp_path):
    (tmp_path / "a.cpp").write_text("void setup() {\n  init();\n  timer(100);  // was 1000 before Break it\n}\n")
    b = guided_svc.cut(tmp_path, {"file": "a.cpp", "start": "void setup() {", "end": "timer("})
    assert (b["first_line"], b["last_line"]) == (1, 3)
    (tmp_path / "b.cpp").write_text("#if X\n#if X  // twice?\n#endif\n")
    c = guided_svc.cut(tmp_path, {"file": "b.cpp", "start": "#if X", "end": "#endif"})
    assert c["first_line"] == 1  # an exact match wins over a longer line that only starts the same


def test_teach_sections_show_their_code_cut_from_the_real_file(tmp_path):
    from studio.services import guided as g
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "a.cpp").write_text("int main() {\n  return 0;\n}\n")
    data = {"code_root": str(tmp_path), "lessons": [{"n": 0, "teach": [
        {"title": "Functions", "text": "A function has a body.", "code": {"file": "src/a.cpp", "start": "int main() {", "end": "}"}},
        {"title": "Words only", "text": "No code here."}]}]}
    les = g.resolve(data)[0]
    first, second = les["teach"]
    assert first["code"] == "int main() {\n  return 0;\n}" and first["file"] == "src/a.cpp" and first["first_line"] == 1
    assert second == {"title": "Words only", "text": "No code here."}


def test_a_lesson_video_comes_with_its_title_and_rendered_file(monkeypatch):
    from studio.services import guided as g, videos
    monkeypatch.setattr(videos, "by_id", lambda vid: {"id": vid, "title": "One node", "summary": "s",
                                                      "full": {"path": "videos/x.mp4", "mtime": 1}, "file": "videos/x.py"})
    les = g.resolve({"lessons": [{"n": 1, "video": "microros-l1"}, {"n": 2}]})
    assert les[0]["video_info"]["title"] == "One node" and les[0]["video_info"]["full"]["path"] == "videos/x.mp4"
    assert "video_info" not in les[1]


def test_a_block_without_anchors_is_the_whole_file(tmp_path):
    from studio.services import guided as g
    (tmp_path / "a.cpp").write_text("// a\r\nint f() {\r\n  return 1;\r\n}\r\n\r\nint main() {\r\n  return f();\r\n}\r\n")
    b = g.cut(tmp_path, {"file": "a.cpp"})
    assert (b["first_line"], b["last_line"]) == (1, 8) and b["code"].endswith("return f();\n}")
