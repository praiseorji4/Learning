"""TurnArc: a curved arrow around an axis that shows which way a turn goes (the right-hand rule).

    arc = TurnArc(OUT, lambda: theta.get_radians())   # around z, growing with the slider
    self.add(arc)

A positive angle curls the way your right hand's fingers curl when your thumb points along the axis:
around z that is x -> y (anticlockwise seen from above z), around x it is y -> z, around y it is z -> x.
"""
from __future__ import annotations

import numpy as np
from manimlib import DEG, OUT, YELLOW, Arc, VGroup

# For a turn about x, y or z: the arrow the arc starts from, and the one it curls towards
CYCLE = {0: (1, 2), 1: (2, 0), 2: (0, 1)}  # x: y -> z,  y: z -> x,  z: x -> y


def _basis_for(axis: np.ndarray) -> np.ndarray:
    """A 3x3 matrix whose columns are (start direction, curl-towards direction, axis), right-handed."""
    n = axis / np.linalg.norm(axis)
    for i in range(3):
        # A coordinate axis gets the x -> y -> z -> x loop, so the arc starts somewhere familiar
        if np.allclose(n, np.eye(3)[i]):
            a, b = CYCLE[i]
            return np.column_stack([np.eye(3)[a], np.eye(3)[b], n])
    # Any other axis: pick a start direction at right angles to it, then the third by the cross product
    helper = np.array([0.0, 0.0, 1.0]) if abs(n[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u = np.cross(helper, n)
    u /= np.linalg.norm(u)
    return np.column_stack([u, np.cross(n, u), n])


class TurnArc(VGroup):
    def __init__(self, axis=OUT, get_angle=lambda: 90 * DEG, radius=0.8, height=0.0, color=YELLOW,
                 stroke_width=4):
        """`height` lifts the arc along the axis (e.g. to sit near the tip of the arrow it turns about)."""
        self.axis = np.asarray(axis, dtype=float)
        self.get_angle = get_angle
        self.radius = radius
        self.height = height
        self.arc_color = color
        self.arc_width = stroke_width
        # Hold one arc (become() needs something with the same parts to copy onto)
        super().__init__(self._draw())
        self.add_updater(lambda m: m._redraw())

    def _draw(self) -> Arc:
        """A fresh arc for the angle get_angle() gives now."""
        angle = float(self.get_angle())
        # Too small to draw an arrowhead on: draw a tiny arc and hide it
        hidden = abs(angle) < 2 * DEG
        if hidden:
            angle = 2 * DEG
        # An arc in the flat xy plane, from angle 0 round to `angle`, with an arrowhead on its end...
        arc = Arc(start_angle=0, angle=angle, radius=self.radius,
                  stroke_color=self.arc_color, stroke_width=self.arc_width)
        # add_tip colours the arrowhead to match the arc's line
        arc.add_tip(width=0.2, length=0.2)
        # ...then carried into place: x -> start direction, y -> curl direction, z -> the axis
        basis = _basis_for(self.axis)
        arc.apply_matrix(basis)
        arc.shift(self.height * basis[:, 2])
        if hidden:
            arc.set_opacity(0)
        return arc

    def _redraw(self) -> None:
        self[0].become(self._draw())
