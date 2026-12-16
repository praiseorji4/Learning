"""Robotics drawing toolkit for ManimGL (3Blue1Brown's manim) lesson scenes.

Use it in a scene file like this:

    from manimlib import *
    from manip.anim import LessonScene, Frame3D, LiveMatrix, AngleSlider, robot_view

The rule: the toolkit DRAWS, your lesson COMPUTES. Every piece takes numbers your own numpy code
worked out (a rotation matrix R, a 4x4 transform T, a list of joint positions) and draws them.
The maths stays in your lesson's helpers.py.

Read STYLE.md (next to this file) before writing a scene.

Importing manimlib reads the command line, so this package only imports a piece (and manimlib with it)
when you first ask for that piece. style, texutil and camera never import manimlib.
"""
from __future__ import annotations

import importlib

# name -> the module (in this folder) that defines it
_WHERE = {
    "AXIS_COLORS": "style", "AXIS_LETTERS": "style", "ARROW_LEN": "style", "FADED_OPACITY": "style",
    "fmt_num": "texutil", "clean": "texutil", "matrix_tex": "texutil", "reading_time": "texutil",
    "ROBOT_VIEW": "camera", "TOP_VIEW": "camera", "SIDE_VIEW": "camera",
    "robot_view": "camera", "top_view": "camera", "side_view": "camera",
    "LessonScene": "lesson_scene",
    "SectionScene": "captions",
    "SolidArrow": "frames", "Frame3D": "frames", "Frame2D": "frames",
    "LiveMatrix": "matrix",
    "AngleSlider": "controls",
    "TurnArc": "arcs",
    "PlanarArm": "chain", "TransformChain": "chain",
}
__all__ = sorted(_WHERE)


def __getattr__(name: str):
    """Import the module that holds `name` the first time someone asks for it."""
    if name in _WHERE:
        module = importlib.import_module(f"{__name__}.{_WHERE[name]}")
        return getattr(module, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
