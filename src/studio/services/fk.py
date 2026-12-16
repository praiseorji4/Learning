"""Forward kinematics for the 3D viewer: reference (manip.urdf) in-process, yours via a sandboxed worker."""
from __future__ import annotations

import json
import queue
import subprocess
import sys
import threading
from functools import lru_cache

import numpy as np

from manip import so101
from studio.config import CACHE_DIR, REPO_ROOT

USER_CODE = REPO_ROOT / "week01" / "code"


def reference(q: list[float]) -> dict:
    r = so101.robot()
    F = r.fk_frames(np.asarray(q, float), so101.BASE_LINK, so101.TOOL_LINK)
    joints = []
    for name in so101.ARM_JOINTS:
        T = F[f"{name}@axis"]
        axis = T[:3, :3] @ r.joints[name].axis
        joints.append({"name": name, "T": T.tolist(), "axis": (axis / np.linalg.norm(axis)).tolist()})
    return {"joints": joints, "tool": F[so101.TOOL_LINK].tolist()}


def rot_err(Ra: np.ndarray, Rb: np.ndarray) -> float:
    c = (np.trace(Ra.T @ Rb) - 1) / 2
    return float(np.arccos(np.clip(c, -1, 1)))


class FkWorker:
    """Persistent subprocess running the user's fk.py; restarted on crash or timeout."""

    def __init__(self, timeout: float = 4.0):
        self.timeout = timeout
        self._proc: subprocess.Popen | None = None
        self._lock = threading.Lock()
        self._out: queue.Queue = queue.Queue()

    def _spawn(self) -> None:
        self._proc = subprocess.Popen(
            [sys.executable, "-u", "-m", "studio.services.fk_worker", str(USER_CODE)],
            cwd=REPO_ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, encoding="utf-8", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        self._out = queue.Queue()
        out, proc = self._out, self._proc

        def pump():
            for line in proc.stdout:  # type: ignore[union-attr]
                out.put(line)

        threading.Thread(target=pump, daemon=True).start()

    def evaluate(self, qs: list[list[float]]) -> dict:
        with self._lock:
            if self._proc is None or self._proc.poll() is not None:
                self._spawn()
            try:
                self._proc.stdin.write(json.dumps({"q": qs}) + "\n")  # type: ignore[union-attr]
                self._proc.stdin.flush()  # type: ignore[union-attr]
                line = self._out.get(timeout=self.timeout)
                return json.loads(line)
            except queue.Empty:
                self.close()
                return {"ok": False, "kind": "error",
                        "error": f"your fk.py took longer than {self.timeout:.0f}s (infinite loop?) — restarted"}
            except (OSError, ValueError) as e:
                self.close()
                return {"ok": False, "kind": "error", "error": f"worker failed: {e}"}

    def close(self) -> None:
        if self._proc and self._proc.poll() is None:
            self._proc.kill()
        self._proc = None


def compare(q: list[float], worker: FkWorker) -> dict:
    ref = reference(q)
    res = worker.evaluate([q])
    user = None
    if res.get("ok") and res.get("results"):
        user = res["results"][0]
        user["dh_table"] = res.get("dh_table", [])
    else:
        user = {"ok": False, "kind": res.get("kind", "error"), "error": res.get("error")}
    out = {"q": q, "reference": ref, "user": user, "err_mm": None, "err_mrad": None}
    if user.get("ok"):
        A, B = np.asarray(user["tool"]), np.asarray(ref["tool"])
        out["err_mm"] = float(np.linalg.norm(A[:3, 3] - B[:3, 3]) * 1e3)
        out["err_mrad"] = rot_err(A[:3, :3], B[:3, :3]) * 1e3
    return out


@lru_cache(maxsize=1)
def workspace(n: int = 20000) -> list[list[float]]:
    """Reachable tool points (m, base_link) sampled uniformly in joint space; cached on disk."""
    cp = CACHE_DIR / f"workspace_{n}.json"
    if cp.exists():
        return json.loads(cp.read_text())
    Q = so101.random_configs(n, seed=7)
    pts = [so101.fk(q)[:3, 3].round(4).tolist() for q in Q]
    cp.parent.mkdir(parents=True, exist_ok=True)
    cp.write_text(json.dumps(pts))
    return pts


def model_info() -> dict:
    lo, hi = so101.limits()
    r = so101.robot()
    return {
        "joints": [{"name": n, "lower": float(l), "upper": float(h)} for n, l, h in zip(so101.ARM_JOINTS, lo, hi)],
        "gripper": {"name": "gripper", "lower": r.joints["gripper"].lower, "upper": r.joints["gripper"].upper},
        "base_link": so101.BASE_LINK,
        "tool_link": so101.TOOL_LINK,
    }
