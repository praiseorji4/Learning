"""One scene per toolkit piece, to check them by eye after changing the toolkit.

    .\\manimgl src\\manip\\anim\\gallery.py -a -w -l        all scenes, 480p videos in src/manip/anim/media/gallery/
    .\\manimgl src\\manip\\anim\\gallery.py FrameAndMatrix  one scene in the live window

What to check: red/green/blue = x/y/z; z points up in the robot view; in the top view x points right
and y up; labels face you whichever way the camera turns; matrix columns match B's arrows.
"""
from manimlib import *

from manip.anim import (AngleSlider, Frame3D, LessonScene, LiveMatrix, PlanarArm, TransformChain, TurnArc,
                        robot_view)
from manip.anim.camera import SIDE_VIEW, TOP_VIEW


def Rz(t):
    """Rotation about z by t radians (the lessons write their own; this is just for the gallery)."""
    c, s = np.cos(t), np.sin(t)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def Rx(t):
    c, s = np.cos(t), np.sin(t)
    return np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]])


class FrameAndMatrix(LessonScene):
    """Frame B turns about z; the matrix shows its columns."""

    def construct(self):
        robot_view(self.frame)
        angle = ValueTracker(0)
        A = Frame3D(name="A", faded=True)
        B = Frame3D(name="B").follow(lambda: Rz(angle.get_value() * DEG))
        M = LiveMatrix(lambda: Rz(angle.get_value() * DEG))
        self.add(A, B, M)
        self.play(angle.animate.set_value(90), run_time=2)
        self.play(ShowCreation(M.highlight_column(0)))
        self.wait()


class SliderAndArc(LessonScene):
    """The slider drives frame B about x; the arc shows the turn's direction."""

    def construct(self):
        robot_view(self.frame)
        theta = AngleSlider(r"\theta", value=0)
        A = Frame3D(name="A", faded=True)
        B = Frame3D(name="B").follow(lambda: Rx(theta.get_radians()))
        arc = TurnArc(RIGHT, theta.get_radians, radius=0.7, height=1.0)
        self.add(A, B, arc, theta)
        self.play(theta.animate_to(120), run_time=2)
        self.play(theta.animate_to(-60), run_time=2)
        self.wait()


class CameraViews(LessonScene):
    """Robot view -> top view (x right, y up) -> side view."""

    def construct(self):
        robot_view(self.frame)
        self.add(Frame3D(name="A"))
        self.wait(0.5)
        self.play(self.frame.animate.reorient(*TOP_VIEW), run_time=2)
        self.wait(0.5)
        self.play(self.frame.animate.reorient(*SIDE_VIEW), run_time=2)
        self.wait(0.5)


class BrokenFrame(LessonScene):
    """A matrix that is NOT a rotation (z flipped) is drawn as it is."""

    def construct(self):
        robot_view(self.frame)
        B = Frame3D(name="B")
        self.add(B)
        self.wait(0.5)
        B.set_pose(np.diag([1.0, 1.0, -1.0]))
        self.wait(1)


class ArmAndChain(LessonScene):
    """A 2-link planar arm from joint angles, plus a frame at each joint."""

    def construct(self):
        q1, q2 = ValueTracker(20), ValueTracker(40)
        L1, L2 = 2.0, 1.5

        def points():
            a, b = q1.get_value() * DEG, (q1.get_value() + q2.get_value()) * DEG
            p1 = np.array([L1 * np.cos(a), L1 * np.sin(a)])
            return [np.zeros(2), p1, p1 + [L2 * np.cos(b), L2 * np.sin(b)]]

        def transforms():
            Ts = []
            for p, ang in zip(points(), [0, q1.get_value() * DEG, (q1.get_value() + q2.get_value()) * DEG]):
                T = np.eye(4)
                T[:3, :3] = Rz(ang)
                T[:2, 3] = p
                Ts.append(T)
            return Ts

        self.add(PlanarArm(points), TransformChain(transforms, length=0.5))
        self.play(q1.animate.set_value(80), q2.animate.set_value(-30), run_time=2)
        self.wait()
