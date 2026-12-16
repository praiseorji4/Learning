// three.js view of the SO-101 from the official URDF + STL meshes, in URDF (Z-up, metres) coordinates.
import { Suspense, useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useThree } from "@react-three/fiber";
import { Grid, Html, Line, OrbitControls } from "@react-three/drei";
import * as THREE from "three";
import URDFLoader, { type URDFRobot } from "urdf-loader";
import { useStudio } from "@/lib/store";

export const JOINTS = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll"] as const;

export interface FkFrames {
  reference: { joints: { name: string; T: number[][]; axis: number[] }[]; tool: number[][] };
  user: { ok: boolean; kind?: string; error?: string; frames?: number[][][]; tool?: number[][] };
  err_mm: number | null;
  err_mrad: number | null;
}

export interface Overlays {
  robot: boolean;
  refFrames: boolean;
  userFrames: boolean;
  tool: boolean;
  workspace: boolean;
  frameM: boolean;
}

function mat(T: number[][]) {
  const m = new THREE.Matrix4();
  m.set(T[0][0], T[0][1], T[0][2], T[0][3], T[1][0], T[1][1], T[1][2], T[1][3], T[2][0], T[2][1], T[2][2], T[2][3], 0, 0, 0, 1);
  return m;
}

const AXIS = ["#e34948", "#1baf7a", "#2a78d6"]; // x red, y green, z blue (standard robotics convention)

function Triad({ T, size = 0.04, label, dim = false, width = 2.5 }: { T: number[][]; size?: number; label?: string; dim?: boolean; width?: number }) {
  const m = useMemo(() => mat(T), [T]);
  const o = new THREE.Vector3().setFromMatrixPosition(m);
  const cols = [0, 1, 2].map((i) => new THREE.Vector3(T[0][i], T[1][i], T[2][i]).multiplyScalar(size));
  return (
    <group>
      {cols.map((c, i) => (
        <Line key={i} points={[o, o.clone().add(c)]} color={AXIS[i]} lineWidth={width} transparent opacity={dim ? 0.55 : 1} />
      ))}
      {label && (
        <Html position={o.clone().add(new THREE.Vector3(0, 0, size * 0.35))} center style={{ pointerEvents: "none" }}>
          <div className="whitespace-nowrap rounded bg-ink/80 px-1 text-[10px] font-semibold text-plane">{label}</div>
        </Html>
      )}
    </group>
  );
}

function RobotModel({ q, gripper, visible, onLoaded }: { q: number[]; gripper: number; visible: boolean; onLoaded: (ok: boolean, msg?: string) => void }) {
  const [robot, setRobot] = useState<URDFRobot | null>(null);
  useEffect(() => {
    const loader = new URDFLoader();
    loader.load(
      "/api/public/urdf/so101_new_calib.urdf",
      (r) => {
        setRobot(r);
        onLoaded(true);
      },
      undefined,
      (e) => onLoaded(false, String(e)),
    );
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  useEffect(() => {
    if (!robot) return;
    JOINTS.forEach((j, i) => robot.setJointValue(j, q[i] ?? 0));
    robot.setJointValue("gripper", gripper);
  }, [robot, q, gripper]);
  if (!robot) return null;
  return <primitive object={robot} visible={visible} />;
}

function Workspace({ points }: { points: number[][] }) {
  const geo = useMemo(() => {
    const g = new THREE.BufferGeometry();
    const pos = new Float32Array(points.length * 3);
    const col = new Float32Array(points.length * 3);
    const zs = points.map((p) => p[2]);
    const zmin = Math.min(...zs),
      zmax = Math.max(...zs);
    const lo = new THREE.Color("#cde2fb"),
      hi = new THREE.Color("#104281");
    points.forEach((p, i) => {
      pos.set(p, i * 3);
      const c = lo.clone().lerp(hi, (p[2] - zmin) / (zmax - zmin || 1));
      col.set([c.r, c.g, c.b], i * 3);
    });
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    g.setAttribute("color", new THREE.BufferAttribute(col, 3));
    return g;
  }, [points]);
  return (
    <points geometry={geo}>
      <pointsMaterial size={0.0035} vertexColors transparent opacity={0.45} depthWrite={false} />
    </points>
  );
}

function CameraRig({ preset }: { preset: string }) {
  const { camera, controls } = useThree() as unknown as { camera: THREE.PerspectiveCamera; controls: { target: THREE.Vector3; update: () => void } | null };
  useEffect(() => {
    // three is Y-up; the URDF group is rotated so URDF z → three y
    const target = new THREE.Vector3(0.15, 0.15, 0);
    const pos = {
      iso: [0.62, 0.42, 0.55],
      front: [0.75, 0.18, 0.0001],
      side: [0.15, 0.2, 0.7],
      top: [0.15, 0.85, 0.0001],
    }[preset.trim()] ?? [0.62, 0.42, 0.55];
    camera.position.set(pos[0], pos[1], pos[2]);
    if (controls) {
      controls.target.copy(target);
      controls.update();
    } else camera.lookAt(target);
  }, [preset, camera, controls]);
  return null;
}

export function Viewer3D({
  q, gripper = 0, fk, overlays, workspace, frameM, cameraPreset,
}: {
  q: number[];
  gripper?: number;
  fk: FkFrames | null;
  overlays: Overlays;
  workspace: number[][] | null;
  frameM: { xyz: number[]; yaw: number } | null;
  cameraPreset: string;
}) {
  const theme = useStudio((s) => s.theme);
  const [loadMsg, setLoadMsg] = useState<string | null>("Loading SO-101 model…");
  const userTool = fk?.user.ok ? fk.user.tool! : null;
  const refTool = fk?.reference.tool;
  const tp = (T?: number[][] | null) => (T ? new THREE.Vector3(T[0][3], T[1][3], T[2][3]) : null);
  const rp = tp(refTool),
    up = tp(userTool);
  const bg = theme === "dark" ? "#141413" : "#f3f3f0";
  const ref = useRef<HTMLDivElement>(null);

  return (
    <div ref={ref} className="relative h-full w-full overflow-hidden rounded-xl border border-line" style={{ background: bg }}>
      <Canvas shadows camera={{ fov: 38, near: 0.005, far: 20, position: [0.62, 0.42, 0.55] }} dpr={[1, 2]}>
        <color attach="background" args={[bg]} />
        <hemisphereLight args={[theme === "dark" ? "#c8c8c0" : "#ffffff", theme === "dark" ? "#202020" : "#b8b6ae", 0.9]} />
        <directionalLight position={[0.6, 1.2, 0.8]} intensity={1.6} castShadow shadow-mapSize={[1024, 1024]} />
        <directionalLight position={[-0.8, 0.6, -0.4]} intensity={0.45} />
        <OrbitControls makeDefault enableDamping dampingFactor={0.12} minDistance={0.12} maxDistance={3} />
        <CameraRig preset={cameraPreset} />
        <group rotation={[-Math.PI / 2, 0, 0]}>
          <Suspense fallback={null}>
            <RobotModel q={q} gripper={gripper} visible={overlays.robot} onLoaded={(ok, msg) => setLoadMsg(ok ? null : `Model failed to load: ${msg}. Run "python -m studio setup" to download the meshes.`)} />
          </Suspense>
          {overlays.workspace && workspace && <Workspace points={workspace} />}
          {overlays.refFrames && fk?.reference.joints.map((j) => <Triad key={j.name} T={j.T} size={0.035} dim width={2} />)}
          {overlays.refFrames && refTool && <Triad T={refTool} size={0.045} label="tool (ref)" dim />}
          {overlays.userFrames && fk?.user.ok && fk.user.frames!.map((T, i) => <Triad key={i} T={T} size={0.05} label={`{${i}}`} width={3} />)}
          {overlays.userFrames && userTool && <Triad T={userTool} size={0.055} label="tool (yours)" width={3} />}
          {overlays.tool && rp && (
            <mesh position={rp}>
              <sphereGeometry args={[0.006, 20, 20]} />
              <meshStandardMaterial color="#2a78d6" />
            </mesh>
          )}
          {overlays.tool && up && (
            <mesh position={up}>
              <sphereGeometry args={[0.006, 20, 20]} />
              <meshStandardMaterial color="#eb6834" />
            </mesh>
          )}
          {overlays.tool && rp && up && rp.distanceTo(up) > 1e-4 && <Line points={[rp, up]} color="#d03b3b" lineWidth={2.5} />}
          {overlays.frameM && frameM && (
            <Triad
              T={[
                [Math.cos(frameM.yaw), -Math.sin(frameM.yaw), 0, frameM.xyz[0]],
                [Math.sin(frameM.yaw), Math.cos(frameM.yaw), 0, frameM.xyz[1]],
                [0, 0, 1, frameM.xyz[2]],
              ]}
              size={0.08}
              label="frame M (grid)"
              width={2}
            />
          )}
          <Triad T={[[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]]} size={0.06} label="base_link" dim width={1.5} />
        </group>
        <Grid
          position={[0, -0.0005, 0]}
          args={[2, 2]}
          cellSize={0.01}
          sectionSize={0.1}
          cellThickness={0.6}
          sectionThickness={1.1}
          cellColor={theme === "dark" ? "#2c2c2a" : "#dddcd5"}
          sectionColor={theme === "dark" ? "#454541" : "#c3c2b7"}
          fadeDistance={2.2}
          infiniteGrid
        />
      </Canvas>
      {loadMsg && <div className="absolute left-3 top-3 rounded-md bg-raised/90 px-2 py-1 text-[12px] text-ink2 shadow-card">{loadMsg}</div>}
      <div className="pointer-events-none absolute bottom-2 left-3 text-[11px] text-muted">grid: 1 cm cells, 10 cm sections · drag to orbit, right-drag to pan, scroll to zoom</div>
    </div>
  );
}
