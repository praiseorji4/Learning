"""Minimal, dependency-free (numpy only) URDF kinematics.

This is the *reference* forward kinematics used to check your own DH-based
implementation. It walks the URDF tree exactly as ROS/robot_state_publisher does:

    T_parent_child(q) = Trans(xyz) * RPY(rpy) * Rot(axis, q)

with RPY(r, p, y) = Rz(y) @ Ry(p) @ Rx(r)  (fixed-axis X-Y-Z, URDF convention).

Only kinematics are parsed (joints, origins, axes, limits); inertials, meshes and
transmissions are ignored.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Sequence

import numpy as np


def rpy_to_matrix(roll: float, pitch: float, yaw: float) -> np.ndarray:
    cr, sr = np.cos(roll), np.sin(roll)
    cp, sp = np.cos(pitch), np.sin(pitch)
    cy, sy = np.cos(yaw), np.sin(yaw)
    Rx = np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]])
    Ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
    Rz = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def axis_angle_to_matrix(axis: np.ndarray, theta: float) -> np.ndarray:
    """Rodrigues' formula. `axis` need not be unit length (it is normalised)."""
    a = np.asarray(axis, dtype=float)
    n = np.linalg.norm(a)
    if n == 0.0:
        return np.eye(3)
    a = a / n
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(theta) * K + (1 - np.cos(theta)) * (K @ K)


def homogeneous(R: np.ndarray, p: np.ndarray) -> np.ndarray:
    T = np.eye(4)
    T[:3, :3] = R
    T[:3, 3] = p
    return T


@dataclass(frozen=True)
class Joint:
    name: str
    type: str
    parent: str
    child: str
    xyz: np.ndarray
    rpy: np.ndarray
    axis: np.ndarray
    lower: float | None = None
    upper: float | None = None

    @property
    def is_actuated(self) -> bool:
        return self.type in ("revolute", "continuous", "prismatic")

    def origin(self) -> np.ndarray:
        return homogeneous(rpy_to_matrix(*self.rpy), self.xyz)

    def motion(self, q: float) -> np.ndarray:
        if self.type in ("revolute", "continuous"):
            return homogeneous(axis_angle_to_matrix(self.axis, q), np.zeros(3))
        if self.type == "prismatic":
            a = self.axis / np.linalg.norm(self.axis)
            return homogeneous(np.eye(3), a * q)
        return np.eye(4)

    def transform(self, q: float = 0.0) -> np.ndarray:
        return self.origin() @ self.motion(q)


@dataclass
class Robot:
    name: str
    joints: dict[str, Joint]
    _by_child: dict[str, Joint] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._by_child = {j.child: j for j in self.joints.values()}

    @property
    def links(self) -> set[str]:
        return {j.parent for j in self.joints.values()} | {j.child for j in self.joints.values()}

    @property
    def root(self) -> str:
        roots = {j.parent for j in self.joints.values()} - set(self._by_child)
        if len(roots) != 1:
            raise ValueError(f"expected one root link, found {sorted(roots)}")
        return roots.pop()

    def chain(self, base: str, tip: str) -> list[Joint]:
        """Joints from `base` down to `tip`, in order."""
        out: list[Joint] = []
        link = tip
        while link != base:
            if link not in self._by_child:
                raise ValueError(f"{tip!r} is not a descendant of {base!r}")
            j = self._by_child[link]
            out.append(j)
            link = j.parent
        return out[::-1]

    def actuated_names(self, base: str, tip: str) -> list[str]:
        return [j.name for j in self.chain(base, tip) if j.is_actuated]

    def fk(
        self,
        q: Mapping[str, float] | Sequence[float] | np.ndarray,
        base: str | None = None,
        tip: str = "",
    ) -> np.ndarray:
        """4x4 pose of `tip` expressed in `base`.

        `q` is either a {joint_name: value} mapping, or a sequence ordered like
        `actuated_names(base, tip)`. Joints missing from a mapping are taken as 0.
        """
        return self.fk_frames(q, base, tip)[tip]

    def fk_frames(
        self,
        q: Mapping[str, float] | Sequence[float] | np.ndarray,
        base: str | None = None,
        tip: str = "",
    ) -> dict[str, np.ndarray]:
        """Pose (in `base`) of every link along the chain, keyed by link name.

        Also returns, under key "<joint>@axis", the joint frame *before* the joint
        motion is applied; the joint axis is `joint.axis` expressed in that frame.
        Useful for geometric Jacobians (Week 2).
        """
        base = base or self.root
        chain = self.chain(base, tip)
        qmap = self._as_map(q, chain)
        frames: dict[str, np.ndarray] = {base: np.eye(4)}
        T = np.eye(4)
        for j in chain:
            T_axis = T @ j.origin()
            frames[f"{j.name}@axis"] = T_axis
            T = T_axis @ j.motion(qmap.get(j.name, 0.0))
            frames[j.child] = T
        return frames

    @staticmethod
    def _as_map(q, chain: list[Joint]) -> dict[str, float]:
        if isinstance(q, Mapping):
            return {k: float(v) for k, v in q.items()}
        names = [j.name for j in chain if j.is_actuated]
        q = np.asarray(q, dtype=float).ravel()
        if q.size != len(names):
            raise ValueError(f"got {q.size} joint values for actuated joints {names}")
        return dict(zip(names, q.tolist()))


def _floats(s: str | None, default: Sequence[float]) -> np.ndarray:
    if s is None:
        return np.array(default, dtype=float)
    return np.array([float(x) for x in s.split()], dtype=float)


def load_urdf(path: str | Path) -> Robot:
    root = ET.parse(path).getroot()
    joints: dict[str, Joint] = {}
    # Only direct children of <robot>; <transmission> also contains <joint> tags.
    for el in root.findall("joint"):
        origin = el.find("origin")
        axis = el.find("axis")
        limit = el.find("limit")
        j = Joint(
            name=el.attrib["name"],
            type=el.attrib["type"],
            parent=el.find("parent").attrib["link"],
            child=el.find("child").attrib["link"],
            xyz=_floats(origin.attrib.get("xyz") if origin is not None else None, (0, 0, 0)),
            rpy=_floats(origin.attrib.get("rpy") if origin is not None else None, (0, 0, 0)),
            axis=_floats(axis.attrib.get("xyz") if axis is not None else None, (1, 0, 0)),
            lower=float(limit.attrib["lower"]) if limit is not None and "lower" in limit.attrib else None,
            upper=float(limit.attrib["upper"]) if limit is not None and "upper" in limit.attrib else None,
        )
        joints[j.name] = j
    return Robot(name=root.attrib.get("name", ""), joints=joints)
