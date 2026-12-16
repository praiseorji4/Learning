"""Named camera views. Plain Python: no manimlib here (it only calls methods on the scene's camera).

ManimGL describes where the camera looks from with two angles, in degrees:
  theta: how far the camera has swung around the vertical z axis;
  phi:   how far it has tipped down from looking straight down. 0 = looking straight down at the
         floor (x right, y up on screen), 90 = looking level, along the floor.

Use them on the scene's camera, `self.frame`:
    robot_view(self.frame)                              # jump there
    self.play(self.frame.animate.reorient(*TOP_VIEW))   # glide there
"""
from __future__ import annotations

# (theta, phi) pairs
ROBOT_VIEW = (-35, 70)  # a bit to the side and above, z pointing up: how you'd look at the arm on a table
TOP_VIEW = (0, 0)       # straight down from above z: x to the right, y up the screen (anticlockwise = x -> y)
SIDE_VIEW = (0, 90)     # level, looking along +y: x to the right, z up


def robot_view(frame):
    """Point the camera from a little to the side and above, z up."""
    return frame.reorient(*ROBOT_VIEW)


def top_view(frame):
    """Look straight down from above: x to the right, y up the screen."""
    return frame.reorient(*TOP_VIEW)


def side_view(frame):
    """Look level along +y: x to the right, z up."""
    return frame.reorient(*SIDE_VIEW)
