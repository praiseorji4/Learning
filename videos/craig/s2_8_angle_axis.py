"""Craig §2.8: how many numbers an orientation needs (3), the equivalent angle-axis form (eq. 2.80) and
Euler parameters (eqs. 2.89-2.90), which never divide by zero.
"""
from manimlib import *

from manip.anim import Frame3D, SectionScene, TurnArc, robot_view
from manip.anim.style import ARROW_LEN, AXIS_COLORS
from craig_math import R_axis, Rx, Ry, Rz, euler_parameters

RED_X, GREEN_Y, BLUE_Z = AXIS_COLORS
TITLE = (r"\S 2.8", "One axis, one angle")
R_B = Rz(40 * DEG) @ Ry(-25 * DEG) @ Rx(30 * DEG)
K = np.array([1.0, 1.0, 1.5]) / np.linalg.norm([1.0, 1.0, 1.5])
THETA = 120 * DEG


def values_at(theta):
    """Euler parameters of a turn theta about K (eq. 2.89)."""
    return np.append(K * np.sin(theta / 2), np.cos(theta / 2))


class ThreeNumbers(SectionScene):
    """x̂_B: anywhere on a sphere (2 numbers). ŷ_B: on a circle (1 number). ẑ_B: no choice (0)."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(*TITLE)
        self.add(Frame3D(name="A", faded=True))
        self.caption(r"A rotation matrix has 9 numbers. How many can you actually choose?")
        sphere = Sphere(radius=ARROW_LEN, resolution=(32, 16)).set_color(RED_X).set_opacity(0.12)
        x_arrow = Line3D(ORIGIN, ARROW_LEN * R_B[:, 0], width=0.04, color=RED_X)
        self.play(FadeIn(sphere), ShowCreation(x_arrow),
                  *self.say(r"$\hat{x}_B$ has length 1, so its tip is somewhere on this sphere: 2 numbers, like latitude and longitude."))
        self.wait_to_read()
        # y_B must be at right angles to x_B: its tip lies on the circle around x_B
        u, v = R_B[:, 1], R_B[:, 2]
        circle = ParametricCurve(lambda t: ARROW_LEN * (np.cos(t) * u + np.sin(t) * v), t_range=(0, TAU, 0.05))
        circle.set_stroke(GREEN_Y, 3)
        phi = ValueTracker(-70 * DEG)
        y_arrow = always_redraw(lambda: Line3D(ORIGIN, ARROW_LEN * (np.cos(phi.get_value()) * u + np.sin(phi.get_value()) * v),
                                               width=0.04, color=GREEN_Y))
        self.play(FadeOut(sphere), ShowCreation(circle), FadeIn(y_arrow),
                  *self.say(r"$\hat{y}_B$ must be at right angles to it: only this circle is left. 1 number."))
        self.play(phi.animate.set_value(0), run_time=2)
        self.wait_to_read()
        z_arrow = Line3D(ORIGIN, ARROW_LEN * R_B[:, 2], width=0.04, color=BLUE_Z)
        self.play(ShowCreation(z_arrow), FadeOut(circle),
                  *self.say(r"$\hat{z}_B = \hat{x}_B \times \hat{y}_B$: no choice at all. 0 numbers."))
        self.wait_to_read()
        self.caption("2 + 1 + 0 = 3. Nine numbers, six rules (3 lengths, 3 right angles): three free.")


class OneAxisOneAngle(SectionScene):
    """Any orientation is a single turn θ about one axis K̂ (Euler's theorem; Craig eq. 2.80)."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(*TITLE)
        t = ValueTracker(0)
        A = Frame3D(name="A", faded=True)
        B = Frame3D(name="B").follow(lambda: R_axis(K, t.get_value()))
        axis = Line3D(-1.2 * K, 2.4 * K, width=0.03, color=YELLOW)
        k_label = Tex(r"\hat{K}", font_size=34).set_color(YELLOW).move_to(2.65 * K)
        self.add(A, B)
        self.caption("Here's a surprise: any orientation at all can be reached with one single turn.")
        self.play(ShowCreation(axis), FadeIn(k_label), *self.say(r"Pick the right axis $\hat{K}$ through the origin..."))
        self.wait_to_read()
        self.add(TurnArc(K, t.get_value, radius=0.6, height=0.9))
        self.play(t.animate.set_value(THETA), run_time=3,
                  *self.say(r"...and turn by the right angle $\theta$, by the right-hand rule about $\hat{K}$."))
        self.wait_to_read()
        eq = Tex(r"{}^A_B R = R_K(\theta)", font_size=40).to_corner(UR, buff=0.5).fix_in_frame()
        self.play(Write(eq), *self.say(r"The axis is 2 numbers (a direction), the angle is 1: three again (eq. 2.80)."))
        self.wait_to_read()
        self.caption(r"Going back from R: $\theta$ from the diagonal, $\hat{K}$ divides by $\sin\theta$ (eq. 2.82). At $\theta = 0$ the axis is undefined.")


class EulerParameters(SectionScene):
    """ε = K̂ sin(θ/2), ε₄ = cos(θ/2): four numbers, squares sum to 1, defined at every angle."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(*TITLE)
        t = ValueTracker(0.001)
        A = Frame3D(name="A", faded=True)
        B = Frame3D(name="B").follow(lambda: R_axis(K, t.get_value()))
        self.add(A, B, Line3D(-1.2 * K, 2.4 * K, width=0.03, color=YELLOW))
        defs = Tex(r"\epsilon_{1,2,3} = \hat{K}\,\sin\tfrac{\theta}{2}, \quad \epsilon_4 = \cos\tfrac{\theta}{2}", font_size=34)
        defs.to_corner(UR, buff=0.45).fix_in_frame()
        # live readouts of the four parameters and their squares' sum
        names = [r"\epsilon_1", r"\epsilon_2", r"\epsilon_3", r"\epsilon_4", r"\textstyle\sum \epsilon_i^2"]

        def values():
            # straight from the definition (eq. 2.89)...
            e = np.append(K * np.sin(t.get_value() / 2), np.cos(t.get_value() / 2))
            return [*e, float(np.sum(e ** 2))]

        # ...which matches the formula that reads them back from the matrix (eq. 2.92)
        assert np.allclose(euler_parameters(R_axis(K, THETA)), values_at(THETA))

        rows = VGroup()
        for i, n in enumerate(names):
            num = DecimalNumber(values()[i], num_decimal_places=3, include_sign=True, font_size=30)
            # one-argument updater: ManimGL passes dt to a second parameter, even a defaulted one
            num.add_updater((lambda j: lambda m: m.set_value(values()[j]))(i))
            rows.add(VGroup(Tex(n + " =", font_size=30), num).arrange(RIGHT, buff=0.15))
        rows.arrange(DOWN, aligned_edge=LEFT, buff=0.18).next_to(defs, DOWN, buff=0.4, aligned_edge=RIGHT).fix_in_frame()
        self.play(Write(defs), FadeIn(rows), *self.say("Euler parameters store the axis and angle as four numbers (eq. 2.89)."))
        self.wait_to_read()
        self.play(t.animate.set_value(THETA), run_time=3,
                  *self.say("Turn the frame: the four numbers change, but their squares always add up to 1 (eq. 2.90)."))
        self.wait_to_read()
        self.caption(r"Four numbers, one rule: three free again. No division, so no trouble at $\theta = 0$.")
        self.caption("Engineers call them unit quaternions: robots and games use them to store and blend orientations.")


SCENES_IN_ORDER = [ThreeNumbers, OneAxisOneAngle, EulerParameters]
