"""Reusable drawing helpers for the CS223A lessons.

Every lesson imports from this file. Rx, Ry and Rz were added in Lesson 2:
each turns frame B about one of A's arrows (the axle) by an angle in degrees.
"""
import numpy as np

# Colours for a frame's x, y and z arrows, in that order: red, green, blue.
AXIS_COLOURS = ["red", "green", "blue"]
AXIS_LETTERS = ["x", "y", "z"]


def draw_arrow(ax, start, direction, colour, label=None,
               linewidth=2, linestyle="-", label_distance=1.15):
    """Draw one arrow from `start` along `direction` on the 3D axes `ax`.

    Returns a list of the things drawn, so a lesson can remove them later.
    """
    # np.asarray turns a list like [0, 1, 0] into a numpy array,
    # so we can do arithmetic on it (add, multiply by a number).
    start = np.asarray(start, dtype=float)
    direction = np.asarray(direction, dtype=float)

    # ax.quiver draws an arrow. The first 3 numbers are where it starts,
    # the next 3 are how far it goes along x, y and z.
    # arrow_length_ratio is the size of the arrow head, as a fraction of the arrow.
    arrow = ax.quiver(start[0], start[1], start[2],
                      direction[0], direction[1], direction[2],
                      color=colour, linewidth=linewidth, linestyle=linestyle,
                      arrow_length_ratio=0.12)
    drawn = [arrow]

    if label is not None:
        # Put the label a little past the arrow tip so it does not sit on the head.
        tip = start + label_distance * direction
        # ax.text writes text at a 3D point (x, y, z).
        drawn.append(ax.text(tip[0], tip[1], tip[2], label,
                             color=colour, fontsize=13))
    return drawn


def draw_frame(ax, R, name, origin=(0, 0, 0),
               linewidth=2, linestyle="-", label_distance=1.15):
    """Draw a frame's red, green and blue arrows.

    R is a 3x3 grid of numbers. Column 0 is the x arrow, column 1 the y arrow,
    column 2 the z arrow. `name` is the frame's letter, used in the labels.
    """
    drawn = []
    for i in range(3):
        # R[:, i] means "every row, column i": the three numbers of arrow i.
        direction = R[:, i]
        # Text between $...$ is drawn as maths, so this shows x with a hat and subscript.
        label = r"$\hat{" + AXIS_LETTERS[i] + "}_" + name + "$"
        drawn += draw_arrow(ax, origin, direction, AXIS_COLOURS[i], label,
                            linewidth, linestyle, label_distance)
    return drawn


def Rx(angle_deg):
    """B turned about A's red arrow (x) by angle_deg degrees. Positive = anticlockwise
    seen from red's tip. Loop rule: green moves toward blue."""
    # np.radians converts degrees to radians, because np.cos and np.sin expect radians.
    a = np.radians(angle_deg)
    c, s = np.cos(a), np.sin(a)
    # Each list is one of B's arrows in A's numbers. Red is the axle, so it never changes.
    red = [1.0, 0.0, 0.0]
    green = [0.0, c, s]
    blue = [0.0, -s, c]
    # np.column_stack stands the three arrows side by side as the columns of a 3x3 grid.
    return np.column_stack([red, green, blue])


def Ry(angle_deg):
    """B turned about A's green arrow (y). Loop rule: blue moves toward red."""
    a = np.radians(angle_deg)
    c, s = np.cos(a), np.sin(a)
    # Green is the axle. Red tips DOWN (-s along blue) as blue swings toward red.
    red = [c, 0.0, -s]
    green = [0.0, 1.0, 0.0]
    blue = [s, 0.0, c]
    return np.column_stack([red, green, blue])


def Rz(angle_deg):
    """B turned about A's blue arrow (z). Loop rule: red moves toward green."""
    a = np.radians(angle_deg)
    c, s = np.cos(a), np.sin(a)
    # Blue is the axle. This is the same turntable as Lesson 1.
    red = [c, s, 0.0]
    green = [-s, c, 0.0]
    blue = [0.0, 0.0, 1.0]
    return np.column_stack([red, green, blue])


def check_rotation(R, tolerance=1e-9):
    """Check that the 3x3 grid R is a rotation matrix. Stops with an error if not.

    Returns the lengths, the right-angle numbers and the determinant,
    so a lesson can show them on screen.
    """
    x, y, z = R[:, 0], R[:, 1], R[:, 2]
    # np.linalg.norm gives an arrow's length: the square root of (a*a + b*b + c*c).
    lengths = [np.linalg.norm(x), np.linalg.norm(y), np.linalg.norm(z)]
    # np.dot multiplies matching numbers and adds them up. The result is 0
    # exactly when two arrows are at right angles (Lesson 3 shows why).
    dots = [np.dot(x, y), np.dot(y, z), np.dot(z, x)]
    # np.linalg.det gives the determinant: +1 for a right-handed frame,
    # -1 for a mirror-image (left-handed) frame.
    det = np.linalg.det(R)

    # assert stops the program with the message if the condition is False.
    # np.isclose allows tiny rounding errors, such as 0.9999999999999999.
    # zip walks through two lists side by side, one pair at a time.
    for letter, length in zip(AXIS_LETTERS, lengths):
        assert np.isclose(length, 1.0, atol=tolerance), \
            f"{letter} arrow has length {length}, not 1"
    for pair, d in zip(["x,y", "y,z", "z,x"], dots):
        assert np.isclose(d, 0.0, atol=tolerance), \
            f"{pair} arrows are not at right angles (dot = {d})"
    assert np.isclose(det, 1.0, atol=tolerance), \
        f"determinant is {det}, not +1: the frame is a mirror image"
    return lengths, dots, det
