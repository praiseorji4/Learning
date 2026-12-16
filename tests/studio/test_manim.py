"""ManimGL in Studio: reading scene files, the commands it builds, status. Never imports manimlib."""
import sys
import textwrap

import pytest

from manip.manim_run import media_dir_for
from studio.config import REPO_ROOT
from studio.services import manim


def write(tmp_path, name, src):
    p = tmp_path / name
    p.write_text(textwrap.dedent(src), encoding="utf-8")
    return p


def test_is_manim_file(tmp_path):
    assert manim.is_manim_file(write(tmp_path, "a.py", "from manimlib import *\n"))
    assert manim.is_manim_file(write(tmp_path, "b.py", "from manip.anim import Frame3D\n"))
    assert manim.is_manim_file(write(tmp_path, "c.py", "import manimlib.constants\n"))
    assert not manim.is_manim_file(write(tmp_path, "d.py", "import matplotlib.pyplot as plt\n"))
    assert not manim.is_manim_file(write(tmp_path, "e.py", "def broken(:\n"))


def test_scene_names_in_source_order(tmp_path):
    p = write(tmp_path, "l.py", """
        from manimlib import *
        from manip.anim import LessonScene
        class Zeta(LessonScene):
            pass
        class Base(InteractiveScene):
            pass
        class Child(Base):
            pass
        class Helper:
            pass
        class Alpha(manimlib.Scene):
            pass
    """)
    assert manim.scene_names(p) == ["Zeta", "Base", "Child", "Alpha"]


def test_scenes_in_order_wins(tmp_path):
    p = write(tmp_path, "l.py", """
        from manimlib import *
        class A(Scene): pass
        class B(Scene): pass
        SCENES_IN_ORDER = [B, A]
    """)
    assert manim.scene_names(p) == ["B", "A"]


def test_scene_names_of_broken_or_plain_files(tmp_path):
    assert manim.scene_names(write(tmp_path, "x.py", "class A(Scene:\n")) == []
    assert manim.scene_names(write(tmp_path, "y.py", "x = 1\n")) == []


def test_check_scene(tmp_path):
    one = write(tmp_path, "one.py", "from manimlib import *\nclass Only(Scene): pass\n")
    two = write(tmp_path, "two.py", "from manimlib import *\nclass A(Scene): pass\nclass B(Scene): pass\n")
    assert manim.check_scene(one, None) == "Only"
    assert manim.check_scene(two, "B") == "B"
    with pytest.raises(ValueError, match="pick one: A, B"):
        manim.check_scene(two, None)
    for bad in ("C", "-o", "A; rm", "../A"):
        with pytest.raises(ValueError, match="no scene"):
            manim.check_scene(two, bad)
    with pytest.raises(ValueError, match="defines no scene"):
        manim.check_scene(write(tmp_path, "none.py", "from manimlib import *\n"), None)


def test_commands(monkeypatch):
    monkeypatch.setattr(manim, "load_settings", lambda: {"manim_python": ""})
    p = REPO_ROOT / "week01" / "lessons" / "lesson_02_x.py"
    assert manim.live_command(p, "S") == [sys.executable, "-m", "manip.manim_run", "week01/lessons/lesson_02_x.py", "S"]
    assert manim.render_command(p, "S")[-4:] == ["S", "-w", "-l", "--prerun"]
    assert manim.render_command(p, "S", "medium")[-3:] == ["-w", "-m", "--prerun"]
    assert manim.render_command(p, "S", still=True)[-3:] == ["-w", "-l", "-s"]
    with pytest.raises(ValueError):
        manim.render_command(p, "S", "ultra")


def test_manim_python_setting(monkeypatch):
    monkeypatch.setattr(manim, "load_settings", lambda: {"manim_python": r"C:\other\python.exe"})
    assert manim.live_command(REPO_ROOT / "a.py", "S")[0] == r"C:\other\python.exe"


def test_outputs_and_partial_cleanup(tmp_path):
    root = REPO_ROOT / ".studio" / "pytest-manim-outputs"
    p = root / "lesson_09_x.py"
    try:
        media = media_dir_for(p)
        media.mkdir(parents=True)
        (media / "S.mp4").write_bytes(b"fake")
        (media / "S_temp.mp4").write_bytes(b"half")
        out = manim.outputs(p, "S")
        assert out["video"]["path"] == ".studio/pytest-manim-outputs/media/lesson_09_x/S.mp4"
        assert out["video"]["size"] == 4 and out["still"] is None
        manim.clear_partial(p, "S")
        assert not (media / "S_temp.mp4").exists() and (media / "S.mp4").exists()
    finally:
        import shutil
        shutil.rmtree(root, ignore_errors=True)


def test_progress_and_output_cleaning():
    assert manim.parse_progress("S.mp4 2 Waiting :  52%|#####2    | 86/165 [00:06<00:01]") == 52
    assert manim.parse_progress("0%|  | 0/165\r 100%|##| 165/165") == 100
    assert manim.parse_progress("Writing \\pi...") is None
    assert manim.clean_output("\x1b[32mManimGL v1.7.2\x1b[0m\nold\rnew\n") == "ManimGL v1.7.2\nnew\n"


def test_status_does_not_import_manimlib():
    before = "manimlib" in sys.modules
    st = manim.status()
    assert set(st) >= {"installed", "version", "clone", "pinned", "on_pin", "tools", "smoke"}
    assert st["pinned"] == manim.PINNED_REF
    assert ("manimlib" in sys.modules) == before


# --- Linux: uv venvs have no pip; hints name apt packages ---------------------------------------------
def test_pip_command_uses_pip_when_the_python_has_it(monkeypatch):
    from studio.services import manim as m
    monkeypatch.setattr(m, "_has_pip", lambda py: True)
    assert m.pip_install_command("/v/bin/python") == ["/v/bin/python", "-m", "pip", "install"]


def test_pip_command_falls_back_to_uv_for_a_venv_without_pip(monkeypatch):
    from studio.services import manim as m
    monkeypatch.setattr(m, "_has_pip", lambda py: False)
    monkeypatch.setattr(m.shutil, "which", lambda t: "/usr/bin/uv" if t == "uv" else None)
    assert m.pip_install_command("/v/bin/python") == ["/usr/bin/uv", "pip", "install", "--python", "/v/bin/python"]


def test_install_hints_name_apt_packages_on_linux(monkeypatch):
    from studio.services import manim as m
    h = m.install_hints("linux")
    assert "apt install" in h["latex"] and "cm-super" in h["fonts"] and "MiKTeX" not in " ".join(h.values())
    assert "MiKTeX" in m.install_hints("win32")["latex"]
