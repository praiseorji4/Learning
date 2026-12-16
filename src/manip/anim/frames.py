"""Frames: three coloured arrows (x red, y green, z blue) drawn from a rotation matrix R.

    A = Frame3D(name="A", faded=True)          # the reference frame, drawn faintly
    B = Frame3D(R, name="B")                   # R's columns are B's arrows written in A
    B.set_pose(R_new)                          # jump to a new orientation
    B.follow(lambda: Rz(angle.get_value()))    # keep following a matrix your code computes

ManimGL has no 3D arrow, so each arrow is a thin cylinder (Line3D) with a cone (Cone) on the end.
"""
from __future__ import annotations

import numpy as np
from manimlib import ORIGIN, RIGHT, UP, Arrow, Cone, Group, Line3D, Tex, VGroup

from manip.anim.style import ARROW_LEN, AXIS_COLORS, AXIS_LETTERS, FADED_OPACITY

# Unit arrows along x, y and z: the columns of the 3x3 identity matrix
UNIT = np.eye(3)


def _is_rotation(R: np.ndarray) -> bool:
    """True when R is a proper rotation: columns length 1, at right angles, right-handed (det = +1)."""
    return bool(np.allclose(R.T @ R, np.eye(3), atol=1e-6) and np.linalg.det(R) > 0)


class SolidArrow(Group):
    """One 3D arrow from `start` to `end`: a cylinder for the shaft and a cone for the head."""

    def __init__(self, start=ORIGIN, end=RIGHT, color=AXIS_COLORS[0], width=0.04,
                 head_length=0.25, head_radius=0.09, resolution=(16, 2), opacity=1.0):
        start = np.asarray(start, dtype=float)
        end = np.asarray(end, dtype=float)
        vec = end - start
        length = float(np.linalg.norm(vec))
        # An arrow shorter than its own head is drawn as just a (shorter) head
        head_length = min(head_length, 0.6 * length) if length > 0 else head_length
        # The direction the arrow points, length 1 (any direction will do for a zero-length arrow)
        u = vec / length if length > 1e-9 else np.array([0.0, 0.0, 1.0])
        shaft_end = start + (length - head_length) * u
        # Line3D needs two different points; give a zero-length shaft a tiny length instead
        if np.linalg.norm(shaft_end - start) < 1e-6:
            shaft_end = start + 1e-3 * u
        self.shaft = Line3D(start, shaft_end, width=width, resolution=resolution, color=color)
        # Cone(axis=u) points along u; we then slide it so its tip sits exactly on `end`
        self.head = Cone(radius=head_radius, height=head_length, axis=u, resolution=resolution, color=color)
        pts = self.head.get_points()
        tip = pts[np.argmax(pts @ u)]  # the cone point furthest along u is its tip
        self.head.shift(end - tip)
        super().__init__(self.shaft, self.head)
        self.set_opacity(opacity)


class Frame3D(Group):
    """A frame: red x, green y and blue z arrows from `origin`, with labels like x̂_B.

    R is a 3x3 matrix whose columns are the frame's x, y and z arrows (written in the scene's
    coordinates). It doesn't have to be a valid rotation: a "broken" R is drawn as it is, so you
    can see what's wrong with it.
    """

    def __init__(self, R=None, origin=ORIGIN, name="A", length=ARROW_LEN, faded=False,
                 labels=True, label_size=30, colors=AXIS_COLORS):
        self.name = name
        self.length = length
        self.opacity = FADED_OPACITY if faded else 1.0
        self.colors = colors
        # The pose the arrows are drawn in right now (start at the identity, then move to R below)
        self.R = np.eye(3)
        self.origin = np.zeros(3)
        self.arrows = Group(*(self._make_arrow(i, UNIT[:, i]) for i in range(3)))
        # One label per arrow, e.g. \hat{x}_B. The flat originals are kept so each frame we can
        # start again from them and turn them to face the camera.
        self.label_templates = []
        label_mobs = []
        if labels:
            for i in range(3):
                lab = Tex(rf"\hat{{{AXIS_LETTERS[i]}}}_{{{name}}}", font_size=label_size)
                lab.set_color(colors[i]).set_opacity(self.opacity)
                lab.move_to(ORIGIN)
                self.label_templates.append(lab.copy())
                label_mobs.append(lab)
        self.labels = VGroup(*label_mobs)
        super().__init__(self.arrows, self.labels)
        self.camera = None        # the scene's camera, once LessonScene hands it over
        self.get_R = None         # set by follow(): a function giving the matrix to follow
        self.get_origin = None
        self.set_pose(np.eye(3) if R is None else R, origin)
        # Every frame: follow the matrix (if following) and turn the labels to face the camera.
        # The updater is given the mobject it belongs to (`m`), so copies made by animations work too.
        self.add_updater(lambda m: m._update())

    # --- building blocks ---------------------------------------------------------------------------
    def _make_arrow(self, i: int, column: np.ndarray, origin=ORIGIN) -> SolidArrow:
        """Arrow i drawn along `column` (a column of R), from `origin`."""
        end = np.asarray(origin, dtype=float) + self.length * np.asarray(column, dtype=float)
        return SolidArrow(origin, end, color=self.colors[i], opacity=self.opacity)

    def attach_camera(self, camera_frame) -> None:
        """Called by LessonScene.add: remember the camera so the labels can face it."""
        self.camera = camera_frame
        self._place_labels()

    def arrow(self, i: int) -> SolidArrow:
        """Arrow i (0 = x, 1 = y, 2 = z), e.g. to flash or recolour it."""
        return self.arrows[i]

    def hide_label(self, i: int, hidden: bool = True):
        """Hide (or show) arrow i's label, e.g. B's z label when B turns about A's z and the two overlap."""
        op = 0.0 if hidden else 1.0
        self.label_templates[i].set_opacity(op)
        self.labels[i].set_opacity(op)
        return self

    # --- moving the frame --------------------------------------------------------------------------
    def set_pose(self, R, origin=None):
        """Redraw the frame with arrows along R's columns, starting at `origin` (default: stay put)."""
        R = np.asarray(R, dtype=float)
        origin = self.origin if origin is None else np.asarray(origin, dtype=float)
        if _is_rotation(R) and _is_rotation(self.R):
            # Fast path for real rotations: turn the existing arrows by (new R)·(old R)ᵀ,
            # which undoes the old orientation and applies the new one in one step.
            delta = R @ self.R.T
            self.arrows.apply_matrix(delta, about_point=self.origin)
            self.arrows.shift(origin - self.origin)
        else:
            # Not a rotation (a broken or scaled R): rebuild each arrow along its column
            for i in range(3):
                self.arrows[i].become(self._make_arrow(i, R[:, i], origin))
        self.R = R.copy()
        self.origin = origin.copy()
        self._place_labels()
        return self

    def follow(self, get_R, get_origin=None):
        """Keep the frame on the matrix that get_R() returns, every frame (e.g. driven by a slider)."""
        self.get_R = get_R
        self.get_origin = get_origin
        self._update()
        return self

    def _update(self) -> None:
        if self.get_R is not None:
            origin = None if self.get_origin is None else self.get_origin()
            self.set_pose(self.get_R(), origin)
        else:
            self._place_labels()

    def _place_labels(self) -> None:
        """Put each label just past its arrow's tip, turned to face the camera."""
        for i, lab in enumerate(self.labels):
            lab.become(self.label_templates[i])
            if self.camera is not None:
                # The camera's orientation turns screen directions (right, up, out) into scene
                # directions; applying it to a flat label makes the label face the camera.
                lab.apply_matrix(self.camera.get_orientation().as_matrix(), about_point=ORIGIN)
            tip = self.origin + 1.2 * self.length * self.R[:, i]
            lab.move_to(tip)


class Frame2D(VGroup):
    """A flat frame for planar scenes: red x and green y arrows (flat Arrows) with labels."""

    def __init__(self, angle=0.0, origin=ORIGIN, name="A", length=ARROW_LEN, faded=False, label_size=30):
        self.name = name
        self.length = length
        self.opacity = FADED_OPACITY if faded else 1.0
        self.angle = 0.0
        self.origin = np.zeros(3)
        x_arrow = Arrow(ORIGIN, length * RIGHT, buff=0, fill_color=AXIS_COLORS[0])
        y_arrow = Arrow(ORIGIN, length * UP, buff=0, fill_color=AXIS_COLORS[1])
        x_label = Tex(rf"\hat{{x}}_{{{name}}}", font_size=label_size).set_color(AXIS_COLORS[0])
        y_label = Tex(rf"\hat{{y}}_{{{name}}}", font_size=label_size).set_color(AXIS_COLORS[1])
        x_label.next_to(x_arrow.get_end(), RIGHT, buff=0.1)
        y_label.next_to(y_arrow.get_end(), UP, buff=0.1)
        super().__init__(x_arrow, y_arrow, x_label, y_label)
        self.set_opacity(self.opacity)
        self.set_pose(angle, origin)

    def set_pose(self, angle, origin=None):
        """Turn to `angle` (radians, anticlockwise from the screen's x) at `origin`."""
        origin = self.origin if origin is None else np.asarray(origin, dtype=float)
        # rotate by the difference, about the current origin, then slide to the new origin
        self.rotate(angle - self.angle, about_point=self.origin)
        self.shift(origin - self.origin)
        # keep the labels upright: undo the turn on each label about its own centre
        for lab in self.submobjects[2:]:
            lab.rotate(-(angle - self.angle))
        self.angle = float(angle)
        self.origin = origin.copy()
        return self

