"""Record (joint reading, measured tool position) pairs from the real SO-101 follower.

Setup (README, exercise E5):
  * Clamp the arm. Tape a printed mm grid so its origin is under the shoulder_pan axis and its
    +x axis points along the arm at pan = 0 (this is frame M in joint_map.yaml).
  * Torque is disabled after connecting: pose the arm by hand, place the tool point on a grid mark
    (or on a block of known height), read x, y, z in mm, type them in.
  * Spread >= 10 poses over the workspace: reach near/far, left/right, low/high, wrist flexed.

Usage:
  python week01/code/record_poses.py --port COM5 --id follower_arm
  python week01/code/record_poses.py --dry-run          # no arm/LeRobot needed: synthetic data

Raw readings (degrees, as LeRobot reports them) are stored, so you can fix joint_map.yaml later
and re-run validate_fk.py without re-measuring.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

from manip.poses import JOINTS, make_row, next_pose_id, open_writer, read_avg

HERE = Path(__file__).resolve().parent


def run_real(args) -> int:
    try:
        from lerobot.robots.so_follower import SO101Follower, SO101FollowerConfig
    except ImportError:
        print("LeRobot not installed. `pip install -e .[robot]` on the machine wired to the arm.", file=sys.stderr)
        return 2

    robot = SO101Follower(SO101FollowerConfig(port=args.port, id=args.id, use_degrees=True))
    robot.connect()  # runs calibration interactively if this id has none
    robot.bus.disable_torque()
    print("Torque disabled - move the arm by hand. Enter = record, 'q' = quit.\n")

    f, w = open_writer(args.out)
    pid = next_pose_id(args.out)
    try:
        while True:
            if input(f"[pose {pid}] place tool point on a mark, then Enter (q to quit): ").strip().lower() == "q":
                break
            q = read_avg(robot)
            print("  reading (deg): " + ", ".join(f"{j}={q[j]:+.1f}" for j in JOINTS))
            raw = input("  measured x y z [mm] in frame M (blank = skip): ").split()
            if len(raw) != 3:
                print("  skipped")
                continue
            note = input("  note (optional): ").strip()
            w.writerow(make_row(pid, q, [float(v) for v in raw], note))
            f.flush()
            pid += 1
    finally:
        f.close()
        robot.disconnect()
    print(f"saved -> {args.out}")
    return 0


def run_dry(args) -> int:
    """Synthetic poses: reference FK + 2 mm noise + a 3 mm grid misplacement, to exercise the pipeline."""
    from manip import so101

    rng = np.random.default_rng(args.seed)
    Q = so101.random_configs(args.n, seed=args.seed, margin=0.3)
    m_offset = np.array([0.0388353, 0.0, 0.0]) + np.array([0.003, -0.002, 0.0])  # grid placed 3 mm off
    out = args.out if args.out != DEFAULT_OUT else HERE.parent / "results" / "dryrun" / "poses.csv"
    if out.exists():
        out.unlink()
    f, w = open_writer(out)
    for i, q in enumerate(Q):
        p = so101.fk(q)[:3, 3] - m_offset + rng.normal(0, 0.002, 3)
        q_deg = {j: float(np.degrees(v)) for j, v in zip(JOINTS, q)}
        w.writerow(make_row(i, q_deg, np.round(p * 1e3, 1), "synthetic", gripper=0.0))
    f.close()
    print(f"dry run: {args.n} synthetic poses -> {out}")
    return 0


DEFAULT_OUT = HERE.parent / "results" / "raw" / "poses.csv"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", help="serial port of the follower (find with `lerobot-find-port`)")
    ap.add_argument("--id", default="follower_arm", help="LeRobot calibration id of the follower")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--dry-run", action="store_true", help="write synthetic poses; no hardware")
    ap.add_argument("--n", type=int, default=15, help="dry run: number of poses")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)
    if args.dry_run:
        return run_dry(args)
    if not args.port:
        ap.error("--port is required unless --dry-run")
    return run_real(args)


if __name__ == "__main__":
    sys.exit(main())
