// Interactive 3D figure of coordinate frames (and vectors) for lessons. URDF/robotics convention: z up.
// Rendered from a ```frames JSON block in the tutor's message — see framesSpec.ts for the format.
import { useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useThree } from "@react-three/fiber";
import { Html, Line, OrbitControls } from "@react-three/drei";
import * as THREE from "three";
import { Eye, EyeOff, RotateCcw } from "lucide-react";
import { useStudio } from "@/lib/store";
import { cn } from "@/lib/utils";
import { col, fmtCell, frameR, matVec, mul, parseFigure, transpose, type FiguresSpec, type Mat3 } from "./framesSpec";

const AXIS_COLORS = ["#e34948", "#1baf7a", "#2a78d6"]; // x red, y green, z blue (robotics convention)
const VEC_COLORS = ["#eb6834", "#6250d6", "#e87ba4", "#eda100"];
const AXIS_NAMES = ["x", "y", "z"];

// three.js is y-up; robotics frames are z-up. Map (x, y, z) -> (x, z, -y) by rotating the scene group.
const VIEWS: Record<string, [number, number, number]> = {
  iso: [2.5, 1.9, 2.1], // three.js coords
  top: [0, 4.2, 0.001],
  front: [4.2, 0.35, 0],
  side: [0, 0.35, 4.2],
};

function Arrow({ from, to, color, width = 3, opacity = 1, label, labelClass }: { from: number[]; to: number[]; color: string; width?: number; opacity?: number; label?: string; labelClass?: string }) {
  const a = new THREE.Vector3(...from),
    b = new THREE.Vector3(...to);
  const dir = b.clone().sub(a);
  const len = dir.length();
  if (len < 1e-6) return null;
  dir.normalize();
  const head = Math.min(0.14, len * 0.25);
  const shaftEnd = b.clone().sub(dir.clone().multiplyScalar(head));
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir);
  const headPos = b.clone().sub(dir.clone().multiplyScalar(head / 2));
  return (
    <group>
      <Line points={[a, shaftEnd]} color={color} lineWidth={width} transparent opacity={opacity} />
      <mesh position={headPos} quaternion={q}>
        <coneGeometry args={[head * 0.38, head, 18]} />
        <meshBasicMaterial color={color} transparent opacity={opacity} />
      </mesh>
      {label && (
        <Html position={b.clone().add(dir.clone().multiplyScalar(0.12))} center style={{ pointerEvents: "none" }}>
          <div className={cn("whitespace-nowrap rounded px-1 text-[11px] font-semibold leading-tight", labelClass)}>{label}</div>
        </Html>
      )}
    </group>
  );
}

function Camera({ view, resetKey }: { view: string; resetKey: number }) {
  const { camera, controls } = useThree() as unknown as { camera: THREE.PerspectiveCamera; controls: { target: THREE.Vector3; update: () => void } | null };
  useEffect(() => {
    const p = VIEWS[view] ?? VIEWS.iso;
    camera.position.set(p[0], p[1], p[2]);
    camera.lookAt(0, 0, 0);
    if (controls) {
      controls.target.set(0, 0, 0);
      controls.update();
    }
  }, [view, resetKey, camera, controls]);
  return null;
}

function Scene({ spec, angle, revealed }: { spec: FiguresSpec; angle: number | null; revealed: boolean }) {
  const theme = useStudio((s) => s.theme);
  const dark = theme === "dark";
  const frames = spec.frames.map((f, i) => {
    const extra = spec.slider && spec.slider.frame === f.name && angle !== null ? { axis: spec.slider.axis, value: angle } : undefined;
    return { f, i, R: frameR(f, extra), o: f.origin ?? [0, 0, 0] };
  });
  const byName = Object.fromEntries(frames.map((x) => [x.f.name, x]));
  const grid = useMemo(() => {
    const lines: [number, number, number][][] = [];
    for (let k = -1.5; k <= 1.501; k += 0.5) {
      lines.push([[k, -1.5, 0], [k, 1.5, 0]]);
      lines.push([[-1.5, k, 0], [1.5, k, 0]]);
    }
    return lines;
  }, []);
  return (
    <group rotation={[-Math.PI / 2, 0, 0]}>
      {grid.map((l, i) => (
        <Line key={i} points={l} color={dark ? "#2c2c2a" : "#e4e3dc"} lineWidth={1} />
      ))}
      {frames.map(({ f, i, R, o }) => {
        const ref = i === 0;
        const len = ref ? 1.25 : 1;
        const hide = f.mystery && !revealed;
        return (
          <group key={f.name}>
            {[0, 1, 2].map((j) => {
              const c = col(R, j);
              const tip = [o[0] + c[0] * len, o[1] + c[1] * len, o[2] + c[2] * len];
              return (
                <Arrow
                  key={j}
                  from={o}
                  to={tip}
                  color={AXIS_COLORS[j]}
                  width={ref ? 2 : 4}
                  opacity={ref ? 0.45 : 1}
                  label={hide ? "?" : `${AXIS_NAMES[j]}${f.name}`}
                  labelClass={ref ? (dark ? "text-[#c3c2b7]" : "text-[#52514e]") : dark ? "bg-black/60 text-white" : "bg-white/85 text-black shadow-sm"}
                />
              );
            })}
            {!ref && (
              <Html position={[o[0] - 0.08, o[1] - 0.08, o[2] - 0.08]} center style={{ pointerEvents: "none" }}>
                <div className={cn("text-[12px] font-bold", dark ? "text-white" : "text-black")}>{f.name}</div>
              </Html>
            )}
          </group>
        );
      })}
      {(spec.vectors ?? []).map((v, k) => {
        const fr = v.frame ? byName[v.frame] : null;
        const toW = fr ? matVec(fr.R, v.to).map((x, i) => x + fr.o[i]) : v.to;
        const fromW = v.from ? (fr ? matVec(fr.R, v.from).map((x, i) => x + fr.o[i]) : v.from) : fr ? fr.o : [0, 0, 0];
        return <Arrow key={`v${k}`} from={fromW} to={toW} color={VEC_COLORS[k % VEC_COLORS.length]} width={3.5} label={v.label} labelClass={dark ? "text-white" : "text-black"} />;
      })}
    </group>
  );
}

function MatrixView({ R, name, refName, mystery }: { R: Mat3; name: string; refName: string; mystery: boolean }) {
  return (
    <div className="flex items-center gap-3">
      <div className="text-[13px] text-ink2">
        <span className="font-semibold text-ink">
          <sup>{refName}</sup>
          <sub>{name}</sub>R
        </span>{" "}
        =
      </div>
      <div className="relative grid grid-cols-3 gap-x-1 rounded-md border-x-2 border-ink/60 px-1.5 py-0.5 font-mono text-[13px] tabular">
        {[0, 1, 2].map((i) =>
          [0, 1, 2].map((j) => (
            <div key={`${i}${j}`} className="w-12 text-right">
              {mystery ? "?" : fmtCell(R[i][j])}
            </div>
          )),
        )}
      </div>
      <div className="flex flex-col gap-0.5 text-[11px] text-ink2">
        {AXIS_NAMES.map((a, j) => (
          <span key={a} className="inline-flex items-center gap-1">
            <span className="h-2 w-2 rounded-full" style={{ background: AXIS_COLORS[j] }} />
            column {j + 1} = {a}
            <sub>{name}</sub> in {refName}
          </span>
        ))}
      </div>
    </div>
  );
}

export default function FramesFigure({ source }: { source: string }) {
  const parsed = useMemo(() => {
    try {
      return { spec: parseFigure(source), error: null as string | null };
    } catch (e) {
      return { spec: null, error: (e as Error).message };
    }
  }, [source]);
  const spec = parsed.spec;
  const [angle, setAngle] = useState<number | null>(spec?.slider ? spec.slider.value ?? 0 : null);
  const [revealed, setRevealed] = useState(false);
  const [view, setView] = useState(spec?.view ?? "iso");
  const [resetKey, setResetKey] = useState(0);
  const box = useRef<HTMLDivElement>(null);
  const [visible, setVisible] = useState(false);
  const theme = useStudio((s) => s.theme);

  // only keep a WebGL canvas alive while the figure is on (or near) screen
  useEffect(() => {
    const el = box.current;
    if (!el) return;
    const io = new IntersectionObserver(([e]) => setVisible(e.isIntersecting), { rootMargin: "300px 0px" });
    io.observe(el);
    return () => io.disconnect();
  }, []);

  if (!spec)
    return (
      <div className="my-3 rounded-lg border border-serious/40 bg-serious/[0.06] p-3 text-[12.5px]">
        <div className="font-semibold">This figure couldn't be drawn</div>
        <div className="text-ink2">{parsed.error}</div>
        <pre className="mt-2 max-h-40 overflow-auto font-mono text-[11px]">{source}</pre>
      </div>
    );

  const hasMystery = spec.frames.some((f) => f.mystery);
  const refF = spec.frames[0];
  const target = spec.showMatrix ? spec.frames.find((f) => f.name === spec.showMatrix) : null;
  const R_rel =
    target &&
    mul(
      transpose(frameR(refF, spec.slider?.frame === refF.name && angle !== null ? { axis: spec.slider.axis, value: angle } : undefined)),
      frameR(target, spec.slider?.frame === target.name && angle !== null ? { axis: spec.slider.axis, value: angle } : undefined),
    );
  const bg = theme === "dark" ? "#141413" : "#fbfbf9";

  return (
    <figure className="not-prose my-4 overflow-hidden rounded-xl border border-line bg-surface shadow-card">
      {(spec.title || hasMystery) && (
        <div className="flex items-center gap-2 border-b border-line px-3 py-2">
          <div className="flex-1 text-[13px] font-semibold">{spec.title}</div>
          {hasMystery && (
            <button onClick={() => setRevealed(!revealed)} className="inline-flex items-center gap-1 rounded-md px-2 py-1 text-[12px] text-accent hover:bg-accent-soft">
              {revealed ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />} {revealed ? "Hide answer" : "Reveal after you predict"}
            </button>
          )}
        </div>
      )}
      <div ref={box} className="relative h-[300px]" style={{ background: bg }}>
        {visible ? (
          <Canvas camera={{ fov: 35, position: VIEWS[view] }} dpr={[1, 2]} frameloop="demand">
            <OrbitControls makeDefault enablePan={false} minDistance={1.5} maxDistance={9} />
            <Camera view={view} resetKey={resetKey} />
            <Scene spec={spec} angle={angle} revealed={revealed} />
          </Canvas>
        ) : (
          <div className="grid h-full place-items-center text-[12px] text-muted">3D figure</div>
        )}
        <div className="absolute right-2 top-2 flex gap-1">
          {(["iso", "top", "front", "side"] as const).map((v) => (
            <button
              key={v}
              onClick={() => {
                setView(v);
                setResetKey((k) => k + 1);
              }}
              className={cn("rounded px-1.5 py-0.5 text-[11px]", view === v ? "bg-accent text-accent-ink" : "bg-surface/80 text-ink2 hover:text-ink")}
            >
              {v}
            </button>
          ))}
          <button onClick={() => setResetKey((k) => k + 1)} className="rounded bg-surface/80 px-1 text-ink2 hover:text-ink" aria-label="Reset view">
            <RotateCcw className="h-3 w-3" />
          </button>
        </div>
        <div className="pointer-events-none absolute bottom-1.5 left-2 text-[10.5px] text-muted">drag to turn the view · x red · y green · z blue (up)</div>
      </div>
      {(spec.slider || R_rel) && (
        <div className="flex flex-wrap items-center gap-x-6 gap-y-3 border-t border-line px-3 py-3">
          {spec.slider && angle !== null && (
            <label className="flex min-w-[240px] flex-1 items-center gap-3 text-[12.5px]">
              <span className="whitespace-nowrap text-ink2">{spec.slider.label ?? `Turn ${spec.slider.frame} about ${spec.slider.axis}`}</span>
              <input
                type="range"
                min={spec.slider.min ?? -180}
                max={spec.slider.max ?? 180}
                step={1}
                value={angle}
                onChange={(e) => setAngle(Number(e.target.value))}
                className="flex-1 accent-[rgb(var(--accent))]"
              />
              <span className="w-12 text-right font-mono tabular">{angle}°</span>
            </label>
          )}
          {R_rel && target && <MatrixView R={R_rel} name={target.name} refName={refF.name} mystery={!!target.mystery && !revealed} />}
        </div>
      )}
      {spec.caption && <figcaption className="border-t border-line px-3 py-2 text-[12.5px] text-ink2">{spec.caption}</figcaption>}
    </figure>
  );
}
