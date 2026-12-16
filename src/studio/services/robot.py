"""SO-101 connection: real arm via LeRobot or a simulated arm, one owner thread, safety-limited motion.

Units: the backends speak LeRobot degrees (use_degrees=True, 0 = calibration middle). URDF radians are
derived through week01/code/joint_map.yaml (q_urdf = sign * radians(deg) + radians(offset)).

Safety model:
  * motion is disabled until explicitly enabled; enabling requires the confirmation word "MOVE"
  * every setpoint is clamped to URDF limits minus a margin and rate-limited (deg/s)
  * STOP cancels motion and disables torque; disconnect always disables torque
"""
from __future__ import annotations

import math
import threading
import time
from dataclasses import dataclass, field

import numpy as np
import yaml

from manip import so101
from manip.poses import JOINTS
from studio.bus import EventBus
from studio.config import REPO_ROOT

JOINT_MAP_PATH = REPO_ROOT / "week01" / "code" / "joint_map.yaml"
RATE_HZ = 30.0


def load_joint_map() -> dict:
    try:
        return yaml.safe_load(JOINT_MAP_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"joints": {j: {"sign": 1, "offset_deg": 0.0} for j in JOINTS},
                "measure_frame": {"xyz_m": [0.0388353, 0.0, 0.0], "yaw_deg": 0.0}, "tool_point_m": [0, 0, 0]}


def deg_to_urdf(q_deg: dict[str, float], jmap: dict) -> list[float]:
    return [jmap["joints"][j]["sign"] * math.radians(q_deg[j]) + math.radians(jmap["joints"][j]["offset_deg"])
            for j in JOINTS]


def urdf_to_deg(q_rad: list[float], jmap: dict) -> dict[str, float]:
    return {j: math.degrees((q - math.radians(jmap["joints"][j]["offset_deg"])) / jmap["joints"][j]["sign"])
            for j, q in zip(JOINTS, q_rad)}


def limits_deg(jmap: dict, margin_deg: float) -> dict[str, tuple[float, float]]:
    """URDF limits expressed in LeRobot degrees, shrunk by margin."""
    lo, hi = so101.limits()
    out = {}
    for j, l, h in zip(JOINTS, lo, hi):
        sign, off = jmap["joints"][j]["sign"], jmap["joints"][j]["offset_deg"]
        a, b = (math.degrees(l) - off) / sign, (math.degrees(h) - off) / sign
        out[j] = (min(a, b) + margin_deg, max(a, b) - margin_deg)
    return out


# --- backends ----------------------------------------------------------------------------------------
class SimArm:
    """First-order-lag joints with encoder noise. With torque off, `hand_pose` stands in for your hand."""

    mode = "sim"

    def __init__(self):
        self.q = {j: 0.0 for j in JOINTS} | {"gripper": 10.0}
        self.target = dict(self.q)
        self.torque = False
        self.connected = True
        self._rng = np.random.default_rng(0)

    def get_observation(self) -> dict:
        if self.torque:
            for k in self.q:  # tau ~ 0.1 s at 30 Hz
                self.q[k] += (self.target[k] - self.q[k]) * 0.3
        return {f"{k}.pos": v + float(self._rng.normal(0, 0.05)) for k, v in self.q.items()}

    def send_action(self, action: dict) -> dict:
        if self.torque:
            for k, v in action.items():
                self.target[k.removesuffix(".pos")] = float(v)
        return action

    def set_torque(self, on: bool) -> None:
        self.torque = on
        self.target = dict(self.q)

    def hand_pose(self, q_deg: dict[str, float]) -> None:
        if not self.torque:
            self.q.update(q_deg)
            self.target = dict(self.q)

    def disconnect(self) -> None:
        self.torque = False
        self.connected = False


class LeRobotArm:
    mode = "real"

    def __init__(self, port: str, robot_id: str):
        try:
            from lerobot.robots.so_follower import SO101Follower, SO101FollowerConfig
        except ImportError as e:
            raise RuntimeError("LeRobot is not installed. Run: pip install -e .[robot]") from e
        self._r = SO101Follower(SO101FollowerConfig(port=port, id=robot_id, use_degrees=True))
        self._r.connect(calibrate=False)
        if not self._r.is_calibrated:
            self._r.disconnect()
            raise RuntimeError(f"Arm '{robot_id}' has no calibration. Run once in a terminal:\n"
                               f"lerobot-calibrate --robot.type=so101_follower --robot.port={port} --robot.id={robot_id}")
        self._r.bus.disable_torque()
        self.torque = False
        self.connected = True

    def get_observation(self) -> dict:
        return self._r.get_observation()

    def send_action(self, action: dict) -> dict:
        return self._r.send_action(action)

    def set_torque(self, on: bool) -> None:
        if on:
            self._r.bus.enable_torque()
        else:
            self._r.bus.disable_torque()
        self.torque = on

    def hand_pose(self, q_deg) -> None:  # the real arm is posed by hand
        pass

    def disconnect(self) -> None:
        try:
            self._r.bus.disable_torque()
        finally:
            self._r.disconnect()
            self.connected = False


def list_ports() -> list[dict]:
    try:
        from serial.tools import list_ports as lp
    except ImportError:
        return []
    out = []
    for p in lp.comports():
        desc = f"{p.description or ''} {p.manufacturer or ''} {p.hwid or ''}"
        likely = any(s in desc.upper() for s in ("CH340", "CH343", "1A86", "FEETECH", "USB SERIAL", "WCH"))
        out.append({"device": p.device, "description": p.description, "hwid": p.hwid, "likely_arm": likely})
    return out


# --- service -----------------------------------------------------------------------------------------
@dataclass
class Motion:
    goal: dict[str, float]
    started: float = field(default_factory=time.monotonic)


class RobotService:
    def __init__(self, bus: EventBus, settings_getter):
        self.bus = bus
        self.settings = settings_getter
        self.arm: SimArm | LeRobotArm | None = None
        self.motion_enabled = False
        self.motion: Motion | None = None
        self.last_q: dict[str, float] = {}
        self.error: str | None = None
        self._cmd: dict[str, float] = {}
        self._lock = threading.RLock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._hz = 0.0
        self._latency_ms = 0.0

    # lifecycle
    def connect(self, mode: str, port: str = "", robot_id: str = "follower_arm") -> dict:
        self.disconnect()
        with self._lock:
            self.error = None
            self.arm = SimArm() if mode == "sim" else LeRobotArm(port, robot_id)
            self.motion_enabled = False
            self.motion = None
            self._stop.clear()
            self._thread = threading.Thread(target=self._loop, daemon=True)
            self._thread.start()
        return self.state()

    def disconnect(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2)
        with self._lock:
            if self.arm:
                try:
                    self.arm.disconnect()
                except Exception as e:  # noqa: BLE001
                    self.error = f"disconnect: {e}"
            self.arm = None
            self.motion = None
            self.motion_enabled = False
        self._publish()

    # commands
    def set_torque(self, on: bool) -> dict:
        with self._lock:
            self._require()
            if not on:
                self.motion = None
            self.arm.set_torque(on)
            self._cmd = dict(self.last_q)
        return self.state()

    def enable_motion(self, on: bool, confirm: str = "") -> dict:
        with self._lock:
            self._require()
            if on and confirm.strip().upper() != "MOVE":
                raise ValueError('type MOVE to enable motion')
            self.motion_enabled = on
            if not on:
                self.motion = None
        return self.state()

    def goto(self, q_deg: dict[str, float]) -> dict:
        with self._lock:
            self._require()
            if not self.motion_enabled:
                raise PermissionError("motion is disabled — enable it first")
            if not self.arm.torque:
                self.arm.set_torque(True)
            lim = limits_deg(load_joint_map(), float(self.settings()["motion_limit_margin_deg"]))
            goal = {j: float(np.clip(q_deg.get(j, self.last_q.get(j, 0.0)), *lim[j])) for j in JOINTS}
            self._cmd = {j: self.last_q.get(j, 0.0) for j in JOINTS}
            self.motion = Motion(goal)
        return self.state()

    def stop(self) -> dict:
        """Emergency stop: cancel motion, disable torque, disable motion."""
        with self._lock:
            self.motion = None
            self.motion_enabled = False
            if self.arm:
                try:
                    self.arm.set_torque(False)
                except Exception as e:  # noqa: BLE001
                    self.error = f"STOP: torque-off failed: {e}"
        self._publish()
        return self.state()

    def hand_pose(self, q_deg: dict[str, float]) -> dict:
        with self._lock:
            self._require()
            self.arm.hand_pose(q_deg)
        return self.state()

    def capture(self, n: int = 5) -> dict[str, float]:
        """Average n readings (deg)."""
        acc: dict[str, list[float]] = {}
        for _ in range(n):
            with self._lock:
                self._require()
                obs = self.arm.get_observation()
            for k, v in obs.items():
                if k.endswith(".pos"):
                    acc.setdefault(k[:-4], []).append(float(v))
            time.sleep(0.03)
        return {k: float(np.mean(v)) for k, v in acc.items()}

    def _require(self) -> None:
        if not self.arm:
            raise RuntimeError("no arm connected")

    # loop
    def _loop(self) -> None:
        period = 1.0 / RATE_HZ
        last = time.perf_counter()
        while not self._stop.is_set():
            t0 = time.perf_counter()
            try:
                with self._lock:
                    if not self.arm:
                        break
                    obs = self.arm.get_observation()
                    self.last_q = {k[:-4]: float(v) for k, v in obs.items() if k.endswith(".pos")}
                    self._step_motion(period)
                self._latency_ms = (time.perf_counter() - t0) * 1e3
            except Exception as e:  # noqa: BLE001
                self.error = f"{type(e).__name__}: {e}"
            dt = time.perf_counter() - last
            last = time.perf_counter()
            self._hz = 0.9 * self._hz + 0.1 * (1.0 / dt if dt > 0 else 0)
            self._publish()
            time.sleep(max(0.0, period - (time.perf_counter() - t0)))

    def _step_motion(self, period: float) -> None:
        if not (self.motion and self.motion_enabled and self.arm and self.arm.torque):
            return
        vmax = float(self.settings()["motion_max_speed_deg_s"]) * period
        done = True
        action = {}
        for j in JOINTS:
            cur = self._cmd.get(j, self.last_q.get(j, 0.0))
            err = self.motion.goal[j] - cur
            step = float(np.clip(err, -vmax, vmax))
            self._cmd[j] = cur + step
            action[f"{j}.pos"] = self._cmd[j]
            if abs(err) > 0.2:
                done = False
        self.arm.send_action(action)
        if done:
            self.motion = None

    # state
    def state(self) -> dict:
        jmap = load_joint_map()
        arm = self.arm
        q = self.last_q
        q_rad = deg_to_urdf(q, jmap) if q and all(j in q for j in JOINTS) else None
        return {
            "connected": bool(arm and arm.connected),
            "mode": getattr(arm, "mode", None),
            "torque": bool(arm and arm.torque),
            "motion_enabled": self.motion_enabled,
            "moving": self.motion is not None,
            "goal_deg": self.motion.goal if self.motion else None,
            "q_deg": q or None,
            "q_rad": q_rad,
            "hz": round(self._hz, 1),
            "latency_ms": round(self._latency_ms, 1),
            "error": self.error,
        }

    def _publish(self) -> None:
        self.bus.publish("robot", self.state())
