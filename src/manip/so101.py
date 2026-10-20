"""SO-101 constants and reference kinematics, backed by the pinned official URDF.

URDF: TheRobotStudio/SO-ARM100 @ a758567c, Simulation/SO101/so101_new_calib.urdf
(copied to references/urdf/). Override the path with the MANIP_SO101_URDF env var.
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import numpy as np

from manip.urdf import Robot, load_urdf

REPO_ROOT = Path(__file__).resolve().parents[2]
URDF_PATH = Path(os.environ.get("MANIP_SO101_URDF", REPO_ROOT / "references" / "urdf" / "so101_new_calib.urdf"))

BASE_LINK = "base_link"
TOOL_LINK = "gripper_frame_link"  # fixed frame between the jaws, ~10 cm beyond the wrist-roll axis
ARM_JOINTS = ("shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll")
GRIPPER_JOINT = "gripper"
# Names used by LeRobot observations/actions: f"{joint}.pos"
LEROBOT_KEYS = tuple(f"{j}.pos" for j in (*ARM_JOINTS, GRIPPER_JOINT))


@lru_cache(maxsize=1)
def robot() -> Robot:
    return load_urdf(URDF_PATH)


def limits() -> tuple[np.ndarray, np.ndarray]:
    """(lower, upper) joint limits in rad for ARM_JOINTS."""
    r = robot()
    lo = np.array([r.joints[n].lower for n in ARM_JOINTS])
    hi = np.array([r.joints[n].upper for n in ARM_JOINTS])
    return lo, hi


def fk(q: np.ndarray, tip: str = TOOL_LINK) -> np.ndarray:
    """Reference FK: 4x4 pose of `tip` in base_link for the 5 arm joints (rad)."""
    return robot().fk(np.asarray(q, dtype=float), BASE_LINK, tip)


def random_configs(n: int, seed: int = 0, margin: float = 0.0) -> np.ndarray:
    """n x 5 joint configurations sampled uniformly inside the limits (shrunk by `margin` rad)."""
    lo, hi = limits()
    rng = np.random.default_rng(seed)
    return rng.uniform(lo + margin, hi - margin, size=(n, len(ARM_JOINTS)))
