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
import csv
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
JOINTS = ("shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll")
FIELDS = ["ts", "pose_id", *[f"{j}_deg" for j in JOINTS], "gripper", "x_mm", "y_mm", "z_mm", "note"]


def _writer(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists() or path.stat().st_size == 0
    f = path.open("a", newline="", encoding="utf-8")
    w = csv.DictWriter(f, fieldnames=FIELDS)
    if new:
        w.writeheader()
    return f, w


def _next_id(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open(newline="", encoding="utf-8") as f:
        ids = [int(r["pose_id"]) for r in csv.DictReader(f)]
    return max(ids) + 1 if ids else 0


def _read_avg(robot, n: int = 5) -> dict[str, float]:
    """Average n reads to suppress encoder jitter."""
    acc: dict[str, list[float]] = {}
    for _ in range(n):
        obs = robot.get_observation()
        for k, v in obs.items():
            if k.endswith(".pos"):
                acc.setdefault(k[:-4], []).append(float(v))
        time.sleep(0.02)
    return {k: float(np.mean(v)) for k, v in acc.items()}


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

    f, w = _writer(args.out)
    pid = _next_id(args.out)
    try:
        while True:
            if input(f"[pose {pid}] place tool point on a mark, then Enter (q to quit): ").strip().lower() == "q":
                break
            q = _read_avg(robot)
            print("  reading (deg): " + ", ".join(f"{j}={q[j]:+.1f}" for j in JOINTS))
            raw = input("  measured x y z [mm] in frame M (blank = skip): ").split()
            if len(raw) != 3:
                print("  skipped")
                continue
            note = input("  note (optional): ").strip()
            w.writerow({
                "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "pose_id": pid,
                **{f"{j}_deg": round(q[j], 3) for j in JOINTS},
                "gripper": round(q.get("gripper", float("nan")), 2),
                "x_mm": float(raw[0]), "y_mm": float(raw[1]), "z_mm": float(raw[2]),
                "note": note,
            })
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
    f, w = _writer(out)
    for i, q in enumerate(Q):
        p = so101.fk(q)[:3, 3] - m_offset + rng.normal(0, 0.002, 3)
        w.writerow({
            "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "pose_id": i,
            **{f"{j}_deg": round(float(np.degrees(v)), 3) for j, v in zip(JOINTS, q)},
            "gripper": 0.0,
            "x_mm": round(p[0] * 1e3, 1), "y_mm": round(p[1] * 1e3, 1), "z_mm": round(p[2] * 1e3, 1),
            "note": "synthetic",
        })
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
