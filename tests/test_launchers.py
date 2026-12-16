"""The Linux launchers (./studio, ./manimgl) run the repo's .venv Python with ROS's PYTHONPATH cleared.

When ROS's setup.bash is sourced, PYTHONPATH points at /opt/ros/.../python3.14/site-packages, which
injects incompatible packages into the 3.12 venv (pytest then fails to load launch_testing).
"""
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="bash launchers are for Linux")


@pytest.mark.parametrize("name", ["studio", "manimgl"])
def test_launcher_ignores_a_polluted_pythonpath(tmp_path, name):
    poison = tmp_path / "poison"
    (poison / "studio").mkdir(parents=True)
    (poison / "studio" / "__init__.py").write_text("raise ImportError('PYTHONPATH leaked into the venv')\n")
    (poison / "manip").mkdir()
    (poison / "manip" / "__init__.py").write_text("raise ImportError('PYTHONPATH leaked into the venv')\n")
    env = {**os.environ, "PYTHONPATH": str(poison)}
    r = subprocess.run([str(ROOT / name), "--help"], cwd=tmp_path, env=env, capture_output=True, text=True, timeout=60)
    assert "leaked" not in r.stdout + r.stderr
    if name == "studio":  # manimgl --help exits 1 until `studio setup manim` has run
        assert r.returncode == 0, r.stderr


def test_launchers_are_executable():
    for name in ("studio", "manimgl"):
        assert os.access(ROOT / name, os.X_OK), name
