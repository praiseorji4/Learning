import numpy as np
import pytest

from manip import so101
from manip.urdf import axis_angle_to_matrix, rpy_to_matrix


def _rz(t):
    c, s = np.cos(t), np.sin(t)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def test_rotation_helpers():
    for rpy in [(0.1, -0.4, 2.0), (np.pi / 2, 0, np.pi)]:
        R = rpy_to_matrix(*rpy)
        assert np.allclose(R.T @ R, np.eye(3))
        assert np.linalg.det(R) == pytest.approx(1.0)
    assert np.allclose(rpy_to_matrix(0, 0, 0.7), _rz(0.7))
    assert np.allclose(axis_angle_to_matrix([0, 0, 2.0], 0.7), _rz(0.7))


def test_parser_ignores_transmission_joints():
    r = so101.robot()
    assert len(r.joints) == 7  # 6 revolute + gripper_frame_joint; transmissions skipped
    assert r.root == so101.BASE_LINK
    assert r.actuated_names(so101.BASE_LINK, so101.TOOL_LINK) == list(so101.ARM_JOINTS)


def test_zero_pose_matches_hand_sum():
    # Hand-summed from the URDF origins (pan/lift/elbow/wrist chain, arm pointing +x).
    p = so101.fk(np.zeros(5))[:3, 3]
    assert p == pytest.approx([0.39136, 0.0, 0.22647], abs=1e-4)
    wrist = so101.robot().fk_frames(np.zeros(5), so101.BASE_LINK, so101.TOOL_LINK)["wrist_flex@axis"][:3, 3]
    assert wrist == pytest.approx([0.23213, -0.01828, 0.23437], abs=1e-4)


def test_pan_rotates_about_pan_axis():
    q0 = np.zeros(5)
    p0 = so101.fk(q0)[:3, 3]
    axis_xy = np.array([0.0388353, 0.0])
    for t in (-1.0, 0.5, 1.5):
        q = q0.copy()
        q[0] = t
        p = so101.fk(q)[:3, 3]
        # URDF rpy uses 3.14159 for pi, so the axis is tilted by ~3e-6 rad: micrometre tolerance
        assert p[2] == pytest.approx(p0[2], abs=1e-5)  # height unchanged
        assert np.linalg.norm(p[:2] - axis_xy) == pytest.approx(np.linalg.norm(p0[:2] - axis_xy), abs=1e-5)
        # pan axis is -z in base_link: positive pan rotates clockwise seen from above
        v0, v = p0[:2] - axis_xy, p[:2] - axis_xy
        assert np.sign(v0[0] * v[1] - v0[1] * v[0]) == -np.sign(t)


def test_flex_joints_preserve_distance_to_their_axis():
    r = so101.robot()
    for j in ("shoulder_lift", "elbow_flex", "wrist_flex"):
        idx = so101.ARM_JOINTS.index(j)
        q = np.zeros(5)
        F0 = r.fk_frames(q, so101.BASE_LINK, so101.TOOL_LINK)
        c = F0[f"{j}@axis"][:3, 3]
        d0 = np.linalg.norm((so101.fk(q)[:3, 3] - c)[[0, 2]])
        q[idx] = 0.6
        d1 = np.linalg.norm((so101.fk(q)[:3, 3] - c)[[0, 2]])
        assert d1 == pytest.approx(d0, abs=1e-5)


def test_sequence_and_mapping_inputs_agree():
    q = so101.random_configs(1, seed=3)[0]
    r = so101.robot()
    T1 = r.fk(q, so101.BASE_LINK, so101.TOOL_LINK)
    T2 = r.fk(dict(zip(so101.ARM_JOINTS, q)), so101.BASE_LINK, so101.TOOL_LINK)
    assert np.allclose(T1, T2)
    with pytest.raises(ValueError):
        r.fk(q[:4], so101.BASE_LINK, so101.TOOL_LINK)


def test_random_configs_within_limits():
    lo, hi = so101.limits()
    Q = so101.random_configs(200, seed=0, margin=0.05)
    assert np.all(Q >= lo + 0.05) and np.all(Q <= hi - 0.05)
