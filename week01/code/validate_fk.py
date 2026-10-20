"""Week 1 artifact: FK prediction vs measured tool position on the real SO-101.

    python week01/code/validate_fk.py                      # your fk.py, results/raw/poses.csv
    python week01/code/validate_fk.py --fit-frame          # also fit grid placement (x, y, z, yaw)
    python week01/code/validate_fk.py --dry-run --use-reference   # pipeline check on synthetic data

Writes to week01/results/ (or results/dryrun/):
  fk_validation.csv   per pose: q [rad], predicted / measured / error [mm]
  fk_error.png        per-pose error + top view of predicted vs measured
  summary.md          n, mean / median / RMS / max error, mean error vector (bias)

Reading the result: a large *mean error vector* with small scatter means the grid (frame M) is
misplaced, not that FK is wrong - --fit-frame separates the two. Large scatter that grows with reach
points to joint offsets/signs (joint_map.yaml) or link lengths.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"
JOINTS = ("shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll")


def _rel(p: Path) -> str:
    try:
        return p.resolve().relative_to(HERE.parents[1]).as_posix()
    except ValueError:
        return p.as_posix()


def load_poses(path: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    with path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise SystemExit(f"no poses in {path}")
    ids = np.array([int(r["pose_id"]) for r in rows])
    deg = np.array([[float(r[f"{j}_deg"]) for j in JOINTS] for r in rows])
    meas = np.array([[float(r["x_mm"]), float(r["y_mm"]), float(r["z_mm"])] for r in rows]) / 1e3
    return ids, deg, meas


def to_urdf(deg: np.ndarray, jmap: dict) -> np.ndarray:
    sign = np.array([jmap["joints"][j]["sign"] for j in JOINTS], dtype=float)
    off = np.radians([jmap["joints"][j]["offset_deg"] for j in JOINTS])
    return sign * np.radians(deg) + off


def _rz(t: float) -> np.ndarray:
    c, s = np.cos(t), np.sin(t)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def predict_in_M(Q: np.ndarray, fk, tool_point: np.ndarray, m_xyz: np.ndarray, m_yaw: float) -> np.ndarray:
    """Tool point predicted by FK, expressed in measurement frame M."""
    out = []
    R_M = _rz(m_yaw)
    for q in Q:
        T = fk(q)
        p_base = T[:3, :3] @ tool_point + T[:3, 3]
        out.append(R_M.T @ (p_base - m_xyz))
    return np.array(out)


def fit_frame(Q, fk, tool_point, m_xyz, m_yaw, meas):
    from scipy.optimize import least_squares

    def resid(x):
        return (predict_in_M(Q, fk, tool_point, m_xyz + x[:3], m_yaw + x[3]) - meas).ravel()

    sol = least_squares(resid, np.zeros(4))
    return sol.x


def stats_mm(err: np.ndarray) -> dict:
    n = np.linalg.norm(err, axis=1) * 1e3
    return {
        "n": len(n),
        "mean": n.mean(),
        "median": float(np.median(n)),
        "rms": float(np.sqrt((n**2).mean())),
        "max": n.max(),
        "bias": err.mean(0) * 1e3,
    }


def plot(path: Path, ids, pred, meas, err, err_fit=None):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.2))
    x = np.arange(len(ids))
    e = np.linalg.norm(err, axis=1) * 1e3
    w = 0.4 if err_fit is not None else 0.7
    a1.bar(x - (w / 2 if err_fit is not None else 0), e, w, label="as measured", color="#4C72B0")
    if err_fit is not None:
        a1.bar(x + w / 2, np.linalg.norm(err_fit, axis=1) * 1e3, w, label="after frame fit", color="#DD8452")
    a1.axhline(e.mean(), color="#4C72B0", ls="--", lw=1)
    a1.set_xticks(x, [str(i) for i in ids], fontsize=8)
    a1.set_xlabel("pose id")
    a1.set_ylabel("tool position error [mm]")
    a1.set_title("FK vs measured, per pose")
    a1.legend(frameon=False)

    a2.scatter(meas[:, 0] * 1e3, meas[:, 1] * 1e3, s=22, label="measured", color="#222222", zorder=3)
    a2.scatter(pred[:, 0] * 1e3, pred[:, 1] * 1e3, s=22, marker="x", label="FK predicted", color="#C44E52", zorder=3)
    for p, m in zip(pred, meas):
        a2.plot([m[0] * 1e3, p[0] * 1e3], [m[1] * 1e3, p[1] * 1e3], color="#999999", lw=0.8)
    a2.set_aspect("equal", adjustable="datalim")
    a2.set_xlabel("x_M [mm]")
    a2.set_ylabel("y_M [mm]")
    a2.set_title("top view (frame M)")
    a2.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--poses", type=Path, default=None, help="default: results/raw/poses.csv")
    ap.add_argument("--joint-map", type=Path, default=HERE / "joint_map.yaml")
    ap.add_argument("--use-reference", action="store_true", help="use manip.so101.fk instead of your fk.py")
    ap.add_argument("--fit-frame", action="store_true", help="also fit grid placement (dx, dy, dz, yaw)")
    ap.add_argument("--dry-run", action="store_true", help="read/write results/dryrun/ (from record_poses.py --dry-run)")
    args = ap.parse_args(argv)

    out_dir = RESULTS / "dryrun" if args.dry_run else RESULTS
    poses = args.poses or (out_dir / "poses.csv" if args.dry_run else RESULTS / "raw" / "poses.csv")
    if args.use_reference:
        from manip.so101 import fk
    else:
        sys.path.insert(0, str(HERE))
        from fk import fk  # your implementation

    jmap = yaml.safe_load(args.joint_map.read_text())
    m_xyz = np.array(jmap["measure_frame"]["xyz_m"], dtype=float)
    m_yaw = np.radians(jmap["measure_frame"].get("yaw_deg", 0.0))
    tool_point = np.array(jmap.get("tool_point_m", [0, 0, 0]), dtype=float)

    ids, deg, meas = load_poses(poses)
    Q = to_urdf(deg, jmap)
    pred = predict_in_M(Q, fk, tool_point, m_xyz, m_yaw)
    err = pred - meas
    s = stats_mm(err)

    err_fit, fit, s_fit = None, None, None
    if args.fit_frame:
        if len(ids) < 8:
            print("fewer than 8 poses: frame fit skipped (4 parameters would overfit)")
        else:
            fit = fit_frame(Q, fk, tool_point, m_xyz, m_yaw, meas)
            err_fit = predict_in_M(Q, fk, tool_point, m_xyz + fit[:3], m_yaw + fit[3]) - meas
            s_fit = stats_mm(err_fit)

    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "fk_validation.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["pose_id", *[f"{j}_rad" for j in JOINTS], "pred_x_mm", "pred_y_mm", "pred_z_mm",
                    "meas_x_mm", "meas_y_mm", "meas_z_mm", "err_mm"] + (["err_after_fit_mm"] if err_fit is not None else []))
        for k in range(len(ids)):
            row = [ids[k], *np.round(Q[k], 5), *np.round(pred[k] * 1e3, 2), *np.round(meas[k] * 1e3, 2),
                   round(float(np.linalg.norm(err[k]) * 1e3), 2)]
            if err_fit is not None:
                row.append(round(float(np.linalg.norm(err_fit[k]) * 1e3), 2))
            w.writerow(row)
    plot(out_dir / "fk_error.png", ids, pred, meas, err, err_fit)

    src = "manip.so101.fk (reference)" if args.use_reference else "week01/code/fk.py"
    lines = [
        "# Week 1 - FK validation on the SO-101",
        "",
        f"- poses: `{_rel(poses)}` (n = {s['n']})",
        f"- FK: {src}; joint map: `{args.joint_map.name}`",
        "",
        "| | mean | median | RMS | max | bias (x, y, z) |",
        "|---|---:|---:|---:|---:|---|",
        f"| as measured [mm] | {s['mean']:.1f} | {s['median']:.1f} | {s['rms']:.1f} | {s['max']:.1f} | "
        f"({s['bias'][0]:+.1f}, {s['bias'][1]:+.1f}, {s['bias'][2]:+.1f}) |",
    ]
    if s_fit is not None:
        lines.append(
            f"| after frame fit [mm] | {s_fit['mean']:.1f} | {s_fit['median']:.1f} | {s_fit['rms']:.1f} | "
            f"{s_fit['max']:.1f} | ({s_fit['bias'][0]:+.1f}, {s_fit['bias'][1]:+.1f}, {s_fit['bias'][2]:+.1f}) |"
        )
        lines += ["", f"Fitted grid correction: dx={fit[0] * 1e3:+.1f} mm, dy={fit[1] * 1e3:+.1f} mm, "
                      f"dz={fit[2] * 1e3:+.1f} mm, yaw={np.degrees(fit[3]):+.2f} deg"]
    lines += ["", "![FK error](fk_error.png)", ""]
    (out_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"-> {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
