import { useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bot, Cable, Camera, CircleAlert, Crosshair, Eye, Layers, MessageCircleQuestion, Move3d, Power, RefreshCw, RotateCcw, Shuffle, Unplug } from "lucide-react";
import { api, errorText } from "@/lib/api";
import { useStudio } from "@/lib/store";
import { cn, deg } from "@/lib/utils";
import { Badge, Button, Callout, Card, CardHeader, Dialog, Field, Input, Select, Switch, Tabs, TabsList, TabsTrigger, Tip } from "@/components/ui";
import { JOINTS, Viewer3D, type FkFrames, type Overlays } from "./Viewer3D";
import { PoseRecorder } from "./PoseRecorder";

interface Model {
  joints: { name: string; lower: number; upper: number }[];
  gripper: { lower: number; upper: number };
  meshes: boolean;
  joint_map: { joints: Record<string, { sign: number; offset_deg: number }>; measure_frame: { xyz_m: number[]; yaw_deg: number } };
}

const LABEL: Record<string, string> = {
  shoulder_pan: "Shoulder pan",
  shoulder_lift: "Shoulder lift",
  elbow_flex: "Elbow flex",
  wrist_flex: "Wrist flex",
  wrist_roll: "Wrist roll",
};

const PRESETS: Record<string, number[]> = {
  "Zero (calibration middle)": [0, 0, 0, 0, 0],
  Folded: [0, -1.55, 1.55, 0.9, 0],
  Reach: [0, 0.9, -0.9, 0.5, 0],
  "Wrist flexed": [0.4, 0.3, -0.2, 1.4, 0.8],
};

function JointSlider({ name, value, lower, upper, onChange, live, goal }: { name: string; value: number; lower: number; upper: number; onChange: (v: number) => void; live?: number | null; goal?: number | null }) {
  const unit = useStudio((s) => s.angleUnit);
  const show = (r: number) => (unit === "deg" ? `${deg(r).toFixed(1)}°` : r.toFixed(3));
  const [text, setText] = useState("");
  const pctOf = (v: number) => ((v - lower) / (upper - lower)) * 100;
  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between text-[12.5px]">
        <span className="font-medium">{LABEL[name] ?? name}</span>
        <input
          className="w-20 rounded border border-transparent bg-transparent px-1 text-right tabular hover:border-line focus:border-accent focus:outline-none"
          value={text || show(value)}
          onFocus={() => setText(unit === "deg" ? deg(value).toFixed(1) : value.toFixed(3))}
          onChange={(e) => setText(e.target.value)}
          onBlur={() => {
            const v = parseFloat(text);
            if (!Number.isNaN(v)) onChange(Math.min(upper, Math.max(lower, unit === "deg" ? (v * Math.PI) / 180 : v)));
            setText("");
          }}
          onKeyDown={(e) => e.key === "Enter" && (e.target as HTMLInputElement).blur()}
          aria-label={`${name} value`}
        />
      </div>
      <div className="relative">
        <input
          type="range"
          min={lower}
          max={upper}
          step={0.001}
          value={value}
          onChange={(e) => onChange(Number(e.target.value))}
          className="w-full accent-[rgb(var(--accent))]"
          aria-label={name}
        />
        {live != null && <div className="pointer-events-none absolute top-0 h-1.5 w-1 -translate-x-1/2 rounded-full bg-good" style={{ left: `${pctOf(live)}%` }} title="live arm" />}
        {goal != null && <div className="pointer-events-none absolute bottom-0 h-1.5 w-1 -translate-x-1/2 rounded-full bg-serious" style={{ left: `${pctOf(goal)}%` }} title="motion goal" />}
      </div>
      <div className="flex justify-between text-[10.5px] text-muted tabular">
        <span>{show(lower)}</span>
        <span>{show(upper)}</span>
      </div>
    </div>
  );
}

function MotionDialog({ open, onOpenChange }: { open: boolean; onOpenChange: (o: boolean) => void }) {
  const [word, setWord] = useState("");
  const enable = useMutation({
    mutationFn: () => api.post("/api/robot/motion", { on: true, confirm: word }),
    onSuccess: () => {
      setWord("");
      onOpenChange(false);
    },
  });
  return (
    <Dialog
      open={open}
      onOpenChange={onOpenChange}
      title="Enable motion commands"
      description="The arm will move when you press “Go to slider pose”. Motion is speed-limited, clamped to the URDF limits minus a margin, and Esc / STOP cuts torque at any time."
      footer={<Button variant="danger" disabled={word.trim().toUpperCase() !== "MOVE"} onClick={() => enable.mutate()} loading={enable.isPending}>Enable motion</Button>}
    >
      <div className="space-y-3">
        <ul className="list-disc pl-5 text-[13px] text-ink2 space-y-1">
          <li>Clear the workspace; keep a hand near the power switch.</li>
          <li>Check joint signs first (Week 1 E5) — a wrong sign moves the joint the other way.</li>
        </ul>
        <Field label='Type MOVE to confirm'>
          <Input value={word} onChange={(e) => setWord(e.target.value)} autoFocus placeholder="MOVE" />
        </Field>
        {enable.error && <Callout tone="bad">{errorText(enable.error)}</Callout>}
      </div>
    </Dialog>
  );
}

function ConnectCard() {
  const robot = useStudio((s) => s.robot);
  const qc = useQueryClient();
  const settings = useQuery({ queryKey: ["settings"], queryFn: () => api.get<Record<string, any>>("/api/settings") });
  const ports = useQuery({ queryKey: ["ports"], queryFn: () => api.get<{ ports: { device: string; description: string; likely_arm: boolean }[] }>("/api/robot/ports") });
  const [mode, setMode] = useState<"sim" | "real">("sim");
  const [port, setPort] = useState("");
  const [rid, setRid] = useState("");
  const [motionOpen, setMotionOpen] = useState(false);
  useEffect(() => {
    if (settings.data) {
      setPort((p) => p || settings.data.robot_port || "");
      setRid((r) => r || settings.data.robot_id || "follower_arm");
    }
  }, [settings.data]);
  useEffect(() => {
    if (!port && ports.data?.ports.length) setPort((ports.data.ports.find((p) => p.likely_arm) ?? ports.data.ports[0]).device);
  }, [ports.data, port]);
  const connect = useMutation({
    mutationFn: () => api.post("/api/robot/connect", { mode, port, robot_id: rid }),
    onSuccess: () => mode === "real" && api.put("/api/settings", { robot_port: port, robot_id: rid }).then(() => qc.invalidateQueries({ queryKey: ["settings"] })),
  });
  const torque = useMutation({ mutationFn: (on: boolean) => api.post("/api/robot/torque", { on }) });
  const motionOff = useMutation({ mutationFn: () => api.post("/api/robot/motion", { on: false }) });

  if (robot?.connected)
    return (
      <Card>
        <CardHeader
          title={robot.mode === "sim" ? "Simulated arm" : "SO-101 follower"}
          subtitle={<span className="tabular">{robot.hz.toFixed(0)} Hz · read {robot.latency_ms.toFixed(1)} ms</span>}
          icon={<Cable className="h-4 w-4" />}
          actions={<Button size="sm" variant="ghost" onClick={() => api.post("/api/robot/disconnect")}><Unplug className="h-3.5 w-3.5" /> Disconnect</Button>}
        />
        <div className="space-y-3 px-4 pb-4">
          {robot.error && <Callout tone="warn">{robot.error}</Callout>}
          <div className="flex items-center justify-between">
            <Switch checked={robot.torque} onCheckedChange={(v) => torque.mutate(v)} label="Torque" />
            <Badge tone={robot.torque ? "serious" : "neutral"}>{robot.torque ? "holding pose" : "free — move by hand"}</Badge>
          </div>
          <div className="flex items-center justify-between">
            <Switch checked={robot.motion_enabled} onCheckedChange={(v) => (v ? setMotionOpen(true) : motionOff.mutate())} label="Motion commands" />
            {robot.moving && <Badge tone="accent">moving</Badge>}
          </div>
          <Button variant="danger" size="lg" className="w-full justify-center font-bold tracking-wider" onClick={() => api.post("/api/robot/stop")}>
            <Power className="h-4 w-4" /> STOP (Esc)
          </Button>
          {(torque.error || motionOff.error) && <Callout tone="bad">{errorText(torque.error || motionOff.error)}</Callout>}
        </div>
        <MotionDialog open={motionOpen} onOpenChange={setMotionOpen} />
      </Card>
    );

  return (
    <Card>
      <CardHeader title="Connect" subtitle="Real SO-101 over USB, or a simulated arm" icon={<Cable className="h-4 w-4" />} />
      <div className="space-y-3 px-4 pb-4">
        <div className="grid grid-cols-2 gap-1 rounded-lg bg-ink/[0.05] p-1">
          {(["sim", "real"] as const).map((m) => (
            <button key={m} onClick={() => setMode(m)} className={cn("rounded-md py-1.5 text-[13px] font-medium", mode === m ? "bg-raised shadow-card" : "text-ink2")}>
              {m === "sim" ? "Simulated" : "Real arm"}
            </button>
          ))}
        </div>
        {mode === "real" && (
          <>
            <Field label="Serial port" hint={ports.data && !ports.data.ports.length ? "No serial ports found — plug the arm in and refresh." : "The CH340/Feetech adapter is pre-selected."}>
              <div className="flex gap-1.5">
                <Select value={port} onChange={(e) => setPort(e.target.value)} className="flex-1">
                  {ports.data?.ports.map((p) => (
                    <option key={p.device} value={p.device}>
                      {p.device} — {p.description}{p.likely_arm ? " ★" : ""}
                    </option>
                  ))}
                </Select>
                <Button variant="ghost" size="icon" onClick={() => ports.refetch()} aria-label="Refresh ports"><RefreshCw className="h-4 w-4" /></Button>
              </div>
            </Field>
            <Field label="Calibration id" hint="The --robot.id you used with lerobot-calibrate.">
              <Input value={rid} onChange={(e) => setRid(e.target.value)} />
            </Field>
          </>
        )}
        <Button variant="primary" className="w-full justify-center" onClick={() => connect.mutate()} loading={connect.isPending} disabled={mode === "real" && !port}>
          <Cable className="h-4 w-4" /> Connect {mode === "sim" ? "simulated arm" : port}
        </Button>
        {connect.error && <Callout tone="bad" title="Could not connect"><span className="whitespace-pre-wrap">{errorText(connect.error)}</span></Callout>}
        <div className="text-[12px] text-muted">Connecting leaves torque off. Nothing moves until you enable motion.</div>
      </div>
    </Card>
  );
}

export default function RobotPage() {
  const [sp, setSp] = useSearchParams();
  const tab = sp.get("tab") ?? "twin";
  const robot = useStudio((s) => s.robot);
  const { askTutor, patchPage, angleUnit, setAngleUnit } = useStudio();
  const model = useQuery({ queryKey: ["robot-model"], queryFn: () => api.get<Model>("/api/robot/model"), staleTime: Infinity });
  const [q, setQ] = useState<number[]>([0, 0, 0, 0, 0]);
  const [follow, setFollow] = useState(true);
  const [fk, setFk] = useState<FkFrames | null>(null);
  const [overlays, setOverlays] = useState<Overlays>({ robot: true, refFrames: false, userFrames: true, tool: true, workspace: false, frameM: false });
  const [cam, setCam] = useState("iso");
  const ws = useQuery({ queryKey: ["workspace"], queryFn: () => api.get<{ points: number[][] }>("/api/fk/workspace"), enabled: overlays.workspace, staleTime: Infinity });

  const live = robot?.connected && robot.q_rad ? robot.q_rad : null;
  const shown = live && follow ? live : q;

  // FK comparison (your fk.py vs reference), serialised so slider drags don't pile up
  const inflight = useRef(false);
  const pending = useRef<number[] | null>(null);
  useEffect(() => {
    const run = async (qq: number[]) => {
      inflight.current = true;
      try {
        setFk(await api.post<FkFrames>("/api/fk", { q: qq }));
      } catch {
        /* ignore transient */
      }
      inflight.current = false;
      if (pending.current) {
        const n = pending.current;
        pending.current = null;
        run(n);
      }
    };
    if (inflight.current) pending.current = shown;
    else run(shown);
  }, [shown]);

  useEffect(() => {
    patchPage({ include_robot: !!robot?.connected, fk: fk ? { q: shown.map((v) => +v.toFixed(4)), ok: fk.user.ok, error: fk.user.error, err_mm: fk.err_mm, err_mrad: fk.err_mrad } : undefined, week: 1 });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fk, robot?.connected]);

  // Simulated arm with torque off: the sliders stand in for your hand. Show the slider value while
  // dragging and resume mirroring the arm shortly after the last change (the arm lags a few frames).
  const followTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const handPose = (nq: number[]) => {
    api.post("/api/robot/hand-pose", { q_rad: nq }).catch(() => {});
    if (followTimer.current) clearTimeout(followTimer.current);
    followTimer.current = setTimeout(() => setFollow(true), 800);
  };
  const setJoint = (i: number, v: number) => {
    const nq = [...(live && follow ? live : q)];
    nq[i] = v;
    setQ(nq);
    setFollow(false);
    if (robot?.connected && robot.mode === "sim" && !robot.torque) handPose(nq);
  };
  const goto = useMutation({ mutationFn: () => api.post("/api/robot/goto", { q_rad: q }) });
  const goalRad = useMemo(() => {
    if (!robot?.goal_deg || !model.data) return null;
    const jm = model.data.joint_map.joints;
    return JOINTS.map((j) => jm[j].sign * (robot.goal_deg![j] * Math.PI) / 180 + (jm[j].offset_deg * Math.PI) / 180);
  }, [robot?.goal_deg, model.data]);

  const ov = (k: keyof Overlays, label: string) => (
    <label key={k} className="flex items-center justify-between gap-2 text-[12.5px]">
      {label}
      <Switch checked={overlays[k]} onCheckedChange={(v) => setOverlays({ ...overlays, [k]: v })} />
    </label>
  );

  const userState = fk?.user;
  return (
    <div className="mx-auto max-w-[1400px] px-6 py-5">
      <div className="mb-3 flex flex-wrap items-center gap-3">
        <h1 className="text-[22px] font-semibold tracking-tight">Robot</h1>
        <Tabs value={tab} onValueChange={(v) => setSp({ tab: v }, { replace: true })}>
          <TabsList className="border-0">
            <TabsTrigger value="twin"><Move3d className="h-3.5 w-3.5" /> 3D twin</TabsTrigger>
            <TabsTrigger value="recorder"><Crosshair className="h-3.5 w-3.5" /> Pose recorder</TabsTrigger>
          </TabsList>
        </Tabs>
        <div className="ml-auto flex items-center gap-2 text-[12.5px] text-ink2">
          Angles
          <Select value={angleUnit} onChange={(e) => setAngleUnit(e.target.value as "deg" | "rad")} className="h-8">
            <option value="deg">degrees</option>
            <option value="rad">radians</option>
          </Select>
        </div>
      </div>

      {tab === "recorder" ? (
        <PoseRecorder />
      ) : (
        <div className="grid gap-4 lg:grid-cols-[1fr_340px]">
          <div className="space-y-3">
            <div className="h-[min(68vh,640px)] min-h-[380px]">
              <Viewer3D
                q={shown}
                fk={fk}
                overlays={overlays}
                workspace={ws.data?.points ?? null}
                frameM={model.data ? { xyz: model.data.joint_map.measure_frame.xyz_m, yaw: (model.data.joint_map.measure_frame.yaw_deg * Math.PI) / 180 } : null}
                cameraPreset={cam}
              />
            </div>
            {/* FK comparison readout */}
            <Card className="flex flex-wrap items-center gap-4 px-4 py-3">
              <div className="flex items-center gap-2 text-[13px]">
                <span className="h-2.5 w-2.5 rounded-full bg-[#2a78d6]" /> reference tool
                <span className="ml-2 h-2.5 w-2.5 rounded-full bg-[#eb6834]" /> your FK tool
              </div>
              {!userState ? null : userState.ok ? (
                <div className="flex items-center gap-3 text-[13px]">
                  <span>
                    Error <b className="tabular">{fk!.err_mm!.toFixed(3)} mm</b> · <b className="tabular">{fk!.err_mrad!.toFixed(3)} mrad</b>
                  </span>
                  {fk!.err_mm! < 0.1 && fk!.err_mrad! < 1 ? <Badge tone="good">within test tolerance</Badge> : <Badge tone="bad">outside 0.1 mm / 1 mrad</Badge>}
                </div>
              ) : (
                <div className="flex items-center gap-2 text-[13px] text-ink2">
                  <CircleAlert className="h-4 w-4 text-muted" />
                  {userState.kind === "todo" ? "Your FK isn't implemented yet — the overlay appears when fk_frames() and fk() work." : <span className="font-mono text-[12px] text-bad">{userState.error}</span>}
                </div>
              )}
              <Button
                size="sm"
                variant="outline"
                className="ml-auto"
                onClick={() => askTutor({ question: userState?.ok ? "My DH FK differs from the reference at this pose. Which DH row or fixed transform is most likely wrong? Hints first." : "Help me get fk_frames()/fk() working — what's the first thing to implement?", context: { week: 1, exercise: "E4b", include_tests: true } })}
              >
                <MessageCircleQuestion className="h-3.5 w-3.5" /> Ask tutor
              </Button>
            </Card>
          </div>
          <div className="space-y-3">
            <ConnectCard />
            <Card>
              <CardHeader
                title="Joints"
                subtitle={live ? (follow ? "Mirroring the arm — drag a slider to plan a pose" : "Planning a pose (arm keeps its position)") : "Pose the model; your FK updates live"}
                icon={<Bot className="h-4 w-4" />}
                actions={live && !follow ? <Button size="sm" variant="ghost" onClick={() => setFollow(true)}><Eye className="h-3.5 w-3.5" /> Follow arm</Button> : undefined}
              />
              <div className="space-y-3 px-4 pb-4">
                {model.data?.joints.map((j, i) => (
                  <JointSlider key={j.name} name={j.name} value={shown[i]} lower={j.lower} upper={j.upper} onChange={(v) => setJoint(i, v)} live={live && !follow ? live[i] : null} goal={goalRad ? goalRad[i] : null} />
                ))}
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {Object.entries(PRESETS).map(([k, v]) => (
                    <Button key={k} size="sm" variant="outline" onClick={() => { setFollow(false); setQ(v); if (robot?.connected && robot.mode === "sim" && !robot.torque) handPose(v); }}>
                      {k === "Zero (calibration middle)" ? <RotateCcw className="h-3.5 w-3.5" /> : null}
                      {k}
                    </Button>
                  ))}
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      const r = model.data!.joints.map((j) => j.lower + 0.15 + Math.random() * (j.upper - j.lower - 0.3));
                      setFollow(false);
                      setQ(r);
                    }}
                  >
                    <Shuffle className="h-3.5 w-3.5" /> Random
                  </Button>
                </div>
                {robot?.connected && robot.motion_enabled && (
                  <Button variant="primary" className="w-full justify-center" onClick={() => goto.mutate()} loading={goto.isPending} disabled={follow}>
                    <Move3d className="h-4 w-4" /> Go to slider pose
                  </Button>
                )}
                {goto.error && <Callout tone="bad">{errorText(goto.error)}</Callout>}
              </div>
            </Card>
            <Card>
              <CardHeader title="Overlays" icon={<Layers className="h-4 w-4" />} />
              <div className="space-y-2 px-4 pb-3">
                {ov("robot", "Robot meshes")}
                {ov("userFrames", "Your DH frames {0}…{5}")}
                {ov("refFrames", "Reference joint frames (URDF)")}
                {ov("tool", "Tool points + error")}
                {ov("workspace", "Reachable workspace")}
                {ov("frameM", "Frame M (measuring grid)")}
              </div>
              <div className="flex items-center gap-1.5 border-t border-line px-4 py-2.5">
                <Camera className="h-3.5 w-3.5 text-ink2" />
                {["iso", "front", "side", "top"].map((c) => (
                  <Button key={c} size="sm" variant={cam.trim() === c ? "subtle" : "ghost"} onClick={() => setCam(cam === c ? `${c} ` : c)}>
                    {c}
                  </Button>
                ))}
              </div>
            </Card>
            {model.data && !model.data.meshes && (
              <Callout tone="warn" title="Meshes not downloaded">
                Run <code>python -m studio setup</code> once to fetch the SO-101 meshes (pinned to the official repo).
              </Callout>
            )}
            <Tip content="Frames: x red, y green, z blue. Labels {i} are your DH frames.">
              <div className="text-[12px] text-muted">Axis colours: x red · y green · z blue</div>
            </Tip>
          </div>
        </div>
      )}
    </div>
  );
}
