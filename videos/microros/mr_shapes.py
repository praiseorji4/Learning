"""Shapes shared by the micro-ROS lesson videos: flat 2D boxes, arrows and code, drawn with Pango Text.

No LaTeX here on purpose: the narrated captions use the "basic" template (manip.anim.voice), and everything
else on screen is plain Text, so a missing LaTeX package can't break a render.
"""
from manimlib import (DOWN, GREY_B, GREY_D, LEFT, RIGHT, UP, WHITE, Arrow, RoundedRectangle, Text, VGroup)

MONO = "DejaVu Sans Mono"
SANS = "DejaVu Sans"


def label(text, size=26, color=WHITE, mono=False):
    return Text(text, font=MONO if mono else SANS, font_size=size).set_color(color)


def card(title, color, width=3.2, height=1.6, sub=None, size=28):
    """A rounded box with a name, and an optional smaller line under it."""
    box = RoundedRectangle(width=width, height=height, corner_radius=0.2)
    box.set_stroke(color, 3).set_fill(color, 0.12)
    words = VGroup(label(title, size, color))
    if sub:
        words.add(label(sub, int(size * 0.65), GREY_B))
    words.arrange(DOWN, buff=0.12).move_to(box)
    return VGroup(box, words)


def code(lines, size=22, color=WHITE, width=None):
    """A block of code lines in a dark panel. .lines is the list of line mobjects, for highlighting."""
    # Pango drops leading spaces, so indentation is put back by hand, one character width per space
    char = label("M", size, mono=True).get_width()
    rows = VGroup(*[label(line.lstrip() or " ", size, color, mono=True) for line in lines])
    rows.arrange(DOWN, buff=0.12, aligned_edge=LEFT)
    for row, line in zip(rows, lines):
        row.shift(RIGHT * char * (len(line) - len(line.lstrip())))
    panel = RoundedRectangle(width=(width or rows.get_width() + 0.6), height=rows.get_height() + 0.5,
                             corner_radius=0.15)
    panel.set_stroke(GREY_D, 2).set_fill("#111418", 1)
    panel.move_to(rows)
    group = VGroup(panel, rows)
    group.lines = rows
    return group


def memory_box(name, value, color, width=1.8):
    """A variable drawn as a box: its value inside, its name above."""
    box = RoundedRectangle(width=width, height=0.9, corner_radius=0.08).set_stroke(color, 3).set_fill(color, 0.1)
    val = label(value, 28, WHITE, mono=True).move_to(box)
    name_t = label(name, 22, color, mono=True).next_to(box, UP, buff=0.12)
    g = VGroup(box, val, name_t)
    g.box, g.value, g.name = box, val, name_t
    return g


def link(a, b, color=WHITE, buff=0.15):
    """An arrow from the right side of a to the left side of b."""
    return Arrow(a.get_right(), b.get_left(), buff=buff).set_color(color)


def down_link(a, b, color=WHITE, buff=0.12):
    return Arrow(a.get_bottom(), b.get_top(), buff=buff).set_color(color)


__all__ = ["MONO", "SANS", "label", "card", "code", "memory_box", "link", "down_link", "LEFT", "RIGHT"]
