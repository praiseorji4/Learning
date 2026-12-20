"""The MuJoCo and paper lesson tracks: registered, loadable, and purposeful (every paper serves a unit)."""
from studio.config import REPO_ROOT
import yaml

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
    assert [les["n"] for les in lessons] == [1, 2, 3, 4, 5]  # the same numbers as -DLESSON=1..5
    for les in lessons:
        n = les["n"]
        assert les["learn"].strip() and les["prequiz"] and les["do"], n
        assert len(les["check"]) == len(les["check_answers"]) >= 2, n
        assert les["item"].startswith("hw-microros-"), n
        for s in les["do"]:
            assert s["text"].strip(), (n, s)
            if "cmd" in s:  # every command says what success looks like, or what to look for
                assert s.get("see", "").strip() or s.get("if"), (n, s["cmd"])
        assert any(f"LESSON={n}" in s.get("cmd", "") for s in les["do"]), n  # uploads its own firmware lesson
        text = yaml.safe_dump(les).lower()
        for banned in ("ask claude", "claude code", "this chat", "ask me"):
            assert banned not in text, (n, banned)
    first = lessons[0]
    assert any("read_flash" in s.get("cmd", "") for s in first["do"])  # the backup comes before the first upload
    assert next(i for i, s in enumerate(first["do"]) if "read_flash" in s.get("cmd", "")) < \
        next(i for i, s in enumerate(first["do"]) if "-t upload" in s.get("cmd", ""))
