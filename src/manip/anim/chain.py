"""Arms: draw what your forward-kinematics code computes.

    arm = PlanarArm(lambda: joint_points(q1.get_radians(), q2.get_radians()))   # your FK -> points
    chain = TransformChain(lambda: [T01, T02, T03])                             # your 4x4s -> frames

PlanarArm draws links (grey bars) between the points, joints (dots) at them and the tool (yellow).
TransformChain draws a small frame at each 4x4 transform T: R = T[:3, :3], origin = T[:3, 3].
"""
from __future__ import annotations

import numpy as np
from manimlib import GREY_B, WHITE, YELLOW, Dot, Group, Line, VGroup

from manip.anim.frames import Frame3D


def _as_3d(p) -> np.ndarray:
    """A point as (x, y, z): a 2-number point gets z = 0."""
    p = np.asarray(p, dtype=float)
    return np.append(p, 0.0) if p.shape == (2,) else p


class PlanarArm(VGroup):
    def __init__(self, get_points, link_width=8, link_color=GREY_B, joint_color=WHITE, tool_color=YELLOW):
        """get_points() returns the base, each joint, then the tool tip, as (x, y) or (x, y, z) points."""
        self.get_points = get_points
        self.arm_style = dict(link_width=link_width, link_color=link_color, joint_color=joint_color,
                              tool_color=tool_color)
        # Draw it once (links, joints, tool); after that, _redraw only moves the pieces
        super().__init__(*self._draw().submobjects)
        self.add_updater(lambda m: m._redraw())

    def _draw(self) -> VGroup:
        """A fresh drawing of the arm at the points get_points() gives now."""
        pts = [_as_3d(p) for p in self.get_points()]
        s = self.arm_style
        links = VGroup(*(Line(a, b, stroke_width=s["link_width"], stroke_color=s["link_color"])
                         for a, b in zip(pts[:-1], pts[1:])))
        joints = VGroup(*(Dot(p, radius=0.07, fill_color=s["joint_color"]) for p in pts[:-1]))
        tool = Dot(pts[-1], radius=0.09, fill_color=s["tool_color"])
        return VGroup(links, joints, tool)

    def _redraw(self) -> None:
        """Move each link and dot to where get_points() says the arm is now."""
        pts = [_as_3d(p) for p in self.get_points()]
        links, joints, tool = self.submobjects
        for line, a, b in zip(links, pts[:-1], pts[1:]):
            line.put_start_and_end_on(a, b)
        for dot, p in zip(joints, pts[:-1]):
            dot.move_to(p)
        tool.move_to(pts[-1])

    def joint_positions(self) -> np.ndarray:
        """The points currently drawn, one row per point (handy for checks)."""
        return np.array([_as_3d(p) for p in self.get_points()])


class TransformChain(Group):
    def __init__(self, get_Ts, length=0.6, labels=False, names=None):
        """get_Ts() returns a list of 4x4 transforms, base first. Each gets a small Frame3D."""
        Ts = list(get_Ts())
        names = names or [str(i) for i in range(len(Ts))]
        self.get_Ts = get_Ts
        super().__init__(*(Frame3D(name=names[i], length=length, labels=labels) for i in range(len(Ts))))
        self._redraw()
        self.add_updater(lambda m: m._redraw())

    def _redraw(self) -> None:
        # self.submobjects are the frames, in order (not a saved list: copies made by animations
        # get their own frames, and must move those)
        for frame, T in zip(self.submobjects, self.get_Ts()):
            T = np.asarray(T, dtype=float)
            # the top-left 3x3 is the rotation, the last column's top 3 numbers the position
            frame.set_pose(T[:3, :3], T[:3, 3])
