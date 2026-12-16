"""Craig §2.4: operators. The same matrix read two ways: as a mapping (the point stays, the frame changes)
or as an operator (one frame, the point moves): rotation, translation (eq. 2.24), both (eq. 2.33).
"""
from manimlib import *

from manip.anim import Frame3D, SectionScene, TurnArc, robot_view
from manip.anim.style import ARROW_LEN
from craig_math import Rz, T, apply

TITLE = (r"\S 2.4", "Mapping vs. operator")
THETA = 60 * DEG
P1 = np.array([1.6, 0.0, 0.8])


def ball(p, color=YELLOW):
    return Sphere(radius=0.08, resolution=(16, 8)).set_color(color).move_to(p)


class SameMatrixTwoWays(SectionScene):
    """R_Z(60°) as a mapping: B turns, the point stays. As an operator: the point turns, one frame."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(*TITLE)
        A = Frame3D(name="A")
        self.add(A, ball(P1))
        eq = Tex(r"R_Z(60^\circ)", font_size=40).to_corner(UR, buff=0.5).fix_in_frame()
        self.play(Write(eq), *self.say(r"One matrix, $R_Z(60^\circ)$, can be read two ways."))
        self.wait_to_read()
        turn = ValueTracker(0)
        B = Frame3D(name="B").hide_label(2).follow(lambda: Rz(turn.get_value()))  # z_B lies on z_A
        self.add(B)
        self.play(turn.animate.set_value(THETA), run_time=2,
                  *self.say("As a mapping: a second frame B is turned, and the point stays where it is."))
        self.wait_to_read()
        self.play(FadeOut(B), *self.say("As an operator: there is only frame A, and the point itself turns."))
        self.wait_to_read()
        spin = ValueTracker(0)
        moving = ball(P1, color=ORANGE).add_updater(lambda m: m.move_to(Rz(spin.get_value()) @ P1))
        self.add(moving, TurnArc(OUT, spin.get_value, radius=0.7, height=0.8))
        self.play(spin.animate.set_value(THETA), run_time=2.5)
        self.caption("Same numbers. Mapping: same point, new frame. Operator: same frame, new point.")


class RotationOperator(SectionScene):
    """ᴬP₂ = R_K(θ) ᴬP₁: the point turns about the axis K by θ, by the right-hand rule."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(*TITLE)
        self.add(Frame3D(name="A", faded=True))
        spin = ValueTracker(0)
        p = ball(P1, color=ORANGE).add_updater(lambda m: m.move_to(Rz(spin.get_value()) @ P1))
        trail = TracedPath(p.get_center, stroke_color=ORANGE, stroke_width=3)
        self.add(ball(P1), trail, p)
        eq = Tex(r"{}^A P_2 = R_K(\theta)\, {}^A P_1", font_size=40).to_corner(UR, buff=0.5).fix_in_frame()
        self.play(Write(eq), *self.say(r"A rotation operator moves $P_1$ to $P_2$ about an axis $\hat{K}$ (here $z$)."))
        self.wait_to_read()
        self.play(spin.animate.set_value(THETA), run_time=2.5,
                  *self.say(r"The point keeps its distance from the axis and its height: it slides along a circle."))
        self.wait_to_read()
        self.caption(r"Positive $\theta$ follows the right-hand rule: thumb along $\hat{K}$, fingers show the way.")


class TranslationOperator(SectionScene):
    """ᴬP₂ = ᴬP₁ + ᴬQ (Craig eq. 2.24): the point slides by the vector Q."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(*TITLE)
        self.add(Frame3D(name="A", faded=True))
        Q = np.array([-0.6, 1.4, 0.4])
        self.add(ball(P1))
        q = Line3D(P1, P1 + Q, width=0.04, color=WHITE)
        eq = Tex(r"{}^A P_2 = {}^A P_1 + {}^A Q", font_size=40).to_corner(UR, buff=0.5).fix_in_frame()
        self.play(Write(eq), *self.say("A translation operator slides the point by a vector $Q$ (eq. 2.24)."))
        self.wait_to_read()
        moved = ball(P1, color=ORANGE)
        self.play(ShowCreation(q), moved.animate.move_to(P1 + Q), run_time=2)
        self.caption("As a mapping, the same vector would be the origin of a moved frame.")


class GeneralOperator(SectionScene):
    """ᴬP₂ = T ᴬP₁ (eq. 2.33): turn about z by 60°, then slide by Q, with one 4x4 matrix."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(*TITLE)
        A = Frame3D(name="A", faded=True)
        Q = np.array([0.4, 0.9, 0.0])
        T_op = T(Rz(THETA), Q)
        self.add(A, ball(P1))
        eq = Tex(r"{}^A P_2 = T\, {}^A P_1,\quad T = \begin{bmatrix} R_K(\theta) & {}^A Q \\ 0 \ \ 0 \ \ 0 & 1 \end{bmatrix}",
                 font_size=34).to_corner(UR, buff=0.5).fix_in_frame()
        self.play(Write(eq), *self.say("Turn and slide together: one 4×4 operator $T$ (eq. 2.33)."))
        self.wait_to_read()
        k = ValueTracker(0)
        moving = ball(P1, color=ORANGE).add_updater(lambda m: m.move_to(
            apply(T(Rz(THETA * min(1, 2 * k.get_value())), Q * max(0, 2 * k.get_value() - 1)), P1)))
        self.add(moving)
        self.play(k.animate.set_value(1), run_time=3, rate_func=linear)
        # the same T as a mapping: a frame B moved by exactly that motion
        B = Frame3D(Rz(THETA), origin=Q, name="B", length=0.8 * ARROW_LEN)
        self.play(FadeIn(B), *self.say("Read as a mapping, the same $T$ describes a frame B moved by that same motion."))
        self.wait_to_read()
        self.caption(r"The point's new place in A has the old place's numbers in B: ${}^A P_2 = {}^A_B T\, {}^B P$.")
        assert np.allclose(apply(T_op, P1), apply(T(Rz(THETA), Q), P1))


SCENES_IN_ORDER = [SameMatrixTwoWays, RotationOperator, TranslationOperator, GeneralOperator]
