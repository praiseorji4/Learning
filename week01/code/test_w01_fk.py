"""Your DH forward kinematics vs the URDF reference (manip.so101.fk) and your hand computations."""
import numpy as np
import pytest

from fk import DH_TABLE, T_BASE_DH0, T_DH5_TOOL, fk, fk_frames
from manip import so101

POS_TOL = 1e-4  # 0.1 mm
ROT_TOL = 1e-3  # 1 mrad

# TODO(week01): add >= 3 configurations you computed BY HAND (notes/03_fk_derivation.md):
# (q [rad] for the 5 arm joints, tool position [m] in base_link from your paper derivation).
# Pick ones that exercise different joints, e.g. pan only, lift+elbow folding, wrist flex 90 deg.
HAND_CASES: list[tuple[list[float], list[float]]] = [
]
HAND_TOL = 1e-3  # 1 mm - hand arithmetic


def _rot_err(Ra, Rb):
    c = (np.trace(Ra.T @ Rb) - 1) / 2
    return float(np.arccos(np.clip(c, -1, 1)))


def _check(q):
    A, B = fk(q), so101.fk(q)
    perr = np.linalg.norm(A[:3, 3] - B[:3, 3])
    rerr = _rot_err(A[:3, :3], B[:3, :3])
    assert perr < POS_TOL, f"q={np.round(q, 3)}: position error {perr * 1e3:.3f} mm"
    assert rerr < ROT_TOL, f"q={np.round(q, 3)}: rotation error {rerr * 1e3:.3f} mrad"


def test_table_and_fixed_transforms_filled():
    assert len(DH_TABLE) == 5, f"DH_TABLE has {len(DH_TABLE)} rows; it needs 5 (fill it from notes/02_dh_table.md)"
    assert all(len(r) == 4 for r in DH_TABLE), "each DH_TABLE row is (alpha, a, d, theta_offset)"
    for name, T in (("T_BASE_DH0", T_BASE_DH0), ("T_DH5_TOOL", T_DH5_TOOL)):
        assert T is not None, f"{name} is still None (TODO)"
        assert np.shape(T) == (4, 4), f"{name} must be a 4x4 matrix"
        R = np.asarray(T)[:3, :3]
        assert np.allclose(R.T @ R, np.eye(3), atol=1e-5), "fixed transforms must be rigid"


def test_zero_configuration():
    _check(np.zeros(5))


@pytest.mark.parametrize("joint", range(5))
@pytest.mark.parametrize("frac", [-0.8, 0.8])
def test_single_joint_motion(joint, frac):
    lo, hi = so101.limits()
    q = np.zeros(5)
    q[joint] = frac * (hi[joint] if frac > 0 else -lo[joint])
    _check(q)


def test_random_configurations():
    for q in so101.random_configs(50, seed=42):
        _check(q)


def test_frames_consistent_with_fk():
    q = so101.random_configs(1, seed=7)[0]
    F = fk_frames(q)
    assert len(F) == 6
    assert np.allclose(F[-1] @ np.asarray(T_DH5_TOOL), fk(q))
    # Each DH z_i must be the corresponding URDF joint axis (needed for the Week 2 Jacobian).
    ref = so101.robot().fk_frames(q, so101.BASE_LINK, so101.TOOL_LINK)
    for i, name in enumerate(so101.ARM_JOINTS, start=1):
        z_urdf = ref[f"{name}@axis"][:3, :3] @ so101.robot().joints[name].axis
        assert np.allclose(F[i][:3, 2], z_urdf, atol=1e-4), f"z_{i} is not along the {name} axis"


def test_hand_computed_cases():
    if len(HAND_CASES) < 3:
        pytest.fail("Add >= 3 hand-computed (q, position) cases to HAND_CASES - paper first.")
    for q, p in HAND_CASES:
        assert np.linalg.norm(fk(q)[:3, 3] - np.asarray(p)) < HAND_TOL, f"hand case q={q}"
