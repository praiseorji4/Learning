"""LiveMatrix: an on-screen matrix whose numbers keep up with a matrix your code computes.

    M = LiveMatrix(lambda: Rz(angle.get_value()), label=r"{}^{A}_{B}R")
    self.add(M)        # top-right corner, stays put while the camera moves

Column j is coloured like frame B's arrow j (red, green, blue), because column j IS that arrow.
"""
from __future__ import annotations

import numpy as np
from manimlib import LEFT, RIGHT, UR, DecimalMatrix, SurroundingRectangle, Tex, VGroup

from manip.anim.style import AXIS_COLORS
from manip.anim.texutil import clean


class LiveMatrix(VGroup):
    def __init__(self, get_R, digits=2, label=r"{}^{A}_{B}R", color_columns=True, hud=True,
                 font_size=30, corner=UR):
        self.get_R = get_R
        self.digits = digits
        shape = np.asarray(get_R(), dtype=float).shape
        # Build it holding the widest number ("-1.00") everywhere, so the brackets leave room
        # for any value between -1 and 1. edge_to_fix=RIGHT keeps each column's right edges lined up
        # when a number gets shorter or longer.
        self.matrix = DecimalMatrix(
            np.full(shape, -1.0), num_decimal_places=digits,
            decimal_config=dict(edge_to_fix=RIGHT, font_size=font_size),
        )
        if color_columns:
            self.matrix.set_column_colors(*AXIS_COLORS[:shape[1]])
        parts = [self.matrix]
        if label:
            self.label = Tex(label + "=", font_size=font_size)
            self.label.next_to(self.matrix, LEFT)
            parts.insert(0, self.label)
        super().__init__(*parts)
        # The numbers shown right now, so we only redraw the ones that changed
        self.shown = np.full(shape, np.nan)
        if hud:
            # Drawn on the screen, not in the 3D scene: it stays in its corner when the camera moves
            self.fix_in_frame()
            self.to_corner(corner)
        self._refresh()
        self.add_updater(lambda m: m._refresh())

    def _refresh(self) -> None:
        R = np.asarray(self.get_R(), dtype=float)
        for i in range(R.shape[0]):
            for j in range(R.shape[1]):
                v = clean(R[i, j], self.digits)
                if v != self.shown[i, j]:
                    # mob_matrix[i][j] is the number in row i, column j
                    self.matrix.mob_matrix[i][j].set_value(v)
                    self.shown[i, j] = v

    def column(self, j: int):
        """Column j's three numbers, e.g. to flash them: self.play(Indicate(M.column(0)))."""
        return self.matrix.get_column(j)

    def highlight_column(self, j: int, color=None):
        """A box around column j, coloured like B's arrow j. Show it with ShowCreation(...)."""
        box = SurroundingRectangle(self.column(j), buff=0.1)
        box.set_stroke(color or AXIS_COLORS[j % 3], width=3)
        if self.matrix.is_fixed_in_frame():
            box.fix_in_frame()
        return box
