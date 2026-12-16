"""Craig §2.2: the right-hand rule, and what "right-handed frame" means. Six short captioned scenes.

    .\\manimgl videos/craig/s2_2_right_hand_rule.py LookFromAbove          live window
    python -m studio render-videos --id right-hand-rule                      all scenes, joined
"""
from manimlib import *

from manip.anim import Frame3D, SectionScene, TurnArc, robot_view
from manip.anim.style import AXIS_COLORS
from craig_math import Rz

RED_X, GREEN_Y, BLUE_Z = AXIS_COLORS
# Caption colours: whole phrases only (t2c matches any substring)
AXES = {"red $x$": RED_X, "green $y$": GREEN_Y, "blue $z$": BLUE_Z}
# Where to put the camera to look down an axis from its tip, (theta, phi) for frame.reorient. Tilted a
# little off the axis, so the arrow pointing at you still shows as a short stub instead of a dot.
TOP_VIEW = (-12, 14)
FROM_X_TIP = (78, 76)
FROM_Y_TIP = (168, 76)


class LookFromAbove(SectionScene):
    """From z's tip, x -> y is anticlockwise: that IS the right-hand rule."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(r"\S 2.2", "The right-hand rule")
        A = Frame3D(name="A")
        self.play(FadeIn(A), *self.say("A frame: three arrows at right angles, red $x$, green $y$, blue $z$.", AXES))
        self.wait_to_read()
        self.caption("Blue can't point just anywhere: the right-hand rule decides which way.")
        # glide the camera above z's tip, so blue points straight at us
        self.play(self.frame.animate.reorient(*TOP_VIEW),
                  *self.say("Look down from the tip of blue $z$, so it points straight at you.", AXES), run_time=2.5)
        self.wait_to_read()
        # a curved arrow from x towards y, growing from 0 to 90 degrees
        angle = ValueTracker(0)
        self.add(TurnArc(OUT, lambda: angle.get_value() * DEG, radius=0.9))
        self.play(angle.animate.set_value(90),
                  *self.say("The short way from red $x$ to green $y$ is anticlockwise.", AXES), run_time=2)
        self.wait_to_read()
        self.caption(r"That is the whole rule: seen from $z$'s tip, $x \to y$ turns anticlockwise.")


class ThumbAndCurl(SectionScene):
    """Thumb along z, fingers curl x -> y: the positive direction of a turn about z."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(r"\S 2.2", "The right-hand rule")
        A = Frame3D(name="A", faded=True)
        self.add(A)
        # a fat yellow arrow for the thumb, along +z
        thumb = Line3D(ORIGIN, 2.3 * OUT, width=0.09, color=YELLOW)
        self.play(ShowCreation(thumb), *self.say("Point your right thumb along blue $z$.", AXES))
        self.wait_to_read()
        angle = ValueTracker(0)
        self.add(TurnArc(OUT, lambda: angle.get_value() * DEG, radius=0.9, height=1.2))
        self.play(angle.animate.set_value(300),
                  *self.say("Your fingers curl around it this way: that's a positive turn about $z$."), run_time=3)
        self.wait_to_read()
        # frame B starts on A and turns +90 degrees about z
        turn = ValueTracker(0)
        B = Frame3D(name="B").follow(lambda: Rz(turn.get_value() * DEG))
        self.play(FadeIn(B), *self.say(r"Turn a frame B by $+90^\circ$ about $z$ and watch where its arrows go."))
        self.wait_to_read()
        self.play(turn.animate.set_value(90), run_time=2.5)
        self.caption(r"$\hat{x}_B$ lands on $A$'s $+y$, and $\hat{y}_B$ lands on $A$'s $-x$.")


class TheLoop(SectionScene):
    """The same rule about every axis: x -> y about z, y -> z about x, z -> x about y."""

    def construct(self):
        self.section_title(r"\S 2.2", "The right-hand rule")
        self.frame.reorient(*TOP_VIEW)
        A = Frame3D(name="A")
        self.add(A)
        loop = Tex(r"x \to y \to z \to x", font_size=40).to_corner(UR, buff=0.4).fix_in_frame()
        self.play(Write(loop), *self.say(r"It works the same about every axis: follow the loop $x \to y \to z \to x$."))
        self.wait_to_read()
        # (camera, axis, caption) for each turn of the loop
        steps = [
            (TOP_VIEW, OUT, r"From $z$'s tip: $x \to y$ is anticlockwise."),
            (FROM_X_TIP, RIGHT, r"From $x$'s tip: $y \to z$ is anticlockwise."),
            (FROM_Y_TIP, UP, r"From $y$'s tip: $z \to x$ is anticlockwise."),
        ]
        for view, axis, text in steps:
            angle = ValueTracker(0)
            arc = TurnArc(axis, lambda a=angle: a.get_value() * DEG, radius=0.9)
            self.play(self.frame.animate.reorient(*view), *self.say(text), run_time=2)
            self.add(arc)
            self.play(angle.animate.set_value(90), run_time=1.5)
            self.wait_to_read()
            self.remove(arc)
        self.play(self.frame.animate.reorient(-35, 70), run_time=1.5)
        self.caption(r"Thumb on one arrow, fingers curl from the next one to the one after.")


class CrossProducts(SectionScene):
    """The loop is also the cross product: x̂ × ŷ = ẑ, and going backwards gives a minus sign."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(r"\S 2.2", "The right-hand rule")
        A = Frame3D(name="A")
        self.add(A)
        rows = VGroup(
            Tex(r"\hat{x} \times \hat{y} = \hat{z}"),
            Tex(r"\hat{y} \times \hat{z} = \hat{x}"),
            Tex(r"\hat{z} \times \hat{x} = \hat{y}"),
        ).arrange(DOWN, aligned_edge=LEFT).scale(0.8).to_corner(UR, buff=0.5).fix_in_frame()
        self.play(Write(rows[0]), *self.say(r"The cross product follows the same loop: $\hat{x} \times \hat{y} = \hat{z}$."))
        self.wait_to_read()
        self.play(Write(rows[1]), Write(rows[2]), *self.say("Every pair in loop order gives the third arrow."))
        self.wait_to_read()
        back = Tex(r"\hat{y} \times \hat{x} = -\hat{z}", color=YELLOW).scale(0.8).next_to(rows, DOWN, buff=0.4)
        back.fix_in_frame()
        self.play(Write(back), *self.say("Go against the loop and you get a minus sign."))
        self.wait_to_read()
        self.caption(r"So a frame is right-handed exactly when $\hat{x} \times \hat{y} = \hat{z}$.")


class NegativeTurns(SectionScene):
    """A negative angle curls the other way: -90 degrees about +z is +90 degrees about -z."""

    def construct(self):
        self.section_title(r"\S 2.2", "The right-hand rule")
        self.frame.reorient(*TOP_VIEW)
        A = Frame3D(name="A", faded=True)
        turn = ValueTracker(0)
        B = Frame3D(name="B").follow(lambda: Rz(turn.get_value() * DEG))
        self.add(A, B)
        self.add(TurnArc(OUT, lambda: turn.get_value() * DEG, radius=0.9))
        self.caption(r"A negative angle curls the other way. Turn B by $-90^\circ$ about $z$:")
        self.play(turn.animate.set_value(-90), run_time=2.5)
        self.caption(r"Clockwise from $z$'s tip: $\hat{x}_B$ lands on $-y$, and $\hat{y}_B$ on $+x$.")
        # move to the side to show the thumb along -z
        self.play(self.frame.animate.reorient(-35, 70), run_time=2)
        thumb = Line3D(ORIGIN, 2.3 * IN, width=0.09, color=YELLOW)
        self.play(ShowCreation(thumb), *self.say("With your hand: point the thumb down, along $-z$, and curl as usual."))
        self.wait_to_read()
        self.caption(r"Same turn: $-90^\circ$ about $+z$ is $+90^\circ$ about $-z$.")


class MirrorFrame(SectionScene):
    """Flip z and the frame is left-handed: no rotation reaches it (determinant -1)."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(r"\S 2.2", "The right-hand rule")
        A = Frame3D(name="A")
        self.add(A)
        self.caption("Now flip only the blue arrow, so it points down.")
        # a "frame" whose matrix is not a rotation: z flipped (the toolkit draws it as it is)
        A.set_pose(np.diag([1.0, 1.0, -1.0]))
        self.wait(0.6)
        self.play(self.frame.animate.reorient(0, 180),
                  *self.say(r"Look from the new blue tip, below: $x \to y$ is now clockwise."), run_time=2.5)
        self.wait_to_read()
        self.caption("That's a left-handed frame: a mirror image. Its matrix has determinant $-1$.")
        self.play(self.frame.animate.reorient(-35, 70), run_time=2)
        self.caption(r"No rotation can turn a right-handed frame into it. Rotation matrices always have $\det R = +1$.")


SCENES_IN_ORDER = [LookFromAbove, ThumbAndCurl, TheLoop, CrossProducts, NegativeTurns, MirrorFrame]
