"""`studio sync`: the programme's content goes to the hub; progress comes back to the repo files."""
import textwrap

import pytest

from studio.services import sync

TRACKS = {"cs223a": "week01/lessons", "papers": "papers/lessons", "mujoco": "mujoco/lessons"}


def put(root, rel, text):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(textwrap.dedent(text).lstrip(), encoding="utf-8")


@pytest.fixture()
def repo(tmp_path):
    r = tmp_path / "Learning"
    put(r, "PROGRESS.md", """
        # Progress

        | Week | Dates | Topic | Artifact | Result | Status | Done on | Blockers |
        |---|---|---|---|---|---|---|---|
        | 1 | x | FK | a | r | in progress | | |
        | 3 | x | Control | a | r | todo | | |
        """)
    put(r, "week01/week.yaml", """
        week: 1
        title: Spatial transforms, DH, forward kinematics
        start: 2026-10-27
        end: 2026-11-02
        artifact:
          description: FK validated on the real arm.
          files: [results/summary.md]
          tests: [week01/code/test_w01_fk.py]
        objectives: [Compose transforms.]
        materials:
          - {kind: book, book: craig, ref: "2", title: Spatial descriptions}
          - {kind: link, url: "https://example.org/urdf", title: SO-101 URDF}
        exercises:
          - {id: E1, title: Transforms on paper, summary: Derive by hand., steps: [Multiply., Check.], files: [notes/03.md]}
          - {id: E4a, title: Code the transforms, summary: Implement., tests: [week01/code/test_w01_transforms.py]}
        """)
    put(r, "week01/README.md", """
        # Week 1
        ## Done when
        - [ ] `pytest week01 -q` is green.
        - [ ] results come from the **real arm**.

        ## Results
        """)
    put(r, "week03/week.yaml", """
        week: 3
        title: Trajectories and control
        artifact: {description: Tracking plot., files: [results/tracking.png]}
        exercises: []
        """)
    put(r, "week01/lessons/lessons.yaml", """
        lessons:
          - n: 1
            title: Frames
            learn: Read axes off as columns.
            prequiz: ["What is a frame?"]
            readings: [{book: craig, ref: "2.2", label: Craig 2.2}]
          - n: 2
            title: Elementary rotations
            prequiz: ["Which way do your fingers curl?"]
        """)
    put(r, "week01/lessons/progress.md", "# CS223A lessons — progress log\n\n## Lesson 1 — Frames (2026-10-25)\n- Got right: all\n")
    put(r, "papers/lessons/lessons.yaml", """
        lessons:
          - n: 1
            id: p01-mppi
            title: MPPI
            ref: Williams et al.
            venue: ICRA 2017
            unit: 3
            why: A sampling controller next to PD and OSC.
            feeds: TD-MPC2 plans with MPPI in unit 9.
            prequiz: [Predict cost vs number of rollouts.]
            check: ["What does the temperature do?"]
        """)
    return r


@pytest.fixture()
def units(tmp_path):
    u = tmp_path / "units"
    put(u, "sim/sim-revh.yaml", """
        title: Rev H refresh
        objectives: [Meshes load at base_link.]
        exercises: [{id: E1, title: Frames table, steps: [Read FRAMES.md.]}]
        artifact: {description: Drive, EKF and Nav2 re-tested., files: [logs/revh.md]}
        doneWhen: [Masses come from the 5.27 kg table.]
        due: 2026-12-20
        """)
    put(u, "schedule.yaml", "studio-u01: {due: 2027-01-03, status: active}\n")
    return u


def build(repo, units):
    return sync.build_docs(repo, units, TRACKS)


def test_a_studio_week_becomes_a_unit_item(repo, units):
    d = build(repo, units)["items/studio-u01"]
    assert d["kind"] == "unit" and d["track"] == "studio" and d["unit"] == 1
    assert d["title"] == "Spatial transforms, DH, forward kinematics"
    assert d["artifact"]["files"] == ["results/summary.md"]
    assert [e["id"] for e in d["exercises"]] == ["E1", "E4a"]
    assert d["doneWhen"] == ["`pytest week01 -q` is green.", "results come from the **real arm**."]
    assert d["studio"] == "/week/1"
    assert d["due"] == "2027-01-03" and d["status"] == "active"  # schedule.yaml wins over PROGRESS.md
    assert "start" not in d and "end" not in d  # the old calendar dates are gone: units roll


def test_materials_say_whether_they_need_the_laptop(repo, units):
    mats = build(repo, units)["items/studio-u01"]["materials"]
    assert [m["where"] for m in mats] == ["laptop", "any"]


def test_unit_status_falls_back_to_progress_md(repo, units):
    assert build(repo, units)["items/studio-u03"]["status"] == "open"


def test_lessons_from_every_track(repo, units):
    docs = build(repo, units)
    l2 = docs["lessons/cs223a-2"]
    assert l2["track"] == "cs223a" and l2["n"] == 2 and l2["prequiz"] == ["Which way do your fingers curl?"]
    assert l2["studio"] == "/lessons/cs223a/2"
    assert "lessons/papers-1" in docs


def test_a_guided_lesson_carries_its_steps_answers_and_unit(repo, units):
    put(repo, "microros/lessons/lessons.yaml", """
        lessons:
          - n: 1
            title: hello
            prequiz: ["Start number?"]
            do:
              - text: "Upload."
                cmd: "pio run"
                see: "SUCCESS"
                if: [{you_see: "Failed", do: "Reset."}]
            check: ["Why beep?"]
            check_answers: ["Serial is busy."]
            item: hw-microros-l1l2
            reference: "~/robot/docs/microros_course.html, section 4"
        """)
    d = sync.build_docs(repo, units, {**TRACKS, "microros": "microros/lessons"})["lessons/microros-1"]
    assert d["do"][0]["if"][0]["do"] == "Reset." and d["check_answers"] == ["Serial is busy."]
    assert d["item"] == "hw-microros-l1l2" and d["reference"].startswith("~/robot")
    assert "read" not in d  # no read blocks in this lesson


def test_a_read_block_reaches_the_hub_with_its_code(repo, units, tmp_path):
    code = tmp_path / "fw"
    put(code, "src/a.cpp", "int x;\nvoid f() {\n  x++;\n}\n")
    put(repo, "microros/lessons/lessons.yaml", f"""
        code_root: {code}
        lessons:
          - n: 1
            title: hello
            prequiz: ["?"]
            do: [{{text: "Upload."}}]
            check: ["?"]
            read: [{{file: src/a.cpp, start: "void f() {{", end: "}}", q: ["What?"], a: ["Adds."]}}]
            make: {{text: "Write it.", steps: [{{text: "Build.", cmd: "pio run"}}]}}
        """)
    d = sync.build_docs(repo, units, {**TRACKS, "microros": "microros/lessons"})["lessons/microros-1"]
    assert d["read"][0]["code"] == "void f() {\n  x++;\n}" and d["read"][0]["a"] == ["Adds."]
    assert d["make"]["steps"][0]["cmd"] == "pio run"
    plain = build(repo, units)["lessons/cs223a-1"]
    assert not {"do", "check_answers", "item", "reference", "read", "make"} & set(plain)  # only when the lesson has them


def test_check_wants_every_read_block_cut_and_answered():
    docs = {"lessons/microros-1": {"track": "microros", "n": 1, "prequiz": ["?"], "check": ["?"],
                                   "read": [{"file": "a.cpp", "code": None, "problem": "start line not found", "q": ["?"], "a": []}]}}
    probs = sync.check_docs(docs)
    assert any("start line not found" in p for p in probs) and any("1 questions but 0 answers" in p for p in probs)


def test_a_paper_is_an_item_tied_to_its_unit(repo, units):
    docs = build(repo, units)
    p = docs["items/p01-mppi"]
    assert p["kind"] == "paper" and p["track"] == "studio" and p["unit"] == 3
    assert p["why"].startswith("A sampling") and p["feeds"].startswith("TD-MPC2")
    assert p["lesson"] == "papers-1" and p["studio"] == "/lessons/papers/1"
    assert docs["items/studio-u03"]["papers"] == ["p01-mppi"]


def test_other_track_units_come_from_the_units_folder(repo, units):
    d = build(repo, units)["items/sim-revh"]
    assert d["kind"] == "unit" and d["track"] == "sim" and d["due"] == "2026-12-20" and d["status"] == "open"


def test_check_passes_on_good_content(repo, units):
    assert sync.check_docs(build(repo, units)) == []


def test_check_wants_every_paper_to_have_a_purpose(repo, units):
    docs = build(repo, units)
    docs["items/p01-mppi"] = {**docs["items/p01-mppi"], "why": "", "feeds": None}
    probs = sync.check_docs(docs)
    assert any("p01-mppi" in p and "why" in p for p in probs) and any("feeds" in p for p in probs)


def test_check_wants_a_paper_unit_that_exists(repo, units):
    docs = build(repo, units)
    docs["items/p01-mppi"] = {**docs["items/p01-mppi"], "unit": 11}
    assert any("unit 11" in p for p in sync.check_docs(docs))


def test_check_wants_an_artifact_on_every_unit(repo, units):
    docs = build(repo, units)
    docs["items/sim-revh"] = {**docs["items/sim-revh"], "artifact": {}}
    assert any("sim-revh" in p and "artifact" in p for p in sync.check_docs(docs))


def test_check_wants_prequiz_and_written_check_questions(repo, units):
    docs = build(repo, units)
    docs["lessons/papers-1"] = {**docs["lessons/papers-1"], "check": []}
    docs["lessons/cs223a-1"] = {**docs["lessons/cs223a-1"], "prequiz": []}
    probs = sync.check_docs(docs)
    assert any("papers-1" in p and "check" in p for p in probs)
    assert any("cs223a-1" in p and "pre-quiz" in p for p in probs)
    # CS223A's check questions are asked live by the tutor, so cs223a lessons don't need written ones
    assert not any("cs223a-2" in p for p in probs)


class FakeHub:
    def __init__(self, docs=None):
        self.docs = dict(docs or {})
        self.writes = []

    def list(self, coll):
        return {p: d for p, d in self.docs.items() if p.split("/")[0] == coll}

    def get(self, path):
        return self.docs.get(path)

    def put_many(self, docs):
        self.writes.append(dict(docs))
        self.docs.update(docs)


def test_push_creates_then_is_idempotent(repo, units):
    docs, h = build(repo, units), FakeHub()
    r1 = sync.push(h, docs)
    assert len(r1["created"]) == len(docs) and r1["updated"] == []
    r2 = sync.push(h, docs)
    assert r2 == {"created": [], "updated": [], "unchanged": len(docs)} and len(h.writes) == 1


def test_push_keeps_what_the_hub_owns(repo, units):
    docs, h = build(repo, units), FakeHub()
    sync.push(h, docs)
    h.docs["items/p01-mppi"] = {**h.docs["items/p01-mppi"], "stage": "implement", "status": "active"}
    h.docs["progress/studio-u01"] = {"exercises": {"E1": {"done": True}}}
    docs["items/p01-mppi"] = {**docs["items/p01-mppi"], "why": "A sharper why."}
    r = sync.push(h, docs)
    assert r["updated"] == ["items/p01-mppi"]
    p = h.docs["items/p01-mppi"]
    assert p["why"] == "A sharper why." and p["stage"] == "implement" and p["status"] == "active"
    assert h.docs["progress/studio-u01"] == {"exercises": {"E1": {"done": True}}}  # ticks are never pushed over


def test_dry_run_writes_nothing(repo, units):
    h = FakeHub()
    r = sync.push(h, build(repo, units), dry_run=True)
    assert r["created"] and h.writes == []


def test_pull_writes_unit_status_to_progress_md(repo, units):
    h = FakeHub({"items/studio-u01": {"kind": "unit", "track": "studio", "unit": 1, "status": "done"},
                 "items/studio-u03": {"kind": "unit", "track": "studio", "unit": 3, "status": "active"}})
    changes = sync.pull(h, repo, TRACKS)
    text = (repo / "PROGRESS.md").read_text()
    assert "| 1 | x | FK | a | r | done |" in text and "| 3 | x | Control | a | r | in progress |" in text
    assert len(changes) == 2
    assert sync.pull(h, repo, TRACKS) == []  # second pull: nothing left to change


def test_pull_logs_lessons_finished_on_the_phone(repo, units):
    h = FakeHub({
        "lessonlog/cs223a-2": {"track": "cs223a", "n": 2, "status": "done", "title": "Elementary rotations",
                               "date": "2026-12-22", "takeaway": "Curl = anticlockwise from the tip.",
                               "confusion": "Ry's sign.", "checks": [{"q": "Rz(90) x?", "a": "y"}]},
        "lessonlog/cs223a-1": {"track": "cs223a", "n": 1, "status": "done", "title": "Frames"},
    })
    sync.pull(h, repo, TRACKS)
    log = (repo / "week01/lessons/progress.md").read_text()
    assert log.count("## Lesson 1 ") == 1  # already logged by the tutor: not repeated
    assert "## Lesson 2 — Elementary rotations (2026-12-22)" in log
    assert "Takeaway: Curl = anticlockwise from the tip." in log and "Rz(90) x? — my answer: y" in log
    sync.pull(h, repo, TRACKS)
    assert (repo / "week01/lessons/progress.md").read_text().count("## Lesson 2 ") == 1


def test_pull_logs_a_lesson_done_in_studio_or_on_the_phone_once(repo, units):
    class H:
        def list(self, coll):
            return {} if coll == "items" else {"lessonlog/cs223a-2": {"track": "cs223a", "n": 2, "status": "done", "date": "2026-12-21",
                                                                     "prequiz": ["x"], "checks": []}}
    assert sync.pull(H(), repo, TRACKS) and not sync.pull(H(), repo, TRACKS)


def test_cli_check_lists_problems_and_fails(repo, units, capsys):
    (repo / "papers/lessons/lessons.yaml").write_text(
        "lessons:\n  - {n: 1, id: p01-mppi, title: MPPI, unit: 3, prequiz: [a], check: [b]}\n")
    assert sync.cli("check", repo=repo, units=units, tracks=TRACKS) == 1
    out = capsys.readouterr().out
    assert "p01-mppi: paper has no why" in out and "2 problems" in out


def test_cli_refuses_to_push_incomplete_content(repo, units, capsys):
    (repo / "papers/lessons/lessons.yaml").write_text("lessons:\n  - {n: 1, id: p01-mppi, title: MPPI, prequiz: [a], check: [b]}\n")
    h = FakeHub()
    assert sync.cli("push", repo=repo, units=units, tracks=TRACKS, hub_factory=lambda: h) == 1
    assert h.writes == [] and "Nothing pushed" in capsys.readouterr().out


def test_cli_push_reports_counts(repo, units, capsys):
    h = FakeHub()
    assert sync.cli("push", dry_run=True, repo=repo, units=units, tracks=TRACKS, hub_factory=lambda: h) == 0
    assert h.writes == [] and "would create" in capsys.readouterr().out
    assert sync.cli("push", repo=repo, units=units, tracks=TRACKS, hub_factory=lambda: h) == 0
    assert sync.cli("push", repo=repo, units=units, tracks=TRACKS, hub_factory=lambda: h) == 0
    assert "0 created, 0 updated" in capsys.readouterr().out.splitlines()[-1]


def test_cli_pull_reports_changes(repo, units, capsys):
    h = FakeHub({"items/studio-u03": {"kind": "unit", "track": "studio", "unit": 3, "status": "active"}})
    assert sync.cli("pull", repo=repo, units=units, tracks=TRACKS, hub_factory=lambda: h) == 0
    assert "week 3: todo -> in progress" in capsys.readouterr().out


def test_main_has_a_sync_command(monkeypatch):
    from studio import __main__ as cli_main
    seen = {}
    monkeypatch.setattr(sync, "cli", lambda action, dry_run=False, **kw: seen.update(action=action, dry=dry_run) or 0)
    assert cli_main.main(["sync", "push", "--dry-run"]) == 0
    assert seen == {"action": "push", "dry": True}


def test_manim_lessons_need_neither_prequiz_nor_checks():
    # ManimGL lessons read source with the tutor, whose Predict step asks the questions live
    docs = {"lessons/manim-1": {"track": "manim", "n": 1, "prequiz": [], "check": []}}
    assert sync.check_docs(docs) == []


def test_a_track_tied_to_a_week_puts_its_lessons_in_that_unit(repo, units):
    docs = sync.build_docs(repo, units, TRACKS, track_units={"cs223a": 1})
    assert docs["lessons/cs223a-2"]["unit"] == 1
    assert docs["lessons/papers-1"]["unit"] == 3  # a lesson's own unit wins
    assert "unit" not in sync.build_docs(repo, units, TRACKS)["lessons/cs223a-2"]


def test_studio_track_units_come_from_the_registry():
    assert sync.studio_track_units()["cs223a"] == 1
    assert "manim" not in sync.studio_track_units()


def test_a_taught_lesson_sends_its_teaching_and_only_the_video_title_to_the_hub(repo, units, tmp_path, monkeypatch):
    from studio.services import videos
    monkeypatch.setattr(videos, "by_id", lambda vid: {"id": vid, "title": "One node", "summary": "The picture.",
                                                      "full": {"path": "videos/m/x.mp4", "mtime": 1}, "file": "videos/m/x.py"})
    code = tmp_path / "fw"
    put(code, "cpp_basics/a.cpp", "int main() {\n  return 0;\n}\n")
    put(repo, "microros/lessons/lessons.yaml", f"""
        code_root: {code}
        lessons:
          - n: 0
            title: C++
            video: microros-l0
            teach: [{{title: Functions, text: "A body.", code: {{file: cpp_basics/a.cpp, start: "int main() {{", end: "}}"}}}}]
            do: [{{text: "Compile."}}]
            check: ["?"]
        """)
    d = sync.build_docs(repo, units, {**TRACKS, "microros": "microros/lessons"})["lessons/microros-0"]
    assert d["video"] == {"id": "microros-l0", "title": "One node", "summary": "The picture."}  # no laptop path
    assert "video_info" not in d
    assert d["teach"][0]["code"] == "int main() {\n  return 0;\n}"
    assert sync.check_docs({"lessons/microros-0": d}) == []  # taught first: no pre-quiz wanted


def test_check_flags_teach_code_that_could_not_be_cut():
    docs = {"lessons/microros-0": {"track": "microros", "n": 0, "do": [{"text": "x"}], "check": ["?"],
                                   "teach": [{"title": "T", "text": "t", "file": "a.cpp", "code": None, "problem": "no such file"}]}}
    assert any("teach section 1: no such file" in p for p in sync.check_docs(docs))
