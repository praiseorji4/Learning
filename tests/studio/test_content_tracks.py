"""The MuJoCo and paper lesson tracks: registered, loadable, and purposeful (every paper serves a unit)."""
from studio.config import REPO_ROOT
import pytest
import yaml
from pathlib import Path

from studio.services import sync, tracks


def test_mujoco_and_papers_are_lesson_tracks():
    for tid in ("mujoco", "papers"):
        t = tracks.get_track(tid)
        assert (t.path / "TUTOR_PROMPT.md").exists() and (t.path / "progress.md").exists()
        lessons = tracks.load_lessons(t)
        assert lessons and [les["n"] for les in lessons] == list(range(1, len(lessons) + 1))
        for les in lessons:
            assert les["file"].endswith(".py") and les["prequiz"] and les.get("check"), (tid, les["n"])


def test_every_paper_names_its_unit_why_and_feeds():
    papers = tracks.load_lessons(tracks.get_track("papers"))
    for p in papers:
        assert p["id"] and 1 <= p["unit"] <= 12 and p["why"].strip() and p["feeds"].strip(), p["n"]
    # papers run in programme order
    assert [p["unit"] for p in papers] == sorted(p["unit"] for p in papers)


def test_the_whole_programme_passes_the_content_check():
    docs = sync.build_docs(REPO_ROOT, REPO_ROOT / "no-units-here", sync.studio_tracks(), sync.studio_track_units())
    assert sync.check_docs(docs) == []
    assert {d["unit"] for d in docs.values() if d.get("kind") == "paper"} == {3, 4, 5, 7, 8, 9, 10, 12}


def test_cyberwave_is_a_lesson_track_built_from_docs_that_were_read():
    t = tracks.get_track("cyberwave")
    assert t.dir == "cyberwave/lessons"
    assert (t.path / "TUTOR_PROMPT.md").exists() and (t.path / "progress.md").exists()
    lessons = tracks.load_lessons(t)
    assert [les["n"] for les in lessons] == [1, 2, 3]
    for les in lessons:
        assert les["file"].endswith(".py") and les["prequiz"] and les.get("check"), les["n"]
        for r in les["readings"]:
            # web readings only, each a docs page checked on 19 Dec (hello-robot is a 404, so it is not used)
            assert r["url"].startswith("https://") and "hello-robot" not in r["url"], r


def test_microros_is_a_guided_track_that_needs_no_chat():
    """The user's rule: if they need to come to the Claude Code chat, the lesson is not good enough."""
    t = tracks.get_track("microros")
    assert t.dir == "microros/lessons"
    assert (t.path / "TUTOR_PROMPT.md").exists() and (t.path / "progress.md").exists()
    lessons = tracks.load_lessons(t)
    assert [les["n"] for les in lessons] == [0, 1, 2, 3, 4, 5, 6, 7]  # 0 is C++, 1..5 are -DLESSON=1..5, 6 and 7 deeper
    for les in lessons:
        n = les["n"]
        assert les["learn"].strip() and les["do"], n
        assert not les.get("prequiz"), n  # taught first: no questions before the teaching
        assert len(les["check"]) == len(les["check_answers"]) >= 2, n
        assert les["item"].startswith("hw-microros-"), n
        for s in les["do"]:
            assert s["text"].strip(), (n, s)
            if "cmd" in s:  # every command says what success looks like, or what to look for
                assert s.get("see", "").strip() or s.get("if"), (n, s["cmd"])
        if 1 <= n <= 5:
            assert any(f"LESSON={n}" in s.get("cmd", "") for s in les["do"]), n  # uploads its own firmware lesson
        text = yaml.safe_dump(les).lower()
        for banned in ("ask claude", "claude code", "this chat", "ask me"):
            assert banned not in text, (n, banned)
    bench = lessons[7]["do"]  # lesson 7 rebuilds the bench in a throwaway account and removes it at the end
    assert "sudo adduser robotlab" in bench[0]["cmd"] and "deluser --remove-home robotlab" in bench[-1]["cmd"]
    assert any("uv tool install platformio" in s.get("cmd", "") for s in bench)
    assert any("build_agent.sh" in s.get("cmd", "") for s in bench)
    assert any("-t upload" in s.get("cmd", "") for s in bench)
    first = lessons[1]
    assert any("read_flash" in s.get("cmd", "") for s in first["do"])  # the backup comes before the first upload
    assert next(i for i, s in enumerate(first["do"]) if "read_flash" in s.get("cmd", "")) < \
        next(i for i, s in enumerate(first["do"]) if "-t upload" in s.get("cmd", ""))


ROBOT = Path.home() / "robot" / "firmware" / "microros_lessons"


@pytest.mark.skipif(not ROBOT.exists(), reason="the firmware lives in ~/robot on the laptop")
def test_microros_read_blocks_cover_every_line_of_code(tmp_path):
    """Mastery: every code line of every lesson file and every shared header is read and asked about somewhere.
    Checked against the firmware as committed in ~/robot, since a Break it step may be half done in the live files."""
    import subprocess
    from studio.services import guided
    archive = subprocess.run(["git", "-C", str(ROBOT), "archive", "HEAD", "."], capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(tmp_path)], input=archive, check=True)
    root = tmp_path
    t = tracks.get_track("microros")
    lessons = yaml.safe_load((t.path / "lessons.yaml").read_text(encoding="utf-8"))["lessons"]
    covered: dict[str, set[int]] = {}
    for les in lessons:
        for b in [guided.cut(root, blk) for blk in les.get("read") or []]:
            assert b["code"] is not None, (les["n"], b.get("problem"))
            assert b["q"] and len(b["q"]) == len(b["a"]), (les["n"], b["file"])
            assert all(isinstance(x, str) for x in b["q"] + b["a"]), (les["n"], b["file"])  # a stray ": " makes a dict
            covered.setdefault(b["file"], set()).update(range(b["first_line"], b["last_line"] + 1))
    files = [f"src/{p.name}" for p in sorted((ROBOT / "src").glob("lesson*.cpp"))]
    files += ["include/lesson.h", "include/lesson_common.h", "include/yb_pins.h", "platformio.ini"]
    for f in files:
        text = (root / f).read_text(encoding="utf-8")
        lines = guided.code_lines(text) if f != "platformio.ini" else [
            i for i, line in enumerate(text.replace("\r\n", "\n").split("\n"), 1) if line.strip() and not line.strip().startswith(";")]
        missing = [n for n in lines if n not in covered.get(f, set())]
        assert not missing, f"{f}: lines {missing} are not in any read block"


@pytest.mark.skipif(not ROBOT.exists(), reason="the firmware lives in ~/robot on the laptop")
def test_microros_make_steps_fade_from_skeleton_to_blank():
    lessons = {les["n"]: les for les in tracks.load_lessons(tracks.get_track("microros"))}
    for n in range(1, 6):
        m = lessons[n]["make"]
        cmds = " ".join(s.get("cmd", "") for s in m["steps"])
        assert f"-DLESSON=10{n}" in cmds and f"my_lesson{n}.cpp" in cmds and "diff" in cmds, n
        if n <= 2:
            sk = ROBOT / m["skeleton"]
            assert sk.exists(), n
            code = [ln for ln in sk.read_text().splitlines() if ln.strip() and not ln.strip().startswith(("//", "#include"))]
            assert f"#if LESSON == 10{n}" in sk.read_text()
            assert not any(k in ln for ln in code for k in ("rcl_publish", "RCCHECK(", "rclc_", "digitalWrite")), n  # gaps only
        else:
            assert "skeleton" not in m, n  # from lesson 3: a blank file


def test_microros_text_is_never_cut_short_by_a_yaml_comment():
    """An unquoted value that contains " #" ends there: "had no #if around them?" loads as "had no"."""
    raw = (tracks.get_track("microros").path / "lessons.yaml").read_text(encoding="utf-8")
    lines = raw.split("\n")
    cut: list[str] = []

    def walk(node, key=None):
        if isinstance(node, yaml.MappingNode):
            for k, v in node.value:
                walk(v, k.value)
        elif isinstance(node, yaml.SequenceNode):
            for v in node.value:
                walk(v, key)
        elif node.style is None and key not in ("code_root", "start", "end"):  # a plain scalar, outside the anchors
            rest = lines[node.end_mark.line][node.end_mark.column:]
            if "#" in rest:
                cut.append(f"line {node.end_mark.line + 1}: {node.value!r} then {rest.strip()!r}")

    walk(yaml.compose(raw))
    assert not cut, "\n".join(cut)


def test_microros_lessons_0_and_1_teach_before_they_ask():
    """The user's order: a video, then teaching in depth, then a task, and questions only at the end."""
    from studio.services import videos
    lessons = {les["n"]: les for les in tracks.load_lessons(tracks.get_track("microros"))}
    for n in (0, 1):
        les = lessons[n]
        assert les.get("video") and videos.by_id(les["video"]), n  # listed in videos/microros/videos.yaml
        assert len(les.get("teach") or []) >= 3, n
        for t in les["teach"]:
            assert t["title"].strip() and len(t["text"].split()) >= 40, (n, t["title"])  # teaching, not a caption
            assert t.get("code", "") is not None, (n, t["title"], t.get("problem"))
        for b in les.get("read") or []:
            assert len((b.get("explain") or "").split()) >= 25, (n, b["file"], b.get("first_line"))
        assert les.get("make"), n  # the task


@pytest.mark.skipif(not ROBOT.exists(), reason="the C++ examples live in ~/robot on the laptop")
def test_lesson_0_examples_compile_and_print_what_the_page_says(tmp_path):
    import shutil
    import subprocess
    if not shutil.which("g++"):
        pytest.skip("no g++")
    les = next(x for x in tracks.load_lessons(tracks.get_track("microros")) if x["n"] == 0)
    ran = 0
    for t in les["teach"]:
        if not (t.get("file", "").startswith("cpp_basics/") and t.get("see")):
            continue
        exe = tmp_path / f"ex{ran}"
        res = subprocess.run(["g++", "-std=c++17", "-Wall", "-o", str(exe), str(ROBOT / t["file"])],
                             capture_output=True, text=True)
        assert res.returncode == 0, (t["file"], res.stderr)
        out = subprocess.run([str(exe)], capture_output=True, text=True, timeout=10)
        assert out.stdout.strip() == t["see"].strip(), (t["file"], out.stdout)
        ran += 1
    assert ran >= 6
    sk = ROBOT / les["make"]["skeleton"]
    res = subprocess.run(["g++", "-std=c++17", "-fsyntax-only", str(sk)], capture_output=True, text=True)
    assert res.returncode == 0, res.stderr  # the task skeleton builds as it is, gaps and all
