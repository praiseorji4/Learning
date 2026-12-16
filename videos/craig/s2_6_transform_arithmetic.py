"""Craig §2.5-2.6: transformation arithmetic. Compound transforms (ᴬ꜀T = ᴬᵦT ᴮ꜀T, eq. 2.41) and the
inverse (eq. 2.45), which is not the transpose.
"""
from manimlib import *

from manip.anim import Frame3D, SectionScene, robot_view
from manip.anim.style import ARROW_LEN
from craig_math import Rz, T, T_inv, apply

TITLE = (r"\S 2.6", "Compound and inverse transforms")
T_AB = T(Rz(40 * DEG), [1.8, -0.4, 0.0])
T_BC = T(Rz(60 * DEG), [1.2, 0.6, 0.6])
T_AC = T_AB @ T_BC
SMALL = 0.75 * ARROW_LEN


def frame_at(Tm, name, faded=False):
    return Frame3D(Tm[:3, :3], origin=Tm[:3, 3], name=name, length=SMALL, faded=faded)


def link(a, b):
    """A thin white rod between two frame origins."""
    return Line3D(a, b, width=0.025, color=GREY_B)


class ChainOfFrames(SectionScene):
    """C is known in B, and B in A: so C is known in A."""

    def construct(self):
        robot_view(self.frame)
        self.frame.move_to([1.2, 0.2, 0.6])
        self.section_title(*TITLE)
        A = Frame3D(name="A", length=SMALL)
        B = frame_at(T_AB, "B")
        C = frame_at(T_AC, "C")
        self.add(A)
        self.play(FadeIn(B), ShowCreation(link(ORIGIN, T_AB[:3, 3])),
                  *self.say(r"${}^A_B T$ says where B is in A: how it's turned, and where its origin is."))
        self.wait_to_read()
        self.play(FadeIn(C), ShowCreation(link(T_AB[:3, 3], T_AC[:3, 3])),
                  *self.say(r"${}^B_C T$ says where C is, measured from B."))
        self.wait_to_read()
        self.caption("Think of links of an arm: each joint knows only the next one. Where is C in A?")


class CompoundTransform(SectionScene):
    """ᴬ꜀T = ᴬᵦT ᴮ꜀T: the inner B's match up, like cancelling fractions."""

    def construct(self):
        robot_view(self.frame)
        self.frame.move_to([1.2, 0.2, 0.6])
        self.section_title(*TITLE)
        self.add(Frame3D(name="A", length=SMALL, faded=True), frame_at(T_AB, "B", faded=True), frame_at(T_AC, "C"))
        self.add(link(ORIGIN, T_AB[:3, 3]), link(T_AB[:3, 3], T_AC[:3, 3]))
        p_c = np.array([0.5, 0.4, 0.3])
        p = apply(T_AC, p_c)
        self.add(Sphere(radius=0.07, resolution=(16, 8)).set_color(YELLOW).move_to(p))
        eq = Tex(r"{}^A_C T = {}^A_B T \; {}^B_C T", t2c={"B": YELLOW}, font_size=42)
        eq.to_corner(UR, buff=0.5).fix_in_frame()
        self.play(Write(eq), *self.say(r"Map a point from C to B with ${}^B_C T$, then from B to A with ${}^A_B T$."))
        self.wait_to_read()
        self.caption("The B's sit next to each other and cancel, like fractions: C in A (eq. 2.41).")
        self.caption("Order matters: the transform nearest the point acts first. Matrices don't commute.")
        assert np.allclose(apply(T_AB, apply(T_BC, p_c)), p)


class InverseTransform(SectionScene):
    """Where is A's origin seen from B? Not at -p: at -Rᵀp."""

    def construct(self):
        robot_view(self.frame)
        self.frame.move_to([1.0, 0.5, 0.5])
        self.section_title(*TITLE)
        T_ab = T(Rz(90 * DEG), [2.0, 0.0, 0.0])
        A = Frame3D(name="A", length=SMALL)
        B = frame_at(T_ab, "B")
        self.add(A, B)
        self.caption(r"B is A turned $90^\circ$ about $z$ and moved 2 along $x$: ${}^A P_{BORG} = (2, 0, 0)$.")
        back = Line3D(T_ab[:3, 3], ORIGIN, width=0.04, color=YELLOW)
        self.play(ShowCreation(back), *self.say("Going back: where is A's origin, measured along B's arrows?"))
        self.wait_to_read()
        p_in_b = T_inv(T_ab)[:3, 3]
        self.play(Indicate(B.arrow(1), scale_factor=1.2),
                  *self.say(rf"B's green arrow points along A's $-x$, so A's origin is 2 along $\hat{{y}}_B$: "
                            rf"$({int(round(p_in_b[0]))},\ {int(round(p_in_b[1]))},\ {int(round(p_in_b[2]))})$."))
        self.wait_to_read()
        eq = Tex(r"{}^B_A T = \begin{bmatrix} {}^A_B R^T & -{}^A_B R^T\, {}^A P_{BORG} \\ 0 \ \ 0 \ \ 0 & 1 \end{bmatrix}",
                 font_size=34).to_corner(UR, buff=0.5).fix_in_frame()
        self.play(Write(eq), *self.say(r"Turn back with $R^T$, and the origin comes back as $-R^T p$, not $-p$ (eq. 2.45)."))
        self.wait_to_read()


class NotTheTranspose(SectionScene):
    """A rotation's inverse is its transpose; a 4x4 transform's is not."""

    def construct(self):
        self.section_title(*TITLE)
        rows = VGroup(
            Tex(r"R^{-1} = R^{T}"),
            Tex(r"T^{-1} \neq T^{T}"),
            Tex(r"T^{T} = \begin{bmatrix} R^T & 0 \\ p^T & 1 \end{bmatrix}"
                r"\quad\text{(the origin ends up in the bottom row!)}", font_size=34),
        ).arrange(DOWN, buff=0.5).move_to(0.3 * UP).fix_in_frame()
        self.play(Write(rows[0]), *self.say("For a rotation matrix, the inverse is the transpose."))
        self.wait_to_read()
        self.play(Write(rows[1]), *self.say("For a 4×4 transform, it isn't."))
        self.wait_to_read()
        self.play(Write(rows[2]), *self.say("Transposing moves the origin into the bottom row: it's no longer a transform at all."))
        self.wait_to_read()
        self.caption(r"Use $\begin{bmatrix} R^T & -R^T p \\ 0 & 1 \end{bmatrix}$: cheap, and exact.")


SCENES_IN_ORDER = [ChainOfFrames, CompoundTransform, InverseTransform, NotTheTranspose]
