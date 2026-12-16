"""Craig §2.2: positions, orientations and frames. The columns of ᴬᵦR are B's arrows written in A; each
entry is a dot product; so the rows are A's arrows in B, and the inverse is the transpose (eq. 2.2-2.6).
"""
from manimlib import *

from manip.anim import Frame3D, LiveMatrix, SectionScene, robot_view
from manip.anim.style import ARROW_LEN, AXIS_COLORS
from craig_math import Rx, Rz

RED_X, GREEN_Y, BLUE_Z = AXIS_COLORS
TITLE = (r"\S 2.2", r"A frame, and the columns of ${}^A_B R$")
# B is A turned 35 degrees about z, then 25 about its new x: a pose with no zeros, so every column is busy
R_B = Rz(35 * DEG) @ Rx(25 * DEG)


def point(p, color=YELLOW, r=0.07):
    """A small ball at p (a 3D point that looks the same from every side)."""
    return Sphere(radius=r, resolution=(16, 8)).set_color(color).move_to(p)


class PositionAndOrientation(SectionScene):
    """A position is an arrow from A's origin; an orientation needs a whole frame attached to the body."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(*TITLE)
        A = Frame3D(name="A")
        self.add(A)
        P = np.array([1.6, 1.1, 1.3])
        arrow = Line3D(ORIGIN, P, width=0.03, color=YELLOW)
        label = Tex(r"{}^A P", font_size=36).set_color(YELLOW).move_to(P + 0.35 * OUT)
        self.play(ShowCreation(arrow), FadeIn(point(P)), FadeIn(label),
                  *self.say(r"A position is an arrow from $A$'s origin: ${}^A P = (p_x, p_y, p_z)$."))
        self.wait_to_read()
        # dashed walk along A's axes: px along x, then py along y, then pz up z
        corners = [ORIGIN, [P[0], 0, 0], [P[0], P[1], 0], P]
        walk = VGroup(*(DashedLine(corners[i], corners[i + 1], dash_length=0.08).set_stroke(AXIS_COLORS[i], 2)
                        for i in range(3)))
        self.play(LaggedStartMap(ShowCreation, walk, lag_ratio=0.6), run_time=2.5,
                  *self.say(r"Its three numbers say how far to walk along $A$'s $x$, $y$ and $z$."))
        self.wait_to_read()
        B = Frame3D(R_B, origin=P, name="B", length=0.9 * ARROW_LEN)
        self.play(FadeIn(B), *self.say("A position can't say which way a body faces. Attach a second frame, B, to it."))
        self.wait_to_read()
        self.caption(r"B's three arrows, written in $A$, describe the orientation: that's ${}^A_B R$.")


class ColumnsAreArrows(SectionScene):
    """Column j of ᴬᵦR is B's arrow j, written in A's coordinates."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(*TITLE)
        A = Frame3D(name="A", faded=True)
        B = Frame3D(R_B, name="B")
        M = LiveMatrix(lambda: R_B, label=r"{}^A_B R")
        self.add(A, B)
        self.play(FadeIn(M), *self.say(r"Stack B's arrows side by side, each written in $A$: that's ${}^A_B R$."))
        self.wait_to_read()
        names = [r"$\hat{x}_B$", r"$\hat{y}_B$", r"$\hat{z}_B$"]
        for j in range(3):
            box = M.highlight_column(j)
            self.play(ShowCreation(box), Indicate(B.arrow(j), scale_factor=1.15),
                      *self.say(f"Column {j + 1} is {names[j]}: how far it reaches along $A$'s $x$, $y$ and $z$."))
            self.wait_to_read()
            self.play(FadeOut(box), run_time=0.4)
        self.caption(r"So ${}^A_B R = [\,{}^A\hat{x}_B \;\; {}^A\hat{y}_B \;\; {}^A\hat{z}_B\,]$ (Craig eq. 2.2).")


class EntriesAreShadows(SectionScene):
    """Each entry is a dot product: r11 = x̂_B · x̂_A, the shadow of B's x arrow on A's x."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(*TITLE)
        A = Frame3D(name="A", faded=True)
        B = Frame3D(R_B, name="B")
        M = LiveMatrix(lambda: R_B, label=r"{}^A_B R")
        self.add(A, B, M)
        tip = ARROW_LEN * R_B[:, 0]
        foot = np.array([tip[0], 0, 0])
        drop = DashedLine(tip, foot, dash_length=0.07).set_stroke(WHITE, 2)
        shadow = Line3D(ORIGIN, foot, width=0.06, color=YELLOW)
        self.play(ShowCreation(drop), *self.say(r"Drop a line from the tip of $\hat{x}_B$ straight onto $A$'s $x$ axis."))
        self.wait_to_read()
        cell = SurroundingRectangle(M.matrix.mob_matrix[0][0], buff=0.08).set_stroke(YELLOW, 3).fix_in_frame()
        self.play(ShowCreation(shadow), ShowCreation(cell),
                  *self.say(r"The shadow's length is $\hat{x}_B \cdot \hat{x}_A$: exactly the top-left entry, $r_{11}$."))
        self.wait_to_read()
        eq = Tex(r"r_{ij} = \hat{A}_i \cdot \hat{B}_j", font_size=38).to_corner(UL, buff=0.9).fix_in_frame()
        self.play(Write(eq), *self.say("Every entry is a shadow like this: one of A's arrows dotted with one of B's (eq. 2.3)."))
        self.wait_to_read()
        self.caption("Each number is a cosine of the angle between two arrows: they're called direction cosines.")


class TransposeIsInverse(SectionScene):
    """Read the rows instead: they are A's arrows in B, so the inverse of ᴬᵦR is its transpose."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(*TITLE)
        A = Frame3D(name="A")
        B = Frame3D(R_B, name="B", faded=True)
        M = LiveMatrix(lambda: R_B, label=r"{}^A_B R")
        self.add(A, B, M)
        row = SurroundingRectangle(M.matrix.get_row(0), buff=0.08).set_stroke(RED_X, 3).fix_in_frame()
        self.play(ShowCreation(row), Indicate(A.arrow(0), scale_factor=1.15),
                  *self.say(r"Dot products work both ways, so row 1 is $A$'s $\hat{x}_A$ written in B."))
        self.wait_to_read()
        self.play(FadeOut(row), run_time=0.4)
        eqs = VGroup(
            Tex(r"{}^B_A R = {}^A_B R^{T}"),
            Tex(r"{}^A_B R^{T}\, {}^A_B R = I_3"),
        ).arrange(DOWN, buff=0.35).scale(0.85).to_corner(UL, buff=0.9).fix_in_frame()
        self.play(Write(eqs[0]), *self.say(r"So the rows of ${}^A_B R$ are the columns of ${}^B_A R$: one is the other's transpose."))
        self.wait_to_read()
        self.play(Write(eqs[1]), *self.say(r"And because the columns have length 1 and meet at right angles, $R^T R = I$."))
        self.wait_to_read()
        self.caption(r"The inverse of a rotation matrix is its transpose: no division, ever (eq. 2.7).")


SCENES_IN_ORDER = [PositionAndOrientation, ColumnsAreArrows, EntriesAreShadows, TransposeIsInverse]
