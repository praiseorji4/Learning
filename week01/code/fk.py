"""Week 1 - SO-101 forward kinematics from YOUR modified-DH table.

Fill in, in this order (paper first - see ../notes/):
  1. DH_TABLE       - 5 rows (alpha_{i-1}, a_{i-1}, d_i, theta_offset_i) for the 5 arm joints
  2. T_BASE_DH0     - fixed 4x4 transform: URDF base_link -> your DH frame {0}
  3. T_DH5_TOOL     - fixed 4x4 transform: your DH frame {5} -> URDF gripper_frame_link
  4. fk_frames / fk - chain them

Joint order and sign: q = [shoulder_pan, shoulder_lift, elbow_flex, wrist_flex, wrist_roll] in rad,
with the URDF's sign convention (positive q = right-hand rotation about the URDF joint axis).
Choose each DH z_i along the URDF axis direction so that theta_i = q_i + theta_offset_i.

Source of numbers: references/urdf/so101_new_calib.urdf (<joint> origins only; ignore
<inertial>/<visual>). Keep numbers exact: compute offsets/lengths with np.hypot / np.arctan2 from
the raw URDF values rather than typing rounded decimals - the tests allow 0.1 mm / 1 mrad.

Things the tests will catch if you miss them:
  * the three flex axes are parallel, but each link has an offset - lengths are NOT the URDF x values
  * the wrist-roll axis does not lie exactly in the plane of the flex-axis origins (sub-mm offset)
  * the wrist_roll joint origin has a small extra rotation (rpy pitch 0.0487 rad) - decide where it goes
  * gripper_frame_link is not on the wrist-roll axis

Run:  pytest week01/code/test_w01_fk.py -q
"""
from __future__ import annotations

import numpy as np

from transforms import dh_modified  # noqa: F401  (you will use it)

# (alpha_{i-1} [rad], a_{i-1} [m], d_i [m], theta_offset_i [rad]) for i = 1..5
DH_TABLE: list[tuple[float, float, float, float]] = [
    # TODO(week01): fill from notes/02_dh_table.md
]

# base_link -> DH frame {0}. Craig convention: {0} coincides with {1} when q1 = 0.
T_BASE_DH0: np.ndarray | None = None  # TODO(week01)

# DH frame {5} -> gripper_frame_link (the URDF tool frame between the jaws).
T_DH5_TOOL: np.ndarray | None = None  # TODO(week01)


def fk_frames(q) -> list[np.ndarray]:
    """Poses in base_link of DH frames {0}, {1}, ..., {5} (6 matrices) for joint vector q (5,)."""
    raise NotImplementedError("TODO(week01): fk_frames")


def fk(q) -> np.ndarray:
    """4x4 pose of gripper_frame_link in base_link."""
    raise NotImplementedError("TODO(week01): fk")
