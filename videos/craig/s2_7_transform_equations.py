"""Craig §2.7: transform equations. Two chains of transforms that reach the same frame must be equal
(eq. 2.50), so one unknown link can be solved for (eq. 2.51). Forward kinematics is such a chain.
"""
from manimlib import *

from manip.anim import Frame3D, SectionScene, robot_view
from manip.anim.style import ARROW_LEN
from craig_math import Rx, Rz, T, T_inv

TITLE = (r"\S 2.7", "Transform equations")
SMALL = 0.6 * ARROW_LEN
# Frames placed around the floor, as in Craig's Fig. 2.16 (U = universe)
POSES = {
    "U": T(),
    "A": T(Rz(-30 * DEG), [1.6, -1.4, 0.0]),
    "D": T(Rz(20 * DEG) @ Rx(15 * DEG), [3.2, 0.0, 0.8]),
    "B": T(Rz(50 * DEG), [0.8, 1.5, 0.0]),
    "C": T(Rz(80 * DEG), [2.4, 1.6, 0.5]),
}
CENTER = [1.6, 0.1, 0.4]


def frame(name, faded=False):
    Tm = POSES[name]
    return Frame3D(Tm[:3, :3], origin=Tm[:3, 3], name=name, length=SMALL, faded=faded, label_size=26)


def link(a, b, color=GREY_B, dashed=False):
    """A rod from frame a's origin to frame b's origin."""
    p, q = POSES[a][:3, 3], POSES[b][:3, 3]
    if dashed:
        return DashedLine(p, q, dash_length=0.12).set_stroke(color, 3)
    return Line3D(p, q, width=0.03, color=color)


class TwoRoutes(SectionScene):
    """D can be reached from U through A, or through B and C."""

    def construct(self):
        robot_view(self.frame)
        self.frame.move_to(CENTER).scale(1.15)
        self.section_title(*TITLE)
        self.add(*(frame(n) for n in POSES))
        self.caption("Five frames, U, A, B, C, D, and the transforms we know between them.")
        route1 = Group(link("U", "A", YELLOW), link("A", "D", YELLOW))
        self.play(ShowCreation(route1), *self.say(r"One route to D: U to A to D, ${}^U_A T\; {}^A_D T$."), run_time=2)
        self.wait_to_read()
        route2 = Group(link("U", "B", TEAL), link("B", "C", TEAL), link("C", "D", TEAL))
        self.play(ShowCreation(route2), *self.say(r"Another: U to B to C to D, ${}^U_B T\; {}^B_C T\; {}^C_D T$."), run_time=2)
        self.wait_to_read()
        self.caption("Both describe the same frame D in U. So the two products are equal.")


class SolveForTheUnknown(SectionScene):
    """ᵁₐT ᴬᴅT = ᵁᵦT ᴮ꜀T ᶜᴅT: with one unknown, solve for it (eq. 2.51)."""

    def construct(self):
        robot_view(self.frame)
        self.frame.move_to(CENTER).scale(1.15)
        self.section_title(*TITLE)
        self.add(*(frame(n, faded=n in "UAD") for n in POSES))
        self.add(link("U", "A"), link("A", "D"), link("U", "B"), link("C", "D"))
        unknown = link("B", "C", RED, dashed=True)
        self.play(ShowCreation(unknown), *self.say(r"Suppose we don't know ${}^B_C T$: how C sits relative to B."))
        self.wait_to_read()
        eq1 = Tex(r"{}^U_A T\; {}^A_D T = {}^U_B T\; {}^B_C T\; {}^C_D T", font_size=36)
        eq2 = Tex(r"{}^B_C T = {}^U_B T^{-1}\; {}^U_A T\; {}^A_D T\; {}^C_D T^{-1}", font_size=36)
        VGroup(eq1, eq2).arrange(DOWN, buff=0.35).to_corner(UR, buff=0.45).fix_in_frame()
        self.play(Write(eq1), *self.say("Write the two routes as one equation (eq. 2.50)..."))
        self.wait_to_read()
        self.play(Write(eq2), *self.say("...and peel off the known transforms with inverses on each side (eq. 2.51)."))
        self.wait_to_read()
        solid = link("B", "C", YELLOW)
        self.play(FadeOut(unknown), FadeIn(solid), *self.say("One equation, one unknown: found."))
        self.wait_to_read()
        # check eq. 2.51 with the real numbers: the solved link puts C exactly where it is
        U = POSES
        A_D, C_D = T_inv(U["A"]) @ U["D"], T_inv(U["C"]) @ U["D"]
        B_C = T_inv(U["B"]) @ U["A"] @ A_D @ T_inv(C_D)
        assert np.allclose(U["B"] @ B_C, U["C"])


class ChainIsForwardKinematics(SectionScene):
    """Base -> link 1 -> link 2 -> tool: forward kinematics is a transform chain (Chapter 3)."""

    def construct(self):
        robot_view(self.frame)
        self.frame.move_to([1.3, 0.3, 0.6])
        self.section_title(*TITLE)
        q1, q2 = ValueTracker(20), ValueTracker(40)
        L1, L2 = 1.6, 1.2

        def poses():
            T01 = T(Rz(q1.get_value() * DEG))
            T12 = T(Rz(q2.get_value() * DEG), [L1, 0, 0])
            T2t = T(None, [L2, 0, 0])
            return [T01, T01 @ T12, T01 @ T12 @ T2t]

        frames = [Frame3D(name=n, length=0.5 * ARROW_LEN, label_size=24) for n in ("1", "2", "T")]
        for i, f in enumerate(frames):
            f.follow(lambda i=i: poses()[i][:3, :3], lambda i=i: poses()[i][:3, 3])
        rods = always_redraw(lambda: Group(
            Line3D(ORIGIN, poses()[1][:3, 3], width=0.06, color=GREY_B),
            Line3D(poses()[1][:3, 3], poses()[2][:3, 3], width=0.06, color=GREY_B)))
        self.add(Frame3D(name="0", length=0.6 * ARROW_LEN, faded=True, label_size=24), rods, *frames)
        eq = Tex(r"{}^0_T T = {}^0_1 T\; {}^1_2 T\; {}^2_T T", font_size=40).to_corner(UR, buff=0.5).fix_in_frame()
        self.play(Write(eq), *self.say("A robot arm is a chain like this: a frame on every link, one transform per joint."))
        self.wait_to_read()
        self.play(q1.animate.set_value(60), q2.animate.set_value(-30), run_time=2.5,
                  *self.say("Move a joint and only its own transform changes; the product says where the tool is."))
        self.wait_to_read()
        self.caption("That's forward kinematics: Chapter 3, and Week 1's SO-101 arm.")


SCENES_IN_ORDER = [TwoRoutes, SolveForTheUnknown, ChainIsForwardKinematics]
