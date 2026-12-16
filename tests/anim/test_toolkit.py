"""The ManimGL toolkit (manip.anim). Pure parts first; then pieces built for real (no window needed)."""
import numpy as np
import pytest

from manip.anim import style
from manip.anim.camera import ROBOT_VIEW, SIDE_VIEW, TOP_VIEW, top_view
from manip.anim.texutil import clean, fmt_num, matrix_tex


def Rz(t):
    c, s = np.cos(t), np.sin(t)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


# --- pure Python ----------------------------------------------------------------------------------

def test_axis_colours_are_red_green_blue():
    assert style.AXIS_COLORS == ("#FC6255", "#83C167", "#58C4DD")
    assert style.AXIS_LETTERS == ("x", "y", "z")


def test_fmt_num_never_shows_minus_zero():
    assert fmt_num(np.cos(np.pi / 2)) == "0.00"
    assert fmt_num(-1e-17) == "0.00"
    assert fmt_num(-0.004) == "0.00"
    assert fmt_num(-0.5) == "-0.50"
    assert fmt_num(1, 0) == "1"
    assert str(clean(-0.0)) == "0.0"


def test_matrix_tex():
    assert matrix_tex(np.eye(2), 0) == r"\begin{bmatrix}1 & 0 \\ 0 & 1\end{bmatrix}"


def test_camera_views_call_reorient():
    class FakeFrame:
        def reorient(self, *angles):
            self.angles = angles
            return self

    assert top_view(FakeFrame()).angles == TOP_VIEW == (0, 0)
    assert SIDE_VIEW == (0, 90) and ROBOT_VIEW[1] > 0


def test_package_imports_without_manimlib_until_a_drawing_piece_is_used():
    import subprocess
    import sys
    code = ("import sys, manip.anim as a; a.fmt_num; a.ROBOT_VIEW; a.AXIS_COLORS; "
            "print('manimlib' in sys.modules)")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "False"


# --- built with ManimGL ---------------------------------------------------------------------------

@pytest.mark.manim
def test_solid_arrow_tip_lands_on_end(manimlib):
    from manip.anim.frames import SolidArrow
    end = np.array([0.3, -1.0, 0.8])
    a = SolidArrow(np.zeros(3), end)
    u = end / np.linalg.norm(end)
    pts = np.vstack([a.shaft.get_points(), a.head.get_points()])
    assert np.allclose(pts[np.argmax(pts @ u)], end, atol=1e-6)


def _tip(frame, i):
    """The point of arrow i furthest from the frame's origin."""
    pts = frame.arrow(i).head.get_points() - frame.origin
    return frame.origin + pts[np.argmax(np.linalg.norm(pts, axis=1))]


@pytest.mark.manim
def test_frame3d_set_pose_puts_tips_on_columns(manimlib, needs_latex):
    from manip.anim.frames import Frame3D
    f = Frame3D(name="B", length=1.5)
    R = Rz(np.pi / 2)
    f.set_pose(R, origin=[1.0, 2.0, 0.0])
    for i in range(3):
        assert np.allclose(_tip(f, i), np.array([1.0, 2.0, 0.0]) + 1.5 * R[:, i], atol=1e-6)


@pytest.mark.manim
def test_frame3d_draws_a_broken_matrix_as_given(manimlib):
    from manip.anim.frames import Frame3D
    f = Frame3D(labels=False)
    R = np.diag([1.0, 1.0, -1.0])  # z flipped: not a rotation
    f.set_pose(R)
    assert np.allclose(_tip(f, 2), 1.5 * R[:, 2], atol=1e-6)


@pytest.mark.manim
def test_frame3d_follow(manimlib):
    from manimlib import ValueTracker
    from manip.anim.frames import Frame3D
    angle = ValueTracker(0.0)
    f = Frame3D(labels=False).follow(lambda: Rz(angle.get_value()))
    angle.set_value(np.pi / 2)
    f.update(0)
    assert np.allclose(f.R, Rz(np.pi / 2))
    assert np.allclose(_tip(f, 0), 1.5 * np.array([0, 1.0, 0]), atol=1e-6)


@pytest.mark.manim
def test_live_matrix_shows_the_matrix(manimlib, needs_latex):
    from manimlib import ValueTracker
    from manip.anim.matrix import LiveMatrix
    angle = ValueTracker(0.0)
    M = LiveMatrix(lambda: Rz(angle.get_value()))
    angle.set_value(np.pi / 2)
    M.update(0)
    shown = np.array([[M.matrix.mob_matrix[i][j].get_value() for j in range(3)] for i in range(3)])
    assert np.allclose(shown, np.round(Rz(np.pi / 2), 2))
    assert M.matrix.mob_matrix[0][0].get_value() == 0.0  # cos 90° shown as 0, not -0


@pytest.mark.manim
def test_planar_arm_follows_points(manimlib):
    from manip.anim.chain import PlanarArm
    pts = [[0, 0], [1, 0], [1, 1]]
    arm = PlanarArm(lambda: pts)
    pts[2] = [2, 1]
    arm.update(0)
    links, joints, tool = arm.submobjects
    assert np.allclose(tool.get_center(), [2, 1, 0])
    assert np.allclose(links[1].get_end(), [2, 1, 0])


@pytest.mark.manim
def test_transform_chain_places_frames(manimlib):
    from manip.anim.chain import TransformChain
    T = np.eye(4)
    T[:3, :3] = Rz(np.pi / 2)
    T[:3, 3] = [1, 2, 3]
    chain = TransformChain(lambda: [np.eye(4), T])
    assert np.allclose(chain.submobjects[1].origin, [1, 2, 3])
    assert np.allclose(chain.submobjects[1].R, T[:3, :3])


@pytest.mark.manim
def test_turn_arc_hides_tiny_angles(manimlib):
    from manimlib import OUT, ValueTracker
    from manip.anim.arcs import TurnArc, _basis_for
    angle = ValueTracker(0.0)
    arc = TurnArc(OUT, angle.get_value)
    assert arc[0].get_stroke_opacity() == 0
    angle.set_value(np.pi / 2)
    arc.update(0)
    assert arc[0].get_stroke_opacity() > 0
    # the x -> y -> z -> x loop: about x the arc goes y -> z, about y it goes z -> x
    assert np.allclose(_basis_for(np.array([1.0, 0, 0])), np.column_stack([[0, 1, 0], [0, 0, 1], [1, 0, 0]]))
    assert np.linalg.det(_basis_for(np.array([1.0, 1.0, 0]))) == pytest.approx(1.0)


# --- captions (section videos) ---------------------------------------------------------------------------
def test_reading_time_grows_with_words_and_counts_maths_as_one_word():
    from manip.anim.texutil import reading_time
    short = reading_time("Here is one point.")
    long = reading_time("Every entry is a shadow like this: one of A's arrows dotted with one of B's.")
    assert short >= 1.6 and long > short
    # a formula reads as one "word", however long its source is
    assert reading_time(r"Then $^A P = {}^A_B R \, {}^B P + {}^A P_{BORG}$ holds.") < reading_time(
        "Then a b c d e f g h i j k l holds.")


def test_videos_math_matches_craig():
    import importlib.util
    from pathlib import Path
    p = Path(__file__).resolve().parents[2] / "videos" / "craig" / "craig_math.py"
    spec = importlib.util.spec_from_file_location("craig_math", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)  # runs its own checks on import
    R = m.zyx_euler(0.3, -0.4, 1.1)
    assert m.is_rotation(R)
    assert np.allclose(R, m.xyz_fixed(1.1, -0.4, 0.3))  # Craig: Z-Y-X Euler = X-Y-Z fixed, angles reversed
    assert np.allclose(m.T_inv(m.T(R, [1, 2, 3])) @ m.T(R, [1, 2, 3]), np.eye(4))
