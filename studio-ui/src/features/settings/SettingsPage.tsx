import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, CircleAlert, MessageCircleQuestion, RefreshCw, Save, Settings2, Stethoscope } from "lucide-react";
import { api, errorText } from "@/lib/api";
import { Button, Callout, Card, CardHeader, Field, Input, Loading, Select, Switch } from "@/components/ui";

interface Info {
  studio: string;
  python: string;
  platform: string;
  repo_root: string;
  lerobot: boolean;
  torch: { version?: string; cuda?: boolean; error?: string } | null;
  claude: { path: string | null; version: string | null };
  meshes: boolean;
  library_indexed: boolean;
  manim?: {
    installed: boolean;
    version: string | null;
    clone: string | null;
    pinned: string;
    on_pin: boolean;
    tools: Record<"ffmpeg" | "latex" | "dvisvgm", string | null>;
    smoke: { ok: boolean; when: string; error_tail: string | null } | null;
  };
}

/** ManimGL rows: installed at the pinned commit, its tools, and the last test render. */
function ManimRows({ m }: { m: NonNullable<Info["manim"]> }) {
  const short = (sha: string | null) => (sha ? sha.slice(0, 7) : "—");
  const tools = m.tools;
  return (
    <>
      <Row
        ok={m.installed && m.on_pin}
        label="ManimGL (lesson animations)"
        detail={
          !m.installed
            ? "Not installed. Run: studio setup manim"
            : m.on_pin
              ? `${m.version ?? ""} · third_party/manim at ${short(m.clone)}`
              : `third_party/manim is at ${short(m.clone)}, not the pinned ${short(m.pinned)}. Run: studio setup manim`
        }
      />
      <Row ok={!!tools.ffmpeg} label="FFmpeg (writes videos)" detail={tools.ffmpeg ?? "Not found on PATH"} />
      <Row
        ok={!!tools.latex && !!tools.dvisvgm}
        label="LaTeX (maths in animations)"
        detail={tools.latex && tools.dvisvgm ? tools.latex : "latex or dvisvgm not found: install MiKTeX"}
      />
      <Row
        ok={!!m.smoke?.ok}
        label="ManimGL test render"
        detail={
          !m.smoke
            ? "Not run yet. Run: studio setup manim"
            : m.smoke.ok
              ? `passed ${new Date(m.smoke.when).toLocaleString()}`
              : `failed: ${(m.smoke.error_tail ?? "").trim().split(/\r?\n/).pop() ?? ""} (see: studio setup manim)`
        }
      />
    </>
  );
}

function Row({ ok, label, detail }: { ok: boolean; label: string; detail?: React.ReactNode }) {
  return (
    <div className="flex items-start gap-2.5 py-1.5 text-[13px]">
      {ok ? <CheckCircle2 className="mt-0.5 h-4 w-4 text-good" /> : <CircleAlert className="mt-0.5 h-4 w-4 text-serious" />}
      <div className="min-w-0">
        <div className="font-medium">{label}</div>
        {detail && <div className="text-[12px] text-ink2 break-all">{detail}</div>}
      </div>
    </div>
  );
}

export default function SettingsPage() {
  const qc = useQueryClient();
  const info = useQuery({ queryKey: ["system"], queryFn: () => api.get<Info>("/api/system/info") });
  const settings = useQuery({ queryKey: ["settings"], queryFn: () => api.get<Record<string, any>>("/api/settings") });
  const [s, setS] = useState<Record<string, any> | null>(null);
  useEffect(() => {
    if (settings.data && !s) setS(settings.data);
  }, [settings.data, s]);
  const save = useMutation({
    mutationFn: () => api.put("/api/settings", s),
    onSuccess: () => {
      qc.invalidateQueries();
    },
  });
  const reindex = useMutation({ mutationFn: () => api.post("/api/library/index") });
  if (!s || !info.data) return <Loading />;
  const i = info.data;
  const set = (k: string, v: unknown) => setS({ ...s, [k]: v });
  return (
    <div className="mx-auto max-w-[900px] space-y-4 px-6 py-6">
      <h1 className="text-[24px] font-semibold tracking-tight">Settings</h1>
      <Card>
        <CardHeader title="Tutor (Claude Code)" icon={<MessageCircleQuestion className="h-4 w-4" />} subtitle="Runs your installed Claude Code with your subscription login, read-only." />
        <div className="grid gap-3 px-4 pb-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <Field label="Claude Code executable" hint={`Leave empty to auto-detect. Detected: ${i.claude.path ?? "not found"}`}>
              <Input value={s.claude_path} onChange={(e) => set("claude_path", e.target.value)} placeholder="auto" className="font-mono" />
            </Field>
          </div>
          <Field label="Effort" hint="Higher = deeper answers, slower, more plan usage">
            <Select value={s.tutor_effort} onChange={(e) => set("tutor_effort", e.target.value)} className="w-full">
              {["low", "medium", "high", "xhigh", "max"].map((x) => <option key={x}>{x}</option>)}
            </Select>
          </Field>
          <Field label="Model" hint="Empty = your Claude Code default">
            <Input value={s.tutor_model} onChange={(e) => set("tutor_model", e.target.value)} placeholder="default" />
          </Field>
          <Field label="Teaching style">
            <Select value={s.tutor_hint_level} onChange={(e) => set("tutor_hint_level", e.target.value)} className="w-full">
              <option value="hints-first">Hints first (recommended)</option>
              <option value="direct">Direct explanations</option>
            </Select>
          </Field>
        </div>
      </Card>
      <Card>
        <CardHeader title="Robot & motion safety" icon={<Settings2 className="h-4 w-4" />} />
        <div className="grid gap-3 px-4 pb-4 sm:grid-cols-2">
          <Field label="Default serial port"><Input value={s.robot_port} onChange={(e) => set("robot_port", e.target.value)} placeholder="COM5" /></Field>
          <Field label="Calibration id"><Input value={s.robot_id} onChange={(e) => set("robot_id", e.target.value)} /></Field>
          <Field label="Max joint speed (deg/s)" hint="Applies to 'Go to pose' motion"><Input type="number" min={5} max={120} value={s.motion_max_speed_deg_s} onChange={(e) => set("motion_max_speed_deg_s", Number(e.target.value))} /></Field>
          <Field label="Joint-limit margin (deg)" hint="Setpoints are clamped this far inside the URDF limits"><Input type="number" min={0} max={20} value={s.motion_limit_margin_deg} onChange={(e) => set("motion_limit_margin_deg", Number(e.target.value))} /></Field>
        </div>
      </Card>
      <Card>
        <CardHeader title="General" icon={<Settings2 className="h-4 w-4" />} />
        <div className="space-y-3 px-4 pb-4">
          <Switch checked={!!s.study_tracking} onCheckedChange={(v) => set("study_tracking", v)} label="Track study time (active time with the app open)" />
        </div>
      </Card>
      <div className="flex gap-2">
        <Button variant="primary" onClick={() => save.mutate()} loading={save.isPending}><Save className="h-4 w-4" /> Save settings</Button>
        {save.isSuccess && <span className="self-center text-[13px] text-good">Saved.</span>}
        {save.error && <Callout tone="bad">{errorText(save.error)}</Callout>}
      </div>
      <Card>
        <CardHeader title="Diagnostics" icon={<Stethoscope className="h-4 w-4" />} actions={<Button size="sm" variant="ghost" onClick={() => info.refetch()}><RefreshCw className="h-3.5 w-3.5" /> Refresh</Button>} />
        <div className="px-4 pb-4">
          <Row ok label={`Studio ${i.studio} · Python ${i.python}`} detail={`${i.platform} · repo ${i.repo_root}`} />
          <Row ok={!!i.claude.path} label="Claude Code (tutor)" detail={i.claude.path ? `${i.claude.version ?? ""} — ${i.claude.path}` : "Not found. Install Claude Code or set its path above."} />
          <Row ok={i.meshes} label="SO-101 meshes" detail={i.meshes ? "references/urdf/assets" : "Run: python -m studio setup"} />
          <Row ok={i.library_indexed} label="Library index" detail={<button className="text-accent hover:underline" onClick={() => reindex.mutate()}>{reindex.isPending ? "indexing…" : "Re-index now"}</button>} />
          <Row ok={i.lerobot} label="LeRobot (real arm)" detail={i.lerobot ? "installed" : 'Not installed — only the simulated arm works. Run: pip install -e ".[robot]"'} />
          {i.manim && <ManimRows m={i.manim} />}
          <Row ok={!!i.torch} label="PyTorch (local)" detail={i.torch ? `${i.torch.version ?? ""} · CUDA ${i.torch.cuda ? "yes" : "no"}` : "Not installed locally (training runs on the V100)."} />
        </div>
      </Card>
    </div>
  );
}
