"""Lesson 1: Frames and the columns of a rotation matrix.

Run from the repository root:
    python week01/lessons/lesson_01_frames.py

Frame A (thin, dashed) never moves. Frame B (thick, solid) sits on a turntable
whose axle is A's blue arrow. Drag the slider to turn B anticlockwise, as seen
from above, and read B's arrows in A's numbers at the bottom of the window.
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider
# scipy's Rotation knows how to build rotation matrices; we use it as an answer key.
from scipy.spatial.transform import Rotation

from helpers import draw_frame, check_rotation


def turn_b(angle_deg):
    """Return B's red, green and blue arrows, in A's numbers, after turning B."""
    # np.radians converts degrees to radians, because np.cos and np.sin expect radians.
    a = np.radians(angle_deg)
    # This is the turntable motor. Lesson 2 works out where cos and sin come from.
    # For today: at 0 degrees it gives back A's arrows, and blue never changes.
    b_red = np.array([np.cos(a), np.sin(a), 0.0])
    b_green = np.array([-np.sin(a), np.cos(a), 0.0])
    b_blue = np.array([0.0, 0.0, 1.0])
    return b_red, b_green, b_blue


def as_text(v):
    """Write an arrow's three numbers like (+0.00, +1.00, +0.00)."""
    # np.round to 2 decimals hides tiny leftovers like 0.00000000000000006.
    # Adding 0.0 turns a "-0.0" into a plain "0.0".
    v = np.round(v, 2) + 0.0
    return f"({v[0]:+.2f}, {v[1]:+.2f}, {v[2]:+.2f})"


# plt.figure opens an empty window; figsize is (width, height) in inches.
fig = plt.figure(figsize=(9, 9.5))
# projection="3d" gives axes we can draw 3D arrows in.
ax = fig.add_subplot(projection="3d")
# Leave the bottom 40% of the window free for the slider and the numbers.
fig.subplots_adjust(bottom=0.4)

# Same range on every axis, and a cube-shaped box, so right angles look like right angles.
ax.set_xlim(-1.2, 1.2)
ax.set_ylim(-1.2, 1.2)
ax.set_zlim(-1.2, 1.2)
ax.set_box_aspect((1, 1, 1))
ax.set_xlabel("A's x (red)")
ax.set_ylabel("A's y (green)")
ax.set_zlabel("A's z (blue)")
# elev = how high above the floor we look from (degrees), azim = how far round.
ax.view_init(elev=30, azim=-60)

# Frame A: np.eye(3) is the 3x3 grid with 1s on the diagonal and 0s elsewhere.
# Its columns are (1,0,0), (0,1,0), (0,0,1): A's own arrows, in A's numbers.
draw_frame(ax, np.eye(3), "A", linewidth=1, linestyle="--", label_distance=1.1)

# fig.text writes text on the window itself; the position is in fractions of the window.
# family="monospace" makes every character the same width, so the numbers line up.
# va="bottom" pins the text's bottom edge there, so extra lines grow upward, not off-screen.
numbers = fig.text(0.08, 0.02, "", family="monospace", fontsize=10, va="bottom")

# A list that remembers what we drew for B, so we can remove it when the slider moves.
b_drawn = []


def update(angle_deg):
    """Redraw frame B for the slider's angle, and refresh the numbers."""
    # Remove the previous B arrows and labels from the picture.
    for thing in b_drawn:
        thing.remove()
    b_drawn.clear()

    b_red, b_green, b_blue = turn_b(angle_deg)
    # np.column_stack stands the three arrows side by side, as the 3 columns of a grid.
    # We unpack why this grid matters in step 4.
    grid = np.column_stack([b_red, b_green, b_blue])
    b_drawn.extend(draw_frame(ax, grid, "B", linewidth=3, label_distance=1.35))

    # Step 5 checks: lengths 1, right angles, determinant +1. Stops with an error if not.
    lengths, dots, det = check_rotation(grid)
    # scipy's answer key: "turn about z by angle_deg degrees", as a 3x3 grid.
    scipy_grid = Rotation.from_euler("z", angle_deg, degrees=True).as_matrix()
    # np.allclose is True when every entry of the two grids matches, up to rounding.
    assert np.allclose(grid, scipy_grid), "our grid does not match scipy's"

    numbers.set_text(
        f"B turned {angle_deg:.0f} deg anticlockwise (seen from above)\n"
        f"Numbers are (along A's red, along A's green, along A's blue)\n\n"
        f"B's red arrow:   {as_text(b_red)}\n"
        f"B's green arrow: {as_text(b_green)}\n"
        f"B's blue arrow:  {as_text(b_blue)}\n\n"
        f"lengths (red, green, blue):            {as_text(lengths)}\n"
        f"right-angle checks (r.g, g.b, b.r):    {as_text(dots)}\n"
        f"determinant: {det:+.2f}    matches scipy: yes"
    )
    # Ask matplotlib to redraw the window when it next has a moment.
    fig.canvas.draw_idle()


# fig.add_axes([left, bottom, width, height]) makes a small box to hold the slider.
slider_box = fig.add_axes([0.2, 0.33, 0.6, 0.03])
# Slider(box, label, smallest, largest, valinit=start value, valstep=step size).
angle_slider = Slider(slider_box, "turn B (deg)", 0, 360, valinit=0, valstep=5)
# on_changed: every time the slider moves, call update with the new angle.
angle_slider.on_changed(update)

# Draw B once at the start (0 degrees), then open the window.
update(0)
plt.show()
