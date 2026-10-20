"""Week 1 - spatial transforms. YOU implement every function below.

Conventions (match CS223A / Craig):
  * Rotation matrices are 3x3 numpy arrays; homogeneous transforms are 4x4.
  * ^A T_B maps coordinates in frame B to frame A:  p_A = T @ [p_B, 1].
  * rpy_to_R follows the URDF convention: fixed-axis X-Y-Z, i.e. R = Rz(yaw) @ Ry(pitch) @ Rx(roll).
  * dh_modified uses Craig's *modified* DH (the one in CS223A handouts):
        ^{i-1}T_i = Rx(alpha_{i-1}) . Dx(a_{i-1}) . Rz(theta_i) . Dz(d_i)

Run the tests:  pytest week01/code/test_w01_transforms.py -q
Do not use manip.urdf helpers here - this file is your own derivation in code.
"""
from __future__ import annotations

import numpy as np


def rotx(t: float) -> np.ndarray:
    """Rotation by angle t (rad) about x."""
    raise NotImplementedError("TODO(week01): rotx")


def roty(t: float) -> np.ndarray:
    """Rotation by angle t (rad) about y."""
    raise NotImplementedError("TODO(week01): roty")


def rotz(t: float) -> np.ndarray:
    """Rotation by angle t (rad) about z."""
    raise NotImplementedError("TODO(week01): rotz")


def rpy_to_R(roll: float, pitch: float, yaw: float) -> np.ndarray:
    """URDF <origin rpy="roll pitch yaw"> -> rotation matrix (fixed X, then fixed Y, then fixed Z)."""
    raise NotImplementedError("TODO(week01): rpy_to_R")


def homog(R: np.ndarray, p) -> np.ndarray:
    """Build the 4x4 transform [[R, p], [0 0 0 1]]."""
    raise NotImplementedError("TODO(week01): homog")


def inv_homog(T: np.ndarray) -> np.ndarray:
    """Inverse of a rigid transform using R^T and -R^T p (no np.linalg.inv)."""
    raise NotImplementedError("TODO(week01): inv_homog")


def dh_modified(alpha: float, a: float, d: float, theta: float) -> np.ndarray:
    """Craig modified-DH link transform ^{i-1}T_i.

    Write the closed-form 4x4 matrix (derive it on paper first: notes/03_fk_derivation.md),
    do not just multiply four matrices - the test compares against that product.
    """
    raise NotImplementedError("TODO(week01): dh_modified")
