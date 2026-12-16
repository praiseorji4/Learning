"""The `manimgl` launcher (manip.manim_run): argument handling only, no ManimGL needed."""
import os
import sys
from pathlib import Path

import pytest

from manip import manim_run
from manip.manim_run import REPO_ROOT, build_argv, media_dir_for


def test_media_dir_is_next_to_the_scene_file():
    script = REPO_ROOT / "week01" / "lessons" / "lesson_02_x.py"
    assert media_dir_for(script) == REPO_ROOT / "week01" / "lessons" / "media" / "lesson_02_x"


def test_scene_file_becomes_repo_relative_with_os_separator():
    argv, script = build_argv(["week01/lessons/lesson_02_x.py", "TurnAboutZ"], REPO_ROOT)
    assert argv == [os.path.join("week01", "lessons", "lesson_02_x.py"), "TurnAboutZ"]
    assert script == (REPO_ROOT / "week01" / "lessons" / "lesson_02_x.py").resolve()


def test_relative_to_a_subfolder_cwd():
    argv, _ = build_argv(["lesson_02_x.py", "S"], REPO_ROOT / "week01" / "lessons")
    assert argv[0] == os.path.join("week01", "lessons", "lesson_02_x.py")


def test_absolute_path_inside_repo_is_made_relative():
    p = REPO_ROOT / "src" / "manip" / "anim" / "smoke.py"
    argv, _ = build_argv([str(p), "SmokeTest"], Path.cwd())
    assert argv[0] == os.path.join("src", "manip", "anim", "smoke.py")


def test_file_outside_repo_stays_absolute(tmp_path):
    p = tmp_path / "scratch.py"
    argv, script = build_argv([str(p), "S"], Path.cwd())
    assert argv[0] == str(p.resolve()) and script == p.resolve()


@pytest.mark.parametrize("flag", ["-w", "--write_file", "-o", "-a"])
def test_writing_adds_video_dir_next_to_the_file(flag):
    argv, script = build_argv(["week01/lessons/lesson_02_x.py", "S", flag], REPO_ROOT)
    assert argv[-2:] == ["--video_dir", str(media_dir_for(script))]


def test_live_window_gets_no_video_dir():
    argv, _ = build_argv(["week01/lessons/lesson_02_x.py", "S"], REPO_ROOT)
    assert "--video_dir" not in argv


def test_own_video_dir_is_kept():
    argv, _ = build_argv(["a.py", "S", "-w", "--video_dir", "out"], REPO_ROOT)
    assert argv.count("--video_dir") == 1 and argv[-1] == "out"


def test_flags_and_no_file_are_passed_through():
    argv, script = build_argv(["--version"], REPO_ROOT)
    assert argv == ["--version"] and script is None


def test_missing_file_is_reported_without_importing_manimlib(capsys):
    before = "manimlib" in sys.modules
    assert manim_run.main(["week01/lessons/no_such_lesson.py", "S"]) == 2
    assert "No such scene file" in capsys.readouterr().err
    assert ("manimlib" in sys.modules) == before
