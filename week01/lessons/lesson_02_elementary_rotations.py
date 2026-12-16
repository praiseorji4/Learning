"""Lesson 2: Elementary rotations Rx, Ry, Rz.

Run from the repository root:
    python week01/lessons/lesson_02_elementary_rotations.py

Three panels, one per axle: red (x), green (y), blue (z). Each panel starts out
looking straight down its axle from the axle's tip (the clock view), so a
positive angle should look anticlockwise in every panel. Drag in a panel to orbit.
Frame A is thin and dashed; frame B is thick and solid.
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider
# scipy's Rotation is our answer key, as in Lesson 1.
from scipy.spatial.transform import Rotation

from helpers import draw_frame, check_rotation, Rx, Ry, Rz


def as_text(v):
    """Write an arrow's three numbers like (+0.00, +1.00, +0.00)."""
    # Round away tiny leftovers, and turn "-0.0" into "0.0".
    v = np.round(v, 2) + 0.0
    return f"({v[0]:+.2f}, {v[1]:+.2f}, {v[2]:+.2f})"


# One entry per panel: (axle name, rotation function, axle letter, view from the axle's tip).
# view_init(elev, azim): elev = height above the floor in degrees, azim = how far round.
#   elev=0,  azim=0   -> standing out along +x, looking back at the origin
#   elev=0,  azim=90  -> standing out along +y, looking back at the origin
#   elev=90, azim=-90 -> above, looking down, with x to the right and y up the screen
PANELS = [
    ("red (x)", Rx, "x", (0, 0)),
    ("green (y)", Ry, "y", (0, 90)),
    ("blue (z)", Rz, "z", (90, -90)),
]

fig = plt.figure(figsize=(15, 7.5))
# Leave the bottom 30% of the window for the sliders and the numbers.
fig.subplots_adjust(bottom=0.3, left=0.02, right=0.98)

# Matplotlib forgets a slider that nothing refers to, and it stops responding.
# Keeping every slider in this list prevents that.
sliders = []


def make_panel(k, name, R_of, letter, view):
    """Build panel number k (0, 1 or 2): its 3D axes, its slider and its numbers."""
    # add_subplot(1, 3, k + 1) = in a grid of 1 row and 3 columns, take box number k + 1.
    ax = fig.add_subplot(1, 3, k + 1, projection="3d")
    ax.set_xlim(-1.2, 1.2)
    ax.set_ylim(-1.2, 1.2)
    ax.set_zlim(-1.2, 1.2)
    ax.set_box_aspect((1, 1, 1))
    # "ortho" removes perspective, so the clock view looks like a flat clock face.
    ax.set_proj_type("ortho")
    ax.set_xlabel("A's x (red)")
    ax.set_ylabel("A's y (green)")
    ax.set_zlabel("A's z (blue)")
    ax.view_init(elev=view[0], azim=view[1])
    ax.set_title(f"Turn B about A's {name}\nviewed from the tip of the axle")
    draw_frame(ax, np.eye(3), "A", linewidth=1, linestyle="--", label_distance=1.1)

    # The numbers for this panel go under its slider.
    # va="bottom" makes extra lines grow upward, as in Lesson 1.
    numbers = fig.text(0.04 + 0.33 * k, 0.02, "", family="monospace", fontsize=10,
                       va="bottom")
    b_drawn = []

    def update(angle_deg):
        """Redraw B in this panel for the slider's angle."""
        for thing in b_drawn:
            thing.remove()
        b_drawn.clear()

        R = R_of(angle_deg)
        b_drawn.extend(draw_frame(ax, R, "B", linewidth=3, label_distance=1.35))

        # Step 5 checks: lengths 1, right angles, determinant +1.
        check_rotation(R)
        # Answer key: scipy's "turn about this one axis by angle_deg degrees".
        key = Rotation.from_euler(letter, angle_deg, degrees=True).as_matrix()
        assert np.allclose(R, key), f"R{letter} does not match scipy"

        # R[:, 0] = every row, column 0 = B's red arrow (and so on).
        numbers.set_text(
            f"R{letter}({angle_deg:+.0f} deg)  columns = B's arrows in A's numbers\n\n"
            f"B's red:   {as_text(R[:, 0])}\n"
            f"B's green: {as_text(R[:, 1])}\n"
            f"B's blue:  {as_text(R[:, 2])}\n\n"
            f"checks passed, matches scipy"
        )
        fig.canvas.draw_idle()

    # A small box for the slider, under this panel: [left, bottom, width, height].
    slider_box = fig.add_axes([0.07 + 0.33 * k, 0.22, 0.22, 0.03])
    slider = Slider(slider_box, "angle", -180, 180, valinit=0, valstep=5)
    slider.on_changed(update)
    sliders.append(slider)
    update(0)


# enumerate gives each panel's number k (0, 1, 2) along with its entry from PANELS.
for k, (name, R_of, letter, view) in enumerate(PANELS):
    make_panel(k, name, R_of, letter, view)

plt.show()
