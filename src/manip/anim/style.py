"""Colours and sizes shared by every toolkit piece. Plain Python: no manimlib here."""

# A frame's x, y and z arrows are red, green and blue, in that order (same as the matplotlib lessons).
# These are ManimGL's own RED, GREEN and BLUE, written as hex so tests can read them without manimlib.
AXIS_COLORS = ("#FC6255", "#83C167", "#58C4DD")
AXIS_LETTERS = ("x", "y", "z")

# How long a frame's arrows are, in scene units (the screen is 8 units tall at the start).
ARROW_LEN = 1.5

# Opacity for a "reference" frame drawn faintly behind the one that moves.
FADED_OPACITY = 0.35
