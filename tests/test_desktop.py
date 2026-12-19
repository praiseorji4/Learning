"""Studio as a desktop app: a systemd user service starts it at login, an app-menu entry opens it,
and ./studio opens the running copy instead of failing on the busy port."""
import http.server
import os
import socket
import stat
import subprocess
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="systemd and .desktop files are Linux")


def stub(bin_dir: Path, name: str, log: Path) -> None:
    p = bin_dir / name
    p.write_text(f'#!/bin/sh\necho "{name} $*" >> "{log}"\n')
    p.chmod(p.stat().st_mode | stat.S_IEXEC)


def run_install(tmp_path):
    home, bins, log = tmp_path / "home", tmp_path / "bin", tmp_path / "calls.log"
    home.mkdir(); bins.mkdir()
    for n in ("systemctl", "update-desktop-database", "gtk-update-icon-cache"):
        stub(bins, n, log)
    env = {**os.environ, "HOME": str(home), "XDG_DATA_HOME": "", "XDG_CONFIG_HOME": "", "PATH": f"{bins}:{os.environ['PATH']}"}
    r = subprocess.run([str(ROOT / "desktop" / "install.sh")], env=env, capture_output=True, text=True, timeout=30)
    return r, home, log


def test_install_writes_the_service_the_menu_entry_and_the_icon(tmp_path):
    r, home, log = run_install(tmp_path)
    assert r.returncode == 0, r.stderr
    unit = (home / ".config/systemd/user/study-studio.service").read_text()
    assert f"ExecStart={ROOT}/.venv/bin/python -m studio serve --no-browser" in unit
    assert "UnsetEnvironment=PYTHONPATH" in unit and "WantedBy=default.target" in unit
    assert "Environment=PYTHONUNBUFFERED=1" in unit  # so journalctl shows the hub status line
    entry = (home / ".local/share/applications/study-studio.desktop").read_text()
    assert f"Exec={ROOT}/desktop/open-studio" in entry and "Icon=study-studio" in entry
    assert (home / ".local/share/icons/hicolor/scalable/apps/study-studio.svg").exists()
    calls = log.read_text()
    assert "systemctl --user daemon-reload" in calls and "systemctl --user enable --now study-studio.service" in calls


def test_uninstall_removes_what_install_wrote(tmp_path):
    r, home, log = run_install(tmp_path)
    env = {**os.environ, "HOME": str(home), "XDG_DATA_HOME": "", "XDG_CONFIG_HOME": "", "PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}"}
    u = subprocess.run([str(ROOT / "desktop" / "uninstall.sh")], env=env, capture_output=True, text=True, timeout=30)
    assert u.returncode == 0, u.stderr
    assert not (home / ".config/systemd/user/study-studio.service").exists()
    assert not (home / ".local/share/applications/study-studio.desktop").exists()
    assert "systemctl --user disable --now study-studio.service" in log.read_text()


@pytest.fixture()
def running_studio():
    """Something answering on a free port, standing in for the Studio the service started."""
    s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
    srv = http.server.HTTPServer(("127.0.0.1", port), http.server.SimpleHTTPRequestHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield port
    srv.shutdown()


def test_studio_opens_the_running_copy_instead_of_starting_a_second(running_studio, tmp_path):
    env = {**os.environ, "STUDIO_PORT": str(running_studio), "STUDIO_OPEN": "echo OPENED"}
    r = subprocess.run([str(ROOT / "studio")], cwd=tmp_path, env=env, capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    assert f"OPENED http://127.0.0.1:{running_studio}/" in r.stdout
    assert "already running" in r.stdout
