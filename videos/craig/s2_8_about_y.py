"""Craig §2.8 (eq. 2.78), slowly: the turn about y, the one that trips people up. One scene per idea:
your hand, the loop read from the axle, a quarter turn, reading the columns, and why the minus is in the
bottom row.

    .\\manimgl videos/craig/s2_8_about_y.py QuarterTurn           live window
    python -m studio render-videos --id about-y                   all scenes, joined
"""
from manimlib import *

from manip.anim import Frame3D, SectionScene, TurnArc, robot_view
from manip.anim.style import ARROW_LEN, AXIS_COLORS
from craig_math import Rx, Ry, Rz

RED_X, GREEN_Y, BLUE_Z = AXIS_COLORS
COLOR = {"x": RED_X, "y": GREEN_Y, "z": BLUE_Z}
TITLE = (r"\S 2.8", "The turn about $y$, slowly")
# Caption colours: whole phrases only (t2c matches any substring)
AXES = {"red $x$": RED_X, "green $y$": GREEN_Y, "blue $z$": BLUE_Z}
# Looking down y from its tip (tilted a little so the arrow pointing at you shows as a stub): z is up, x is left
FROM_Y_TIP = (168, 76)
C, S = r"\cos\theta", r"\sin\theta"
RY_TEX = [[C, "0", S], ["0", "1", "0"], ["-" + S, "0", C]]
RZ_TEX = [[C, "-" + S, "0"], [S, C, "0"], ["0", "0", "1"]]
RX_TEX = [["1", "0", "0"], ["0", C, "-" + S], ["0", S, C]]
LOOP_ORDER = [2, 0, 1]  # z, x, y: the loop read from the arrow after the axle y


def check():
    """What the scenes say, checked at import: a wrong claim stops the render."""
    q, t = np.pi / 2, 0.5
    assert np.allclose(Ry(q) @ [0, 0, 1], [1, 0, 0])    # +90 about y: blue lands on +x...
    assert np.allclose(Ry(q) @ [1, 0, 0], [0, 0, -1])   # ...and red is pushed down to -z
    c, s = np.cos(t), np.sin(t)
    assert np.allclose(Ry(t)[:, 0], [c, 0, -s]) and np.allclose(Ry(t)[:, 2], [s, 0, c])
    assert Ry(t)[2, 0] < 0                               # the minus: row z (bottom), column x
    # R_Y with rows and columns in loop order (z, x, y) is R_Z in (x, y, z); likewise R_X in (y, z, x)
    assert np.allclose(Ry(t)[np.ix_(LOOP_ORDER, LOOP_ORDER)], Rz(t))
    assert np.allclose(Rx(t)[np.ix_([1, 2, 0], [1, 2, 0])], Rz(t))


check()


def sym_matrix(entries, size=32):
    """A matrix of TeX strings, columns coloured like B's arrows (red, green, blue)."""
    m = Matrix(entries, h_buff=0.45, v_buff=0.4, element_config=dict(font_size=size))
    return m.set_column_colors(*AXIS_COLORS)


class ThumbAtYou(SectionScene):
    """Thumb along +y, fingers curl from z towards x. From y's tip (thumb at your eyes) that's anticlockwise."""

    def construct(self):
        robot_view(self.frame)
        self.section_title(*TITLE)
        self.add(Frame3D(name="A"))
        self.caption("Turning about green $y$ trips most people up. One step at a time.", t2c=AXES)
        # a fat yellow line for the thumb, along +y
        thumb = Line3D(ORIGIN, 2.3 * UP, width=0.09, color=YELLOW)
        self.play(ShowCreation(thumb), *self.say("Point your right thumb along green $y$. That arrow is the axle.", AXES))
        self.wait_to_read()
        # three curled "fingers": arcs round y at different heights, growing together
        curl = ValueTracker(0)
        self.add(*(TurnArc(UP, lambda: curl.get_value() * DEG, radius=0.45, height=h) for h in (0.5, 0.8, 1.1)))
        self.play(curl.animate.set_value(270), run_time=3,
                  *self.say("Wrap your fingers round it: they curl from blue $z$ towards red $x$.", AXES))
        self.wait_to_read()
        self.play(self.frame.animate.reorient(*FROM_Y_TIP), run_time=2.5,
                  *self.say("Now look down green $y$ from its tip, so the thumb points straight at you.", AXES))
        self.wait_to_read()
        self.caption("Try it: thumbs-up, thumb pointing at your own eyes. Your fingers curl anticlockwise.")
        self.caption("Seen from $y$'s tip, blue (up) curls anticlockwise towards red (on the left).")


def loop_rule(axle, a, b):
    """'about y:  z -> x', each letter in its axis colour."""
    # set_color after building: a color= argument doesn't take here
    parts = VGroup(TexText("about", font_size=34), Tex(axle, font_size=40).set_color(COLOR[axle]), Tex(r":\quad", font_size=40),
                   Tex(a, font_size=40).set_color(COLOR[a]), Tex(r"\to", font_size=40), Tex(b, font_size=40).set_color(COLOR[b]))
    return parts.arrange(RIGHT, buff=0.12)


class StartAtTheAxle(SectionScene):
    """The loop x -> y -> z -> x, read from the axle: about y, the next arrow (z) swings towards the one after (x)."""

    def construct(self):
        self.section_title(*TITLE)
        center, r = 2.2 * LEFT + 0.3 * UP, 1.5
        where = {"x": 90, "y": -30, "z": 210}  # degrees round the circle: x on top, going clockwise
        pos = {k: center + r * np.array([np.cos(a * DEG), np.sin(a * DEG), 0]) for k, a in where.items()}
        letters = {k: Tex(k, font_size=64).set_color(COLOR[k]).move_to(pos[k]) for k in "xyz"}
        # three clockwise arcs x -> y -> z -> x, leaving a gap round each letter
        arcs = VGroup(*(Arc(start_angle=(where[k] - 22) * DEG, angle=-76 * DEG, radius=r, arc_center=center)
                        .add_tip(width=0.2, length=0.2).set_stroke(GREY_B, 3) for k in "xyz"))
        ring = VGroup(*letters.values(), arcs).fix_in_frame()
        self.play(FadeIn(ring), *self.say(r"The loop: $x \to y \to z \to x$, round and round."))
        self.wait_to_read()
        mark = Circle(radius=0.42).set_stroke(YELLOW, 4).move_to(pos["y"]).fix_in_frame()
        tag = TexText("axle", font_size=30, color=YELLOW).next_to(mark, DOWN, buff=0.12).fix_in_frame()
        self.play(ShowCreation(mark), FadeIn(tag), *self.say("Start at the axle: green $y$.", AXES))
        self.wait_to_read()
        # light up the next two arcs in turn: y -> z, then z -> x
        step1 = arcs[1].copy().set_stroke(YELLOW, 6).fix_in_frame()
        self.play(ShowCreation(step1), Indicate(letters["z"]),
                  *self.say("One step on: blue $z$. That is the arrow that swings.", AXES))
        self.wait_to_read()
        step2 = arcs[2].copy().set_stroke(YELLOW, 6).fix_in_frame()
        self.play(ShowCreation(step2), Indicate(letters["x"]),
                  *self.say("One more step: red $x$. That is where it swings towards.", AXES))
        self.wait_to_read()
        rules = VGroup(loop_rule("z", "x", "y"), loop_rule("x", "y", "z"), loop_rule("y", "z", "x"))
        rules.arrange(DOWN, aligned_edge=LEFT, buff=0.4).move_to(3.4 * RIGHT + 0.3 * UP).fix_in_frame()
        box = SurroundingRectangle(rules[2], buff=0.12).set_stroke(YELLOW, 3).fix_in_frame()
        self.play(FadeIn(rules[2]), ShowCreation(box), *self.say("So about green $y$: blue $z$ swings towards red $x$.", AXES))
        self.wait_to_read()
        self.play(FadeIn(rules[0]), FadeIn(rules[1]), *self.say("The same recipe gives the other two turns."))
        self.wait_to_read()
        self.caption("Axle, then the next arrow swings towards the one after. That's all the loop says.")


class QuarterTurn(SectionScene):
    """+90 degrees about y: blue lands on +x (where red was), red is pushed down to -z."""

    def construct(self):
        self.frame.reorient(*FROM_Y_TIP)
        self.section_title(*TITLE)
        turn = ValueTracker(0)
        A = Frame3D(name="A", faded=True)
        B = Frame3D(name="B").hide_label(1).follow(lambda: Ry(turn.get_value() * DEG))  # y_B stays on y_A
        minus_z = DashedLine(ORIGIN, -ARROW_LEN * OUT, dash_length=0.08).set_stroke(BLUE_Z, 3, opacity=0.7)

        def tip(i):
            """Where the tip of B's arrow i is now."""
            return ARROW_LEN * Ry(turn.get_value() * DEG)[:, i]

        # TracedPath draws the path a point has followed so far
        trails = VGroup(TracedPath(lambda: tip(2), stroke_color=BLUE_Z, stroke_width=4),
                        TracedPath(lambda: tip(0), stroke_color=RED_X, stroke_width=4))
        self.add(A, minus_z, B, trails, TurnArc(UP, lambda: turn.get_value() * DEG, radius=0.6))
        self.caption(r"Turn B by $+90^\circ$ about green $y$, seen from $y$'s tip. Watch the blue and red tips.", t2c=AXES)
        self.play(turn.animate.set_value(90), run_time=3.5)
        self.wait(0.5)
        self.play(Indicate(B.arrow(2), scale_factor=1.15),
                  *self.say(r"Blue swung anticlockwise and landed on $+x$: where red started.", AXES))
        self.wait_to_read()
        self.play(Indicate(B.arrow(0), scale_factor=1.15),
                  *self.say(r"Red was pushed on, a quarter turn further: down to $-z$ (the dashed line).", AXES))
        self.wait_to_read()
        self.caption("Blue chases red; red runs on to minus blue. Remember that picture.")
        self.play(self.frame.animate.reorient(-35, 70), run_time=2.5,
                  *self.say("From the side: green never moved. Blue lies along $x$; red points down."))
        self.wait_to_read()


class ReadTheColumns(SectionScene):
    """At 30 degrees, read each column off an arrow's tip: red = (c, 0, -s), blue = (s, 0, c)."""

    def construct(self):
        self.frame.reorient(*FROM_Y_TIP)
        self.section_title(*TITLE)
        R = Ry(30 * DEG)
        A = Frame3D(name="A", faded=True)
        B = Frame3D(R, name="B").hide_label(1)
        self.add(A, B, TurnArc(UP, lambda: 30 * DEG, radius=0.6))
        m = sym_matrix(RY_TEX)
        cols = VGroup(*(Tex(rf"\hat{{{k}}}_B", font_size=28).set_color(COLOR[k]).next_to(m.get_column(j), UP, buff=0.3)
                        for j, k in enumerate("xyz")))
        rows = VGroup(*(Tex(k, font_size=28).set_color(GREY_B).move_to([m.get_left()[0] - 0.3, m.get_row(i).get_y(), 0])
                        for i, k in enumerate("xyz")))
        name = Tex(r"R_Y(\theta) =", font_size=34)
        panel = VGroup(name, VGroup(rows, m, cols)).arrange(RIGHT, buff=0.25).to_corner(UR, buff=0.4).fix_in_frame()
        self.play(FadeIn(name), FadeIn(m.get_brackets()), FadeIn(cols), FadeIn(rows),
                  *self.say(r"Stop at $\theta = 30^\circ$. Each column is one of B's arrows, in A's $x, y, z$."))
        self.wait_to_read()
        for j, lines in ((0, [r"Red's tip: $\cos\theta$ along $x$ ($0.87$)...",
                              r"...and $\sin\theta$ downwards ($0.5$): that's $-\sin\theta$ along $z$.",
                              r"So column 1 is red: $(\cos\theta,\ 0,\ -\sin\theta)$."]),
                         (2, [r"Blue's tip: $\sin\theta$ along $x$ ($0.5$)...",
                              r"...and $\cos\theta$ up $z$ ($0.87$).",
                              r"So column 3 is blue: $(\sin\theta,\ 0,\ \cos\theta)$."])):
            p = ARROW_LEN * R[:, j]
            on_x, on_z = np.array([p[0], 0, 0]), np.array([0, 0, p[2]])
            # the two parts of the tip, as yellow pieces of A's x and z axes, with dashed lines to the tip
            x_part = Line(ORIGIN, on_x).set_stroke(YELLOW, 7)
            z_part = Line(ORIGIN, on_z).set_stroke(YELLOW, 7)
            dashes = VGroup(DashedLine(p, on_x, dash_length=0.07), DashedLine(p, on_z, dash_length=0.07)).set_stroke(WHITE, 2)
            self.play(Indicate(B.arrow(j), scale_factor=1.12), ShowCreation(dashes[0]), ShowCreation(x_part), *self.say(lines[0]))
            self.wait_to_read()
            self.play(ShowCreation(dashes[1]), ShowCreation(z_part), *self.say(lines[1]))
            self.wait_to_read()
            self.play(FadeIn(m.get_column(j)), *self.say(lines[2]))
            self.wait_to_read()
            self.play(FadeOut(VGroup(x_part, z_part, dashes)), run_time=0.4)
        self.play(FadeIn(m.get_column(1)), *self.say("Green is the axle: column 2 stays $(0, 1, 0)$."))
        self.wait_to_read()
        box = SurroundingRectangle(m.mob_matrix[2][0], buff=0.08).set_stroke(YELLOW, 3).fix_in_frame()
        self.play(ShowCreation(box), *self.say(r"Red's $-\sin\theta$ is its $z$ entry: row $z$, column $x$. The bottom row."))
        self.wait_to_read()


class WhyTheBottomRow(SectionScene):
    """R_Y only looks odd: written in loop order (z, x, y) it is R_Z's pattern exactly."""

    def construct(self):
        self.section_title(*TITLE)
        mats = VGroup()
        for label, tex in (("X", RX_TEX), ("Y", RY_TEX), ("Z", RZ_TEX)):
            m = sym_matrix(tex, size=30)
            mats.add(VGroup(Tex(rf"R_{label}(\theta) =", font_size=32).next_to(m, LEFT, buff=0.15), m))
        mats.arrange(RIGHT, buff=0.5).set_max_width(FRAME_WIDTH - 0.6).move_to(0.6 * UP).fix_in_frame()
        boxes = VGroup(*(SurroundingRectangle(mats[k][1].mob_matrix[r][c], buff=0.06).set_stroke(YELLOW, 3)
                         for k, r, c in ((0, 1, 2), (1, 2, 0), (2, 0, 1)))).fix_in_frame()
        self.play(FadeIn(mats), ShowCreation(boxes),
                  *self.say(r"In $R_X$ and $R_Z$ the $-\sin\theta$ is above the diagonal. In $R_Y$ it's below. Why?"))
        self.wait_to_read()
        ry, rz = mats[1][1], mats[2][1]
        # R_Y alone, big, with x, y, z labels on its rows and columns
        self.play(FadeOut(mats[0]), FadeOut(boxes), FadeOut(mats[2][0]), FadeOut(mats[1][0]),
                  mats[1][1].animate.scale(1.3).move_to(2.6 * LEFT + 0.3 * UP),
                  mats[2][1].animate.scale(1.3).move_to(3.2 * RIGHT + 0.3 * UP))
        tags = VGroup(Tex(r"R_Y", font_size=36).next_to(ry, UP, buff=0.7), Tex(r"R_Z", font_size=36).next_to(rz, UP, buff=0.7))
        row_tags = VGroup(*(Tex(k, font_size=30).set_color(GREY_B).move_to([ry.get_left()[0] - 0.3, ry.get_row(i).get_y(), 0])
                            for i, k in enumerate("xyz")))
        col_tags = VGroup(*(Tex(k, font_size=30).set_color(GREY_B).next_to(ry.get_column(j), UP, buff=0.25)
                            for j, k in enumerate("xyz")))
        VGroup(tags, row_tags, col_tags).fix_in_frame()
        self.play(FadeIn(tags), FadeIn(row_tags), FadeIn(col_tags),
                  *self.say("Rows and columns are always written in the order $x, y, z$."))
        self.wait_to_read()
        self.caption(r"But the loop, read from the axle $y$, goes $z, x, y$. Rewrite $R_Y$ in that order:")
        # move every entry (and label) of R_Y to its place in loop order: z first, then x, then y
        new = {old: k for k, old in enumerate(LOOP_ORDER)}  # x -> 1, y -> 2, z -> 0
        slots = sym_matrix([[RY_TEX[a][b] for b in LOOP_ORDER] for a in LOOP_ORDER], size=30).scale(1.3).move_to(ry)
        moves = [ry.mob_matrix[i][j].animate.move_to(slots.mob_matrix[new[i]][new[j]]) for i in range(3) for j in range(3)]
        moves += [row_tags[i].animate.move_to([slots.get_left()[0] - 0.3, slots.get_row(new[i]).get_y(), 0])
                  for i in range(3)]
        moves += [col_tags[j].animate.set_x(slots.get_column(new[j]).get_x()) for j in range(3)]
        # the columns change width, so the brackets move to fit too
        moves.append(Transform(ry.get_brackets(), slots.get_brackets().fix_in_frame()))
        self.play(*moves, run_time=3)
        self.wait(0.5)
        box_y = SurroundingRectangle(ry.mob_matrix[2][0], buff=0.06).set_stroke(YELLOW, 3).fix_in_frame()
        box_z = SurroundingRectangle(rz.mob_matrix[0][1], buff=0.06).set_stroke(YELLOW, 3).fix_in_frame()
        self.play(ShowCreation(box_y), ShowCreation(box_z),
                  *self.say(r"Now it's $R_Z$'s pattern exactly: $\cos, -\sin$ on top, $\sin, \cos$ below, the axle's 1 last."))
        self.wait_to_read()
        self.caption(r"Same turn, same pattern. The minus only looks out of place because $x$ is written before $z$.")
        self.caption(r"In words: red runs towards $-z$, so red's column ($x$) gets $-\sin\theta$ in the $z$ row.")


SCENES_IN_ORDER = [ThumbAtYou, StartAtTheAxle, QuarterTurn, ReadTheColumns, WhyTheBottomRow]
