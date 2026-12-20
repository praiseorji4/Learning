"""Lesson tracks: tutor-led lesson series, each with its own folder, lesson list, prompt and progress.

  cs223a  CS223A rigid-body kinematics (week01/lessons): the Week 1 lessons
  manim   Learn ManimGL (learn_manim/lessons): 3Blue1Brown's manim, read from its source
  mujoco, papers, cyberwave: the simulator, one paper per unit, and the platform SignBridge runs on
  microros: the Yahboom board's micro-ROS lessons, guided: each lesson's `do` steps are done on its own page

A track folder holds lessons.yaml (the list), TUTOR_PROMPT.md (how to teach), progress.md (the tutor's
memory) and the lesson_*.py / helpers.py files the tutor writes. The tutor can write only there.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from studio.config import REPO_ROOT


@dataclass(frozen=True)
class Track:
    id: str
    title: str        # "CS223A lessons"
    short: str        # "CS223A", used in "CS223A lesson 3 of 8"
    subtitle: str
    dir: str          # repo-relative folder
    week: int | None  # the week the track belongs to (tutor context), if any
    steps: tuple[str, ...]

    @property
    def path(self) -> Path:
        return REPO_ROOT / self.dir


STEPS = ("Picture", "Predict", "Run", "Symbols", "Check", "Break it", "Questions")

TRACKS: dict[str, Track] = {
    "cs223a": Track("cs223a", "CS223A lessons", "CS223A", "3D rigid-body kinematics, picture first",
                    "week01/lessons", 1, STEPS),
    "manim": Track("manim", "Learn ManimGL", "ManimGL", "3Blue1Brown's manim, read from its own source",
                   "learn_manim/lessons", None,
                   ("Picture", "Predict", "Run", "Source", "Check", "Break it", "Questions")),
    "mujoco": Track("mujoco", "MuJoCo lessons", "MuJoCo", "The simulator, from mjModel to dynamics, with the docs open",
                    "mujoco/lessons", None,
                    ("Picture", "Predict", "Run", "Docs", "Check", "Break it", "Questions")),
    "cyberwave": Track("cyberwave", "Cyberwave lessons", "Cyberwave", "The platform SignBridge runs on, from API key to the real arm",
                       "cyberwave/lessons", None,
                       ("Picture", "Predict", "Run", "Docs", "Check", "Break it", "Questions")),
    "microros": Track("microros", "micro-ROS lessons", "micro-ROS", "The Yahboom board, from a counter to one wheel",
                      "microros/lessons", None,
                      ("Guess", "Do", "Answer", "What stuck")),
    "papers": Track("papers", "Paper lessons", "Paper", "One paper per unit, read for the question that unit asks",
                    "papers/lessons", None,
                    ("Why here", "Predict", "Read", "Explain", "Check", "Implement", "Questions")),
}
DEFAULT = "cs223a"


def get_track(tid: str) -> Track:
    """The track called `tid`; KeyError if there is none."""
    return TRACKS[tid]


def load_lessons(track: Track) -> list[dict]:
    p = track.path / "lessons.yaml"
    if not p.exists():
        return []
    from studio.services import guided  # read blocks are cut from their source files on every load
    return guided.resolve(yaml.safe_load(p.read_text(encoding="utf-8")) or {})


def track_for_script(p: Path) -> Track | None:
    """The track whose folder directly holds file p (lesson scripts live at the top of a track folder)."""
    parent = p.resolve().parent
    for t in TRACKS.values():
        if parent == t.path.resolve():
            return t
    return None
