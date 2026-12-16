"""The maths behind the Craig section videos, in plain numpy (never imports manimlib: STYLE.md rule 3).

Notation follows Craig: R_AB below is ᴬᵦR (frame B described in frame A); T_AB is ᴬᵦT.
"""
from __future__ import annotations

import numpy as np


def Rx(t: float) -> np.ndarray:
    """Rotation by t radians about x (right-hand rule: y turns towards z)."""
    c, s = np.cos(t), np.sin(t)
    return np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]])


def Ry(t: float) -> np.ndarray:
    """Rotation by t radians about y (z turns towards x)."""
    c, s = np.cos(t), np.sin(t)
    return np.array([[c, 0, s], [0, 1.0, 0], [-s, 0, c]])


def Rz(t: float) -> np.ndarray:
    """Rotation by t radians about z (x turns towards y)."""
    c, s = np.cos(t), np.sin(t)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def R_axis(k, t: float) -> np.ndarray:
    """Rotation by t radians about the unit axis k (Craig eq. 2.80, Rodrigues' formula)."""
    k = np.asarray(k, dtype=float)
    k = k / np.linalg.norm(k)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def T(R=None, p=(0, 0, 0)) -> np.ndarray:
    """The 4x4 homogeneous transform with rotation R and translation p (Craig eq. 2.19)."""
    out = np.eye(4)
    out[:3, :3] = np.eye(3) if R is None else R
    out[:3, 3] = p
    return out


def T_inv(T_ab: np.ndarray) -> np.ndarray:
    """ᴮₐT from ᴬᵦT: rotation transposed, origin -Rᵀp (Craig eq. 2.45), not the plain transpose."""
    R, p = T_ab[:3, :3], T_ab[:3, 3]
    return T(R.T, -R.T @ p)


def apply(T_ab: np.ndarray, p_b) -> np.ndarray:
    """ᴬP = ᴬᵦT ᴮP for a 3-vector point."""
    return (T_ab @ np.append(np.asarray(p_b, dtype=float), 1.0))[:3]


def xyz_fixed(gamma: float, beta: float, alpha: float) -> np.ndarray:
    """X-Y-Z fixed angles: turn gamma about A's x, then beta about A's y, then alpha about A's z (Craig eq. 2.64)."""
    return Rz(alpha) @ Ry(beta) @ Rx(gamma)


def zyx_euler(alpha: float, beta: float, gamma: float) -> np.ndarray:
    """Z-Y-X Euler angles: alpha about z, then beta about the NEW y, then gamma about the newest x (eq. 2.71)."""
    return Rz(alpha) @ Ry(beta) @ Rx(gamma)


def is_rotation(R: np.ndarray) -> bool:
    return bool(np.allclose(R.T @ R, np.eye(3), atol=1e-9) and np.isclose(np.linalg.det(R), 1.0))


def euler_parameters(R: np.ndarray) -> np.ndarray:
    """(ε1, ε2, ε3, ε4) of a rotation matrix (Craig eq. 2.92); ε4 = cos(θ/2) >= 0 here."""
    e4 = 0.5 * np.sqrt(max(0.0, 1 + np.trace(R)))
    if e4 < 1e-6:
        raise ValueError("θ = 180°: use the largest-component formula")
    return np.array([(R[2, 1] - R[1, 2]) / (4 * e4), (R[0, 2] - R[2, 0]) / (4 * e4), (R[1, 0] - R[0, 1]) / (4 * e4), e4])


def check() -> None:
    """The facts the videos show, checked once at import (a wrong formula stops the render)."""
    q = np.pi / 2
    assert np.allclose(Rz(q) @ [1, 0, 0], [0, 1, 0])   # about z: x -> y
    assert np.allclose(Rx(q) @ [0, 1, 0], [0, 0, 1])   # about x: y -> z
    assert np.allclose(Ry(q) @ [0, 0, 1], [1, 0, 0])   # about y: z -> x
    assert np.allclose(np.cross([1, 0, 0], [0, 1, 0]), [0, 0, 1])
    for R in (Rx(0.3), Ry(-1.1), Rz(2.0), R_axis([1, 2, 3], 0.7)):
        assert is_rotation(R)
    assert np.allclose(R_axis([0, 0, 1], 0.4), Rz(0.4))
    # fixed X-Y-Z by (g, b, a) equals Euler Z-Y-X by (a, b, g)
    g, b, a = 0.3, -0.5, 1.2
    assert np.allclose(xyz_fixed(g, b, a), zyx_euler(a, b, g))
    # order matters: x then z is not z then x
    assert not np.allclose(Rz(q) @ Rx(q), Rx(q) @ Rz(q))
    Tab = T(Rz(q), [2, 0, 0])
    assert np.allclose(T_inv(Tab) @ Tab, np.eye(4))
    assert not np.allclose(Tab.T @ Tab, np.eye(4))
    assert np.allclose(apply(Tab, [1, 0, 0]), [2, 1, 0])
    e = euler_parameters(R_axis([0, 0, 1], q))
    assert np.allclose(e, [0, 0, np.sin(q / 2), np.cos(q / 2)])


check()
