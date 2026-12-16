"""Craig §2.8 (eqs. 2.77-2.79): the rotations about x, y and z. Every column is where one of B's arrows
lands, so cos and sin can be read off the picture; the minus sign always follows the x -> y -> z -> x loop.
"""
from manimlib import *

from manip.anim import Frame3D, LiveMatrix, SectionScene, TurnArc
from manip.anim.style import AXIS_COLORS
from craig_math import Rx, Ry, Rz

TITLE = (r"\S 2.8", "Rotations about $x$, $y$ and $z$")
C, S = r"\cos\theta", r"\sin\theta"
# For each axis: the matrix function, the axis direction, the camera (looking down that axis, from its tip,
# tilted a little), the symbolic matrix, and the captions
AXES = {
    "z": (Rz, OUT, (-12, 14), [[C, "-" + S, "0"], [S, C, "0"], ["0", "0", "1"]]),
    "x": (Rx, RIGHT, (78, 76), [["1", "0", "0"], ["0", C, "-" + S], ["0", S, C]]),
    "y": (Ry, UP, (168, 76), [[C, "0", S], ["0", "1", "0"], ["-" + S, "0", C]]),
}


def symbolic(axis):
    """The matrix with cos/sin entries, columns coloured like B's arrows."""
    m = Matrix(AXES[axis][3], h_buff=0.4, v_buff=0.35, element_config=dict(font_size=30))
    m.set_column_colors(*AXIS_COLORS)
    return m


class AboutAxis(SectionScene):
    axis = "z"
    lines: list[str] = []

    def construct(self):
        R, direction, view, _ = AXES[self.axis]
        self.frame.reorient(*view)
        self.section_title(*TITLE)
        theta = ValueTracker(0)
        A = Frame3D(name="A", faded=True)
        B = Frame3D(name="B").follow(lambda: R(theta.get_value() * DEG))
        arc = TurnArc(direction, lambda: theta.get_value() * DEG, radius=0.8)
        M = LiveMatrix(lambda: R(theta.get_value() * DEG), label=rf"R_{self.axis.upper()}(\theta)")
        sym = symbolic(self.axis).next_to(M, DOWN, buff=0.35, aligned_edge=RIGHT).fix_in_frame()
        self.add(A, B, arc, M)
        self.play(theta.animate.set_value(90), run_time=2.5, *self.say(self.lines[0]))
        self.wait_to_read()
        self.play(FadeIn(sym), *self.say(self.lines[1]))
        self.wait_to_read()
        for j, text in self.columns():
            box = SurroundingRectangle(sym.get_column(j), buff=0.08).set_stroke(AXIS_COLORS[j], 3).fix_in_frame()
            self.play(ShowCreation(box), Indicate(B.arrow(j), scale_factor=1.15), *self.say(text))
            self.wait_to_read()
            self.play(FadeOut(box), run_time=0.3)
        self.play(theta.animate.set_value(30), run_time=1.5, *self.say(self.lines[2]))
        self.wait_to_read()

    def columns(self):
        return []


class AboutZ(AboutAxis):
    axis = "z"
    lines = [r"Turn B about $z$, seen from $z$'s tip: red swings anticlockwise towards green.",
             r"Each column of $R_Z(\theta)$ is where one of B's arrows lands (Craig eq. 2.79).",
             r"At any angle: the matrix's numbers follow the arrows."]

    def columns(self):
        return [(2, r"Blue is the axle: it doesn't move, so column 3 is $(0, 0, 1)$."),
                (0, r"Red swings towards green: $(\cos\theta,\ \sin\theta,\ 0)$."),
                (1, r"Green swings towards $-x$: $(-\sin\theta,\ \cos\theta,\ 0)$.")]


class AboutX(AboutAxis):
    axis = "x"
    lines = [r"Now about $x$, seen from $x$'s tip: green swings anticlockwise towards blue.",
             r"$R_X(\theta)$, Craig eq. 2.77: same pattern, one step along the loop.",
             r"Red is the axle now: only green and blue move."]

    def columns(self):
        return [(0, r"Red is the axle: column 1 is $(1, 0, 0)$."),
                (1, r"Green swings towards blue: $(0,\ \cos\theta,\ \sin\theta)$."),
                (2, r"Blue swings towards $-y$: $(0,\ -\sin\theta,\ \cos\theta)$.")]


class AboutY(AboutAxis):
    axis = "y"
    lines = [r"About $y$, from $y$'s tip: blue swings towards red (the loop: $z \to x$).",
             r"$R_Y(\theta)$, Craig eq. 2.78. Watch where the minus sign lands.",
             r"This is the one people get wrong: the minus is in the bottom row."]

    def columns(self):
        return [(1, r"Green is the axle: column 2 is $(0, 1, 0)$."),
                (2, r"Blue swings towards red: $(\sin\theta,\ 0,\ \cos\theta)$."),
                (0, r"So red swings towards $-z$: $(\cos\theta,\ 0,\ -\sin\theta)$.")]


class WhereTheMinusGoes(SectionScene):
    """All three side by side: the -sin sits in the row of the arrow that turns first, the column of the one it turns into."""

    def construct(self):
        self.section_title(*TITLE)
        mats = VGroup()
        for axis in ("x", "y", "z"):
            m = symbolic(axis)
            name = Tex(rf"R_{axis.upper()}(\theta) =", font_size=32).next_to(m, LEFT, buff=0.15)
            mats.add(VGroup(name, m))
        mats.arrange(RIGHT, buff=0.5).set_max_width(FRAME_WIDTH - 0.6).move_to(0.4 * UP).fix_in_frame()
        self.play(LaggedStartMap(FadeIn, mats, lag_ratio=0.3), *self.say("The three together."))
        self.wait_to_read()
        # (row, column) of each -sin: R_X at (y, z), R_Y at (z, x), R_Z at (x, y)
        spots = [(0, 1, 2), (1, 2, 0), (2, 0, 1)]
        boxes = VGroup(*(SurroundingRectangle(mats[k][1].mob_matrix[r][c], buff=0.06).set_stroke(YELLOW, 3)
                         for k, r, c in spots)).fix_in_frame()
        self.play(ShowCreation(boxes),
                  *self.say(r"The $-\sin\theta$ sits at (row $y$, column $z$), (row $z$, column $x$), (row $x$, column $y$)..."))
        self.wait_to_read()
        self.caption(r"...the loop $y \to z$, $z \to x$, $x \to y$: the row of the arrow that turns, the column of the one it turns into.")
        self.caption("Remember the loop and you never have to memorise a sign.")


SCENES_IN_ORDER = [AboutZ, AboutX, AboutY, WhereTheMinusGoes]
