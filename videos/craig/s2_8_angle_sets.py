"""Craig §2.8: three turns in a row. X-Y-Z fixed angles (eq. 2.64) and Z-Y-X Euler angles (eq. 2.71) give
the same matrix; the order of turns matters; and at β = 90° two of the turns line up (eq. 2.67).
"""
from manimlib import *

from manip.anim import Frame3D, LiveMatrix, SectionScene, TurnArc, robot_view
from manip.anim.style import ARROW_LEN
from craig_math import Rx, Ry, Rz, xyz_fixed, zyx_euler

TITLE = (r"\S 2.8", "Fixed angles, Euler angles, gimbal lock")
GAMMA, BETA, ALPHA = 30, 40, 60  # degrees


def axis_line(direction, color=YELLOW, length=2.6):
    d = np.asarray(direction, dtype=float)
    d = d / np.linalg.norm(d)
    return DashedLine(-length * d, length * d, dash_length=0.1).set_stroke(color, 2)


class FixedAngles(SectionScene):
    """X-Y-Z fixed: γ about A's x, then β about A's y, then α about A's z. The axes never move."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(*TITLE)
        g, b, a = ValueTracker(0), ValueTracker(0), ValueTracker(0)
        R = lambda: Rz(a.get_value() * DEG) @ Ry(b.get_value() * DEG) @ Rx(g.get_value() * DEG)
        A = Frame3D(name="A", faded=True)
        B = Frame3D(name="B").follow(R)
        M = LiveMatrix(R, label=r"{}^A_B R")
        self.add(A, B, M)
        self.caption("X–Y–Z fixed angles: three turns, each about one of A's arrows, which stay still.")
        for tracker, value, direction, text in [
            (g, GAMMA, RIGHT, rf"First $\gamma = {GAMMA}^\circ$ about A's $x$..."),
            (b, BETA, UP, rf"...then $\beta = {BETA}^\circ$ about A's $y$ (not B's!)..."),
            (a, ALPHA, OUT, rf"...then $\alpha = {ALPHA}^\circ$ about A's $z$."),
        ]:
            line = axis_line(direction)
            self.play(ShowCreation(line), *self.say(text), run_time=0.8)
            self.play(tracker.animate.set_value(value), run_time=2)
            self.wait_to_read()
            self.play(FadeOut(line), run_time=0.3)
        self.caption(r"Each new turn multiplies on the left: $R_Z(\alpha)\,R_Y(\beta)\,R_X(\gamma)$ (eq. 2.63).")


class EulerAngles(SectionScene):
    """Z-Y-X Euler: α about B's z, then β about B's NEW y, then γ about B's newest x. Same matrix."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(*TITLE)
        a, b, g = ValueTracker(0), ValueTracker(0), ValueTracker(0)
        R = lambda: Rz(a.get_value() * DEG) @ Ry(b.get_value() * DEG) @ Rx(g.get_value() * DEG)
        A = Frame3D(name="A", faded=True)
        B = Frame3D(name="B").follow(R)
        M = LiveMatrix(R, label=r"{}^A_B R")
        self.add(A, B, M)
        self.caption("Z–Y–X Euler angles: each turn is about one of B's own arrows, wherever they are now.")
        stages = [
            (a, ALPHA, lambda: OUT, rf"First $\alpha = {ALPHA}^\circ$ about B's $z$..."),
            (b, BETA, lambda: Rz(ALPHA * DEG) @ [0, 1, 0], rf"...then $\beta = {BETA}^\circ$ about B's new $y$..."),
            (g, GAMMA, lambda: Rz(ALPHA * DEG) @ Ry(BETA * DEG) @ [1, 0, 0],
             rf"...then $\gamma = {GAMMA}^\circ$ about B's newest $x$."),
        ]
        for tracker, value, direction, text in stages:
            line = axis_line(direction())
            self.play(ShowCreation(line), *self.say(text), run_time=0.8)
            self.play(tracker.animate.set_value(value), run_time=2)
            self.wait_to_read()
            self.play(FadeOut(line), run_time=0.3)
        eq = Tex(r"R_{XYZ}(\gamma,\beta,\alpha) = R_{Z'Y'X'}(\alpha,\beta,\gamma)", font_size=36)
        eq.next_to(M, DOWN, buff=0.4, aligned_edge=RIGHT).fix_in_frame()
        self.play(Write(eq), *self.say("Same three angles, opposite order, moving axes: exactly the same frame and matrix."))
        self.wait_to_read()
        assert np.allclose(xyz_fixed(GAMMA * DEG, BETA * DEG, ALPHA * DEG), zyx_euler(ALPHA * DEG, BETA * DEG, GAMMA * DEG))


class OrderMatters(SectionScene):
    """The same two 90° turns in the two orders land in different places."""

    def construct(self):
        robot_view(self.frame)
        self.frame.scale(1.25)
        self.section_title(*TITLE)
        left, right = np.array([-1.9, 0, 0]), np.array([1.9, 0, 0])
        x1, z1 = ValueTracker(0), ValueTracker(0)
        z2, x2 = ValueTracker(0), ValueTracker(0)
        B1 = Frame3D(name="1", origin=left).follow(lambda: Rz(z1.get_value() * DEG) @ Rx(x1.get_value() * DEG))
        B2 = Frame3D(name="2", origin=right).follow(lambda: Rx(x2.get_value() * DEG) @ Rz(z2.get_value() * DEG))
        tags = VGroup(TexText(r"$x$ first, then $z$", font_size=30), TexText(r"$z$ first, then $x$", font_size=30))
        tags[0].to_edge(LEFT, buff=1.2).shift(1.8 * UP)
        tags[1].to_edge(RIGHT, buff=1.2).shift(1.8 * UP)
        tags.fix_in_frame()
        self.add(B1, B2, tags)
        self.caption(r"Two copies of one frame. Both get $90^\circ$ about $x$ and $90^\circ$ about $z$ (fixed axes).")
        self.play(x1.animate.set_value(90), z2.animate.set_value(90), run_time=2)
        self.play(z1.animate.set_value(90), x2.animate.set_value(90), run_time=2)
        self.caption("Different final frames. Rotations don't commute: the order of the turns matters.")
        self.caption(r"In matrices: $R_Z R_X \neq R_X R_Z$. Always say which order, and about which axes.")


class GimbalLock(SectionScene):
    """At β = 90°, the α and γ turns are about the same line: one degree of freedom is lost."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(*TITLE)
        a, g = ValueTracker(0), ValueTracker(0)
        R = lambda: Rz(a.get_value() * DEG) @ Ry(90 * DEG) @ Rx(g.get_value() * DEG)
        A = Frame3D(name="A", faded=True)
        B = Frame3D(name="B").follow(R)
        self.add(A, B, axis_line(OUT, length=2.2))
        self.caption(r"Set $\beta = 90^\circ$. B's $x$ arrow now lies along A's $z$ axis (pointing down).")
        self.play(a.animate.set_value(50), run_time=2, *self.say(r"Turning $\alpha$ spins B about A's $z$..."))
        self.wait_to_read()
        self.play(g.animate.set_value(50), run_time=2, *self.say(r"...and turning $\gamma$ spins it about the very same line, backwards."))
        self.wait_to_read()
        self.caption(r"Only $\alpha - \gamma$ shows in the matrix. Three angles, but only two independent turns.")
        self.caption(r"That's gimbal lock: at $\beta = \pm 90^\circ$ you can't recover $\alpha$ and $\gamma$ separately (eq. 2.67).")
        assert np.allclose(Rz(0.9) @ Ry(np.pi / 2) @ Rx(0.4), Rz(0.5) @ Ry(np.pi / 2))


SCENES_IN_ORDER = [FixedAngles, EulerAngles, OrderMatters, GimbalLock]
