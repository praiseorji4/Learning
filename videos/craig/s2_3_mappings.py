"""Craig §2.3: mappings. One point, two descriptions: ᴬP = ᴬᵦR ᴮP (turned), ᴬP = ᴮP + ᴬP_BORG (moved),
both at once (eq. 2.17), and the same thing as one 4x4 matrix (eq. 2.19).
"""
from manimlib import *

from manip.anim import Frame3D, SectionScene, robot_view
from manip.anim.style import ARROW_LEN, AXIS_COLORS
from craig_math import Rz, T, apply

RED_X, GREEN_Y, BLUE_Z = AXIS_COLORS
TITLE = (r"\S 2.3", "Mappings: one point, two descriptions")
R_AB = Rz(50 * DEG)
P_B = np.array([1.2, 0.8, 0.0])  # the point, in B's coordinates


def ball(p, color=YELLOW):
    return Sphere(radius=0.08, resolution=(16, 8)).set_color(color).move_to(p)


def fmt(v):
    return r"\begin{bmatrix}" + r" \\ ".join(f"{x:.2f}".replace("-0.00", "0.00") for x in v) + r"\end{bmatrix}"


class OnePoint(SectionScene):
    """Nothing moves: only the frame we measure in changes."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(*TITLE)
        A = Frame3D(name="A")
        B = Frame3D(R_AB, name="B").hide_label(2)  # z_B lies on z_A
        P_A = R_AB @ P_B
        self.add(A)
        self.play(FadeIn(ball(P_A)), *self.say("Here is one point P, fixed in space."))
        self.wait_to_read()
        self.play(FadeIn(B), *self.say("Frame B shares A's origin but is turned $50^\\circ$ about $z$."))
        self.wait_to_read()
        labels = VGroup(Tex(r"{}^B P = " + fmt(P_B)), Tex(r"{}^A P = " + fmt(P_A)))
        labels.arrange(DOWN, buff=0.4).scale(0.7).to_corner(UR, buff=0.5).fix_in_frame()
        self.play(Write(labels[0]), *self.say("Measured along B's arrows, P is $(1.2,\\ 0.8,\\ 0)$."))
        self.wait_to_read()
        self.play(Write(labels[1]), *self.say("Measured along A's arrows, the same point has different numbers."))
        self.wait_to_read()
        self.caption("A mapping turns one description into the other. The point never moves.")


class TurnedFrame(SectionScene):
    """ᴬP = ᴬᵦR ᴮP: walk ᴮP's numbers along B's arrows, which are the columns of ᴬᵦR."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(*TITLE)
        A = Frame3D(name="A", faded=True)
        B = Frame3D(R_AB, name="B").hide_label(2)  # z_B lies on z_A
        self.add(A, B, ball(R_AB @ P_B))
        eq = Tex(r"{}^A P = {}^A_B R \; {}^B P", font_size=40).to_corner(UR, buff=0.5).fix_in_frame()
        self.play(Write(eq), *self.say(r"To get ${}^A P$: walk ${}^B P$'s numbers along B's arrows."))
        self.wait_to_read()
        # 1.2 along x_B, then 0.8 along y_B: each leg is a column of R scaled by one number of P_B
        leg1_end = P_B[0] * R_AB[:, 0]
        leg2_end = leg1_end + P_B[1] * R_AB[:, 1]
        leg1 = Line3D(ORIGIN, leg1_end, width=0.05, color=RED_X)
        leg2 = Line3D(leg1_end, leg2_end, width=0.05, color=GREEN_Y)
        self.play(ShowCreation(leg1), *self.say(r"$1.2$ steps along $\hat{x}_B$ (column 1 of $R$)..."), run_time=1.5)
        self.wait_to_read()
        self.play(ShowCreation(leg2), *self.say(r"...then $0.8$ steps along $\hat{y}_B$ (column 2): you arrive at P."), run_time=1.5)
        self.wait_to_read()
        self.caption(r"$R\,{}^B P$ is exactly that sum: each column times one number. The result is in A's terms.")


class MovedFrame(SectionScene):
    """ᴬP = ᴮP + ᴬP_BORG: same orientation, origin moved."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(*TITLE)
        o_B = np.array([1.5, -1.0, 0.0])
        A = Frame3D(name="A")
        B = Frame3D(np.eye(3), origin=o_B, name="B", length=0.8 * ARROW_LEN)
        self.add(A)
        self.play(FadeIn(B), *self.say("Now B is not turned, just moved: its origin sits somewhere else."))
        self.wait_to_read()
        p_b = np.array([0.4, 1.6, 0.9])
        borg = Line3D(ORIGIN, o_B, width=0.04, color=WHITE)
        bp = Line3D(o_B, o_B + p_b, width=0.04, color=YELLOW)
        self.play(ShowCreation(borg), *self.say(r"${}^A P_{BORG}$: the arrow from A's origin to B's origin."))
        self.wait_to_read()
        self.play(ShowCreation(bp), FadeIn(ball(o_B + p_b)), *self.say(r"${}^B P$: from B's origin to the point."))
        self.wait_to_read()
        eq = Tex(r"{}^A P = {}^B P + {}^A P_{BORG}", font_size=40).to_corner(UR, buff=0.5).fix_in_frame()
        self.play(Write(eq), *self.say("Head to tail: A's description is the sum (Craig eq. 2.9)."))
        self.wait_to_read()


class BothAtOnce(SectionScene):
    """Turned and moved: ᴬP = ᴬᵦR ᴮP + ᴬP_BORG, packed into one 4x4 matrix."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(*TITLE)
        o_B = np.array([1.4, -0.8, 0.3])
        T_AB = T(R_AB, o_B)
        A = Frame3D(name="A", faded=True)
        B = Frame3D(R_AB, origin=o_B, name="B", length=0.8 * ARROW_LEN)
        P = apply(T_AB, P_B)
        self.add(A, B, ball(P), Line3D(ORIGIN, o_B, width=0.03, color=WHITE))
        self.caption("Usually B is both turned and moved.")
        eq1 = Tex(r"{}^A P = {}^A_B R \; {}^B P + {}^A P_{BORG}", font_size=38)
        eq1.to_corner(UR, buff=0.5).fix_in_frame()
        self.play(Write(eq1), *self.say("Turn first (into A's directions), then add B's origin (eq. 2.17)."))
        self.wait_to_read()
        eq2 = Tex(r"\begin{bmatrix} {}^A P \\ 1 \end{bmatrix} = "
                  r"\begin{bmatrix} {}^A_B R & {}^A P_{BORG} \\ 0 \ \ 0 \ \ 0 & 1 \end{bmatrix}"
                  r"\begin{bmatrix} {}^B P \\ 1 \end{bmatrix}", font_size=34)
        eq2.next_to(eq1, DOWN, buff=0.4).fix_in_frame()
        self.play(Write(eq2), *self.say("Add a 1 under each point and it all fits in one matrix: ${}^A_B T$ (eq. 2.19)."))
        self.wait_to_read()
        self.caption(r"Multiply out the top rows: you get $R\,{}^B P + {}^A P_{BORG}$ back. The 1 adds the origin.")


SCENES_IN_ORDER = [OnePoint, TurnedFrame, MovedFrame, BothAtOnce]
