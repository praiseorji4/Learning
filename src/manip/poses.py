"""Pose-recording CSV schema shared by week01/code/record_poses.py and the Studio pose recorder.

One row per recorded pose: raw LeRobot joint readings in degrees (use_degrees=True) and the tool
position you measured in frame M, in mm. Raw readings are stored so joint_map.yaml can be fixed
later without re-measuring.
"""
from __future__ import annotations

import csv
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

JOINTS = ("shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll")
FIELDS = ["ts", "pose_id", *[f"{j}_deg" for j in JOINTS], "gripper", "x_mm", "y_mm", "z_mm", "note"]


def open_writer(path: Path):
    """Append-mode CSV writer; writes the header if the file is new. Returns (file, writer)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists() or path.stat().st_size == 0
    f = path.open("a", newline="", encoding="utf-8")
    w = csv.DictWriter(f, fieldnames=FIELDS)
    if new:
        w.writeheader()
    return f, w


def next_pose_id(path: Path) -> int:
    if not path.exists():
        return 0
    with path.open(newline="", encoding="utf-8") as f:
        ids = [int(r["pose_id"]) for r in csv.DictReader(f)]
    return max(ids) + 1 if ids else 0


def read_avg(robot, n: int = 5, dt: float = 0.02) -> dict[str, float]:
    """Average n observations of `<joint>.pos` to suppress encoder jitter."""
    acc: dict[str, list[float]] = {}
    for _ in range(n):
        obs = robot.get_observation()
        for k, v in obs.items():
            if k.endswith(".pos"):
                acc.setdefault(k[:-4], []).append(float(v))
        time.sleep(dt)
    return {k: float(np.mean(v)) for k, v in acc.items()}


def make_row(pose_id: int, q_deg: dict[str, float], xyz_mm, note: str = "", gripper: float | None = None) -> dict:
    return {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "pose_id": pose_id,
        **{f"{j}_deg": round(float(q_deg[j]), 3) for j in JOINTS},
        "gripper": round(float(gripper if gripper is not None else q_deg.get("gripper", float("nan"))), 2),
        "x_mm": float(xyz_mm[0]),
        "y_mm": float(xyz_mm[1]),
        "z_mm": float(xyz_mm[2]),
        "note": note,
    }


def append_pose(path: Path, q_deg: dict[str, float], xyz_mm, note: str = "") -> dict:
    row = make_row(next_pose_id(path), q_deg, xyz_mm, note)
    f, w = open_writer(path)
    try:
        w.writerow(row)
    finally:
        f.close()
    return row


def load_poses(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
