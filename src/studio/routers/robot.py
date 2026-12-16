"""Robot model + FK overlay, live arm (sim/real), pose recorder and FK validation."""
from __future__ import annotations

import csv
import importlib.util
import math
import subprocess
import sys

import numpy as np
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

from manip import so101
from manip.poses import JOINTS, append_pose, load_poses
from studio.config import REPO_ROOT, load_settings
from studio.services import fk as fk_svc
from studio.services.robot import list_ports, load_joint_map

router = APIRouter(prefix="/api")
URDF_DIR = REPO_ROOT / "references" / "urdf"
W1 = REPO_ROOT / "week01"
POSES = W1 / "results" / "raw" / "poses.csv"


def _svc(request: Request):
    return request.app.state.svc


# --- public robot model (open-source URDF + meshes) ---------------------------------------------------
@router.get("/public/urdf/{name}")
def urdf_file(name: str):
    p = (URDF_DIR / name).resolve()
    if URDF_DIR.resolve() not in p.parents or p.suffix not in (".urdf",) or not p.exists():
        raise HTTPException(404)
    return Response(p.read_text(encoding="utf-8"), media_type="application/xml")


@router.get("/public/urdf/assets/{name}")
def mesh(name: str):
    p = (URDF_DIR / "assets" / name).resolve()
    if (URDF_DIR / "assets").resolve() not in p.parents or p.suffix.lower() != ".stl" or not p.exists():
        raise HTTPException(404, "mesh not found — run: python -m studio setup")
    return FileResponse(p, media_type="model/stl", headers={"Cache-Control": "public, max-age=86400"})


@router.get("/robot/model")
def model():
    info = fk_svc.model_info()
    assets = URDF_DIR / "assets"
    info["meshes"] = assets.exists() and any(assets.glob("*.stl"))
    info["urdf_url"] = "/api/public/urdf/so101_new_calib.urdf"
    info["joint_map"] = load_joint_map()
    return info


class FkBody(BaseModel):
    q: list[float]


@router.post("/fk")
def fk(body: FkBody, request: Request):
    if len(body.q) != 5:
        raise HTTPException(400, "q must have 5 joint values (rad)")
    return fk_svc.compare(body.q, _svc(request).fk)


@router.get("/fk/workspace")
def workspace(n: int = 8000):
    pts = fk_svc.workspace()
    step = max(1, len(pts) // max(1, min(n, len(pts))))
    return {"points": pts[::step]}


# --- live arm -------------------------------------------------------------------------------------------
@router.get("/robot/ports")
def ports():
    return {"ports": list_ports()}


@router.get("/robot/state")
def state(request: Request):
    return _svc(request).robot.state()


class ConnectBody(BaseModel):
    mode: str = "sim"
    port: str = ""
    robot_id: str = ""


@router.post("/robot/connect")
def connect(body: ConnectBody, request: Request):
    s = load_settings()
    if body.mode not in ("sim", "real"):
        raise HTTPException(400, "mode is sim or real")
    if body.mode == "real" and not (body.port or s.get("robot_port")):
        raise HTTPException(400, "choose the arm's serial port")
    try:
        return _svc(request).robot.connect(body.mode, body.port or s.get("robot_port", ""),
                                           body.robot_id or s.get("robot_id", "follower_arm"))
    except Exception as e:  # noqa: BLE001
        raise HTTPException(500, str(e))


@router.post("/robot/disconnect")
def disconnect(request: Request):
    _svc(request).robot.disconnect()
    return _svc(request).robot.state()


class TorqueBody(BaseModel):
    on: bool


@router.post("/robot/torque")
def torque(body: TorqueBody, request: Request):
    try:
        return _svc(request).robot.set_torque(body.on)
    except RuntimeError as e:
        raise HTTPException(409, str(e))


class MotionBody(BaseModel):
    on: bool
    confirm: str = ""


@router.post("/robot/motion")
def motion(body: MotionBody, request: Request):
    try:
        return _svc(request).robot.enable_motion(body.on, body.confirm)
    except (RuntimeError, ValueError) as e:
        raise HTTPException(409, str(e))


class GotoBody(BaseModel):
    q_deg: dict[str, float] | None = None
    q_rad: list[float] | None = None


def _to_deg(body: GotoBody) -> dict[str, float]:
    if body.q_deg:
        return body.q_deg
    if body.q_rad and len(body.q_rad) == 5:
        from studio.services.robot import urdf_to_deg

        return urdf_to_deg(body.q_rad, load_joint_map())
    raise HTTPException(400, "give q_deg or 5 q_rad values")


@router.post("/robot/goto")
def goto(body: GotoBody, request: Request):
    try:
        return _svc(request).robot.goto(_to_deg(body))
    except PermissionError as e:
        raise HTTPException(403, str(e))
    except RuntimeError as e:
        raise HTTPException(409, str(e))


@router.post("/robot/hand-pose")
def hand_pose(body: GotoBody, request: Request):
    """Simulated arm only: with torque off, sliders stand in for moving the arm by hand."""
    try:
        return _svc(request).robot.hand_pose(_to_deg(body))
    except RuntimeError as e:
        raise HTTPException(409, str(e))


@router.post("/robot/stop")
def stop(request: Request):
    return _svc(request).robot.stop()


# --- pose recorder (Week 1 E6) ----------------------------------------------------------------------
def _validate_mod():
    spec = importlib.util.spec_from_file_location("w01_validate_fk", W1 / "code" / "validate_fk.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)  # type: ignore[union-attr]
    return m


def _predict(q_rad: np.ndarray, request: Request) -> dict:
    """Tool point in frame M predicted by the reference FK and by your FK (if it works)."""
    v = _validate_mod()
    jm = load_joint_map()
    m_xyz = np.array(jm["measure_frame"]["xyz_m"], float)
    m_yaw = math.radians(jm["measure_frame"].get("yaw_deg", 0.0))
    tool = np.array(jm.get("tool_point_m", [0, 0, 0]), float)
    ref = v.predict_in_M(q_rad, so101.fk, tool, m_xyz, m_yaw)
    res = _svc(request).fk.evaluate([list(map(float, q)) for q in q_rad])
    user = None
    if res.get("ok") and all(r.get("ok") for r in res.get("results", [])):
        tools = iter(np.array(r["tool"]) for r in res["results"])  # predict_in_M calls fk once per q, in order
        user = v.predict_in_M(q_rad, lambda _q: next(tools), tool, m_xyz, m_yaw)
    return {"ref": ref, "user": user,
            "user_error": None if user is not None else (res.get("results", [{}])[0].get("error") if res.get("results") else res.get("error"))}


@router.post("/poses/capture")
def capture(request: Request):
    robot = _svc(request).robot
    try:
        q = robot.capture()
    except RuntimeError as e:
        raise HTTPException(409, str(e))
    v = _validate_mod()
    jm = load_joint_map()
    q_rad = v.to_urdf(np.array([[q[j] for j in JOINTS]]), jm)
    pred = _predict(q_rad, request)
    return {"q_deg": q, "q_rad": q_rad[0].tolist(),
            "pred_ref_mm": (pred["ref"][0] * 1e3).round(1).tolist(),
            "pred_user_mm": (pred["user"][0] * 1e3).round(1).tolist() if pred["user"] is not None else None,
            "user_error": pred["user_error"]}


class PoseBody(BaseModel):
    q_deg: dict[str, float]
    xyz_mm: list[float]
    note: str = ""


@router.post("/poses")
def save_pose(body: PoseBody):
    if len(body.xyz_mm) != 3:
        raise HTTPException(400, "xyz_mm needs 3 values")
    missing = [j for j in JOINTS if j not in body.q_deg]
    if missing:
        raise HTTPException(400, f"missing joints: {missing}")
    return append_pose(POSES, body.q_deg, body.xyz_mm, body.note)


@router.get("/poses")
def poses(request: Request):
    rows = load_poses(POSES)
    if not rows:
        return {"path": POSES.relative_to(REPO_ROOT).as_posix(), "poses": []}
    v = _validate_mod()
    jm = load_joint_map()
    deg = np.array([[float(r[f"{j}_deg"]) for j in JOINTS] for r in rows])
    meas = np.array([[float(r["x_mm"]), float(r["y_mm"]), float(r["z_mm"])] for r in rows])
    q_rad = v.to_urdf(deg, jm)
    pred = _predict(q_rad, request)
    out = []
    for i, r in enumerate(rows):
        ref_mm = pred["ref"][i] * 1e3
        user_mm = pred["user"][i] * 1e3 if pred["user"] is not None else None
        out.append({**r, "pred_ref_mm": ref_mm.round(1).tolist(),
                    "err_ref_mm": float(np.linalg.norm(ref_mm - meas[i])),
                    "pred_user_mm": user_mm.round(1).tolist() if user_mm is not None else None,
                    "err_user_mm": float(np.linalg.norm(user_mm - meas[i])) if user_mm is not None else None})
    return {"path": POSES.relative_to(REPO_ROOT).as_posix(), "poses": out, "user_fk_error": pred["user_error"]}


@router.delete("/poses/{pose_id}")
def delete_pose(pose_id: int):
    rows = load_poses(POSES)
    keep = [r for r in rows if int(r["pose_id"]) != pose_id]
    if len(keep) == len(rows):
        raise HTTPException(404, "no such pose")
    from manip.poses import FIELDS

    with POSES.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(keep)
    return {"ok": True, "remaining": len(keep)}


class ValidateBody(BaseModel):
    fit_frame: bool = True
    use_reference: bool = False
    dry_run: bool = False


@router.post("/poses/validate")
def validate(body: ValidateBody):
    """Run week01/code/validate_fk.py exactly as from the terminal; return its outputs."""
    cmd = [sys.executable, str(W1 / "code" / "validate_fk.py")]
    if body.fit_frame:
        cmd.append("--fit-frame")
    if body.use_reference:
        cmd.append("--use-reference")
    if body.dry_run:
        cmd.append("--dry-run")
    p = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=180, stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    out_dir = W1 / "results" / ("dryrun" if body.dry_run else "")
    summary = out_dir / "summary.md"
    return {
        "ok": p.returncode == 0,
        "stdout": p.stdout[-6000:],
        "stderr": p.stderr[-4000:],
        "summary_md": summary.read_text(encoding="utf-8") if p.returncode == 0 and summary.exists() else None,
        "plot": (out_dir / "fk_error.png").relative_to(REPO_ROOT).as_posix() if (out_dir / "fk_error.png").exists() else None,
        "csv": (out_dir / "fk_validation.csv").relative_to(REPO_ROOT).as_posix() if (out_dir / "fk_validation.csv").exists() else None,
    }


@router.post("/poses/dry-run-data")
def dry_run_data():
    """Generate synthetic poses (record_poses.py --dry-run) to try the validation pipeline."""
    p = subprocess.run([sys.executable, str(W1 / "code" / "record_poses.py"), "--dry-run"], cwd=REPO_ROOT,
                       capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return {"ok": p.returncode == 0, "stdout": p.stdout, "stderr": p.stderr[-2000:]}


@router.get("/joint-map")
def joint_map():
    return load_joint_map()

