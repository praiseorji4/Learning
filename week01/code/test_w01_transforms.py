"""Tests for transforms.py. Hand-computed values first, then properties."""
import numpy as np
import pytest

from transforms import dh_modified, homog, inv_homog, rotx, roty, rotz, rpy_to_R

ANGLES = [0.0, 0.3, -1.2, np.pi / 2, np.pi, 2.5]


def _is_rotation(R):
    return R.shape == (3, 3) and np.allclose(R.T @ R, np.eye(3)) and np.isclose(np.linalg.det(R), 1.0)


def _trans(x, y, z):
    T = np.eye(4)
    T[:3, 3] = [x, y, z]
    return T


# --- hand-computed -----------------------------------------------------------
def test_quarter_turns_map_axes():
    ex, ey, ez = np.eye(3)
    assert np.allclose(rotz(np.pi / 2) @ ex, ey)
    assert np.allclose(rotx(np.pi / 2) @ ey, ez)
    assert np.allclose(roty(np.pi / 2) @ ez, ex)


def test_rotz_numeric():
    c, s = np.cos(0.3), np.sin(0.3)
    assert np.allclose(rotz(0.3), [[c, -s, 0], [s, c, 0], [0, 0, 1]])


def test_rpy_known_matrix():
    # rpy = (pi/2, 0, pi/2): roll x->x, y->z, then yaw by 90deg. Column j = image of axis j.
    R = rpy_to_R(np.pi / 2, 0.0, np.pi / 2)
    assert np.allclose(R, [[0, 0, 1], [1, 0, 0], [0, 1, 0]])


def test_dh_numeric():
    T = dh_modified(alpha=np.pi / 2, a=0.1, d=0.2, theta=0.0)
    assert np.allclose(T[:3, :3], rotx(np.pi / 2))
    assert np.allclose(T[:3, 3], [0.1, -0.2, 0.0])


# --- properties --------------------------------------------------------------
@pytest.mark.parametrize("t", ANGLES)
def test_elementary_rotations_are_rotations(t):
    for f in (rotx, roty, rotz):
        assert _is_rotation(f(t))
        assert np.allclose(f(t) @ f(-t), np.eye(3))


@pytest.mark.parametrize("rpy", [(0.1, -0.4, 2.0), (np.pi, 0.0486795, np.pi), (-1.5708, -1.5708, 0.0)])
def test_rpy_is_fixed_axis_xyz(rpy):
    r, p, y = rpy
    R = rpy_to_R(r, p, y)
    assert _is_rotation(R)
    assert np.allclose(R, rotz(y) @ roty(p) @ rotx(r))


def test_homog_and_inverse_roundtrip():
    rng = np.random.default_rng(0)
    for _ in range(20):
        R = rpy_to_R(*rng.uniform(-np.pi, np.pi, 3))
        p = rng.normal(size=3)
        T = homog(R, p)
        assert T.shape == (4, 4) and np.allclose(T[3], [0, 0, 0, 1])
        assert np.allclose(inv_homog(T) @ T, np.eye(4))
        assert np.allclose(T @ inv_homog(T), np.eye(4))


@pytest.mark.parametrize("alpha,a,d,theta", [(0, 0, 0, 0), (np.pi / 2, 0.03, 0.0, -1.3), (-1.5708, 0.0, -0.00018, 0.7), (0.4, 0.116, 0.05, 2.9)])
def test_dh_equals_product(alpha, a, d, theta):
    expected = homog(rotx(alpha), [0, 0, 0]) @ _trans(a, 0, 0) @ homog(rotz(theta), [0, 0, 0]) @ _trans(0, 0, d)
    assert np.allclose(dh_modified(alpha, a, d, theta), expected)
