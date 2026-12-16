"""Paths and persisted settings."""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path

from manip.so101 import REPO_ROOT as _DEFAULT_ROOT

REPO_ROOT = Path(os.environ.get("STUDIO_REPO_ROOT", _DEFAULT_ROOT)).resolve()
STUDIO_DIR = REPO_ROOT / ".studio"
CACHE_DIR = STUDIO_DIR / "cache"
DB_PATH = STUDIO_DIR / f"{os.environ.get('STUDIO_DB', 'studio')}.db"  # STUDIO_DB=e2e for tests
# test runs (STUDIO_DB=e2e) keep their crash log and note backups apart from yours
RUN_SUFFIX = "" if os.environ.get("STUDIO_DB", "studio") == "studio" else f"-{os.environ['STUDIO_DB']}"
SETTINGS_PATH = STUDIO_DIR / "settings.json"
UI_DIST = REPO_ROOT / "studio-ui" / "dist"
DEFAULT_PORT = 8765

DEFAULT_SETTINGS: dict = {
    "claude_path": "",  # empty = auto-detect
    "tutor_effort": "medium",  # low | medium | high | xhigh | max
    "tutor_model": "",  # empty = your Claude Code default
    "tutor_hint_level": "hints-first",  # hints-first | direct
    "watch_tests": False,
    "study_tracking": True,
    "robot_port": "",
    "robot_id": "follower_arm",
    "motion_max_speed_deg_s": 30.0,
    "motion_limit_margin_deg": 3.0,
    "manim_python": "",  # empty = this Python (.venv); set to another python.exe only for a separate ManimGL venv
}

_lock = threading.Lock()


def week_dir(n: int) -> Path:
    return REPO_ROOT / f"week{n:02d}"


def load_settings() -> dict:
    with _lock:
        data = dict(DEFAULT_SETTINGS)
        if SETTINGS_PATH.exists():
            try:
                data.update(json.loads(SETTINGS_PATH.read_text(encoding="utf-8")))
            except (OSError, ValueError):
                pass
        return data


def save_settings(update: dict) -> dict:
    current = load_settings()
    current.update({k: v for k, v in update.items() if k in DEFAULT_SETTINGS})
    with _lock:
        STUDIO_DIR.mkdir(parents=True, exist_ok=True)
        SETTINGS_PATH.write_text(json.dumps(current, indent=2), encoding="utf-8")
    return current
