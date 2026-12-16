import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, CheckCircle2, Cpu, Download, FileWarning, FlaskConical, Plus, ShieldCheck, Timer, Undo2, XCircle, Zap } from "lucide-react";
import { api, errorText, fileUrl } from "@/lib/api";
import { useStudio } from "@/lib/store";
import type { CompareRow, EvalSession, SummaryRow } from "@/lib/types";
import { cn, pct, relTime } from "@/lib/utils";
import { Badge, Button, Callout, Card, CardHeader, Dialog, EmptyState, Field, Input, Kbd, Loading, Progress, Select, Switch, Tabs, TabsContent, TabsList, TabsTrigger, Textarea } from "@/components/ui";
import { CIForest, type CIRow } from "@/components/charts";

interface Log {
  path: string;
  rows: number;
  policies?: string[];
  tasks?: string[];
  error?: string;
}

// ---------- sessions --------------------------------------------------------------------------------
function NewSession({ open, onOpenChange, onCreated }: { open: boolean; onOpenChange: (o: boolean) => void; onCreated: (s: EvalSession) => void }) {
  const weeks = useQuery({ queryKey: ["weeks"], queryFn: () => api.get<{ current: number }>("/api/weeks") });
  const [f, setF] = useState({ week: 0, policy: "", task: "", env: "real", n: 20, csv_path: "", positions_path: "" });
  useEffect(() => {
    if (weeks.data && !f.week) setF((x) => ({ ...x, week: weeks.data!.current }));
  }, [weeks.data, f.week]);
  const create = useMutation({
    mutationFn: () => api.post<EvalSession>("/api/eval/sessions", { ...f, csv_path: f.csv_path || null, positions_path: f.positions_path || null }),
    onSuccess: (s) => {
      onCreated(s);
      onOpenChange(false);
    },
  });
  const set = (k: string, v: string | number) => setF((x) => ({ ...x, [k]: v }));
  return (
    <Dialog
      open={open}
      onOpenChange={onOpenChange}
      wide
      title="New evaluation session"
      description="Decide everything here before the first trial. Once started, the number of trials is locked — no topping up."
      footer={<Button variant="primary" onClick={() => create.mutate()} loading={create.isPending} disabled={!f.policy.trim() || !f.task.trim()}>Start session</Button>}
    >
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Week">
          <Select value={f.week} onChange={(e) => set("week", Number(e.target.value))} className="w-full">
            {Array.from({ length: 12 }, (_, i) => <option key={i} value={i + 1}>Week {i + 1}</option>)}
          </Select>
        </Field>
        <Field label="Environment">
          <Select value={f.env} onChange={(e) => set("env", e.target.value)} className="w-full">
            <option value="real">real (hardware)</option>
            <option value="sim">sim</option>
            <option value="twin">twin (digital twin)</option>
          </Select>
        </Field>
        <Field label="Policy name" hint="Include a version, e.g. ACT-v1, scripted-v2, SmolVLA-fp16">
          <Input value={f.policy} onChange={(e) => set("policy", e.target.value)} placeholder="ACT-v1" autoFocus />
        </Field>
        <Field label="Task" hint="Keep identical across weeks for paired comparisons">
          <Input value={f.task} onChange={(e) => set("task", e.target.value)} placeholder="pick_place_cube" />
        </Field>
        <Field label="Number of trials (fixed in advance)" hint={`At n = ${f.n}, a 0.8 success rate has a 95% CI about ±${Math.round(100 * 1.96 * Math.sqrt(0.16 / Math.max(1, f.n)))} points.`}>
          <Input type="number" min={1} max={1000} value={f.n} onChange={(e) => set("n", Number(e.target.value))} />
        </Field>
        <Field label="CSV log (optional)" hint={`Default: week${String(f.week).padStart(2, "0")}/results/trials.csv`}>
          <Input value={f.csv_path} onChange={(e) => set("csv_path", e.target.value)} placeholder="weekNN/results/trials.csv" />
        </Field>
        <div className="sm:col-span-2">
          <Field label="Start positions file (optional)" hint="YAML list of positions (id, label, photo) — e.g. week04/code/eval_positions.yaml. Must have exactly n entries; trial i uses position i.">
            <Input value={f.positions_path} onChange={(e) => set("positions_path", e.target.value)} placeholder="week04/code/eval_positions.yaml" />
          </Field>
        </div>
      </div>
      {create.error && <Callout tone="bad" className="mt-3">{errorText(create.error)}</Callout>}
    </Dialog>
  );
}

function Runner({ id, onBack }: { id: string; onBack: () => void }) {
  const qc = useQueryClient();
  const { data: s } = useQuery({ queryKey: ["session", id], queryFn: () => api.get<EvalSession>(`/api/eval/sessions/${id}`), refetchInterval: 2000 });
  const [fa, setFa] = useState(false);
  const [notes, setNotes] = useState("");
  const [since, setSince] = useState(Date.now());
  const [, tick] = useState(0);
  useEffect(() => {
    const iv = setInterval(() => tick((x) => x + 1), 1000);
    return () => clearInterval(iv);
  }, []);
  const record = useMutation({
    mutationFn: (success: boolean) => api.post<EvalSession>(`/api/eval/sessions/${id}/trial`, { success, false_action: fa, notes }),
    onSuccess: (r) => {
      qc.setQueryData(["session", id], r);
      setFa(false);
      setNotes("");
      setSince(Date.now());
    },
  });
  const undo = useMutation({
    mutationFn: () => api.post<EvalSession>(`/api/eval/sessions/${id}/undo`),
    onSuccess: (r) => qc.setQueryData(["session", id], r),
  });
  const done = s ? s.done >= s.n : false;
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement)?.tagName === "TEXTAREA" || (e.target as HTMLElement)?.tagName === "INPUT" || done) return;
      const k = e.key.toLowerCase();
      if (k === "s") record.mutate(true);
      else if (k === "f") record.mutate(false);
      else if (k === "x") setFa((v) => !v);
      else if (k === "u") undo.mutate();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });
  if (!s) return <Loading />;
  const pos = s.positions[s.done];
  const elapsed = Math.round((Date.now() - since) / 1000);
  const row: CIRow = { key: s.id, label: s.policy, sub: `${s.task} · ${s.env}`, k: s.k, n: Math.max(1, s.done), rate: s.done ? s.k / s.done : 0, lo: s.ci[0], hi: s.ci[1] };
  return (
    <div className="space-y-4">
      <div className="flex items-center gap-2">
        <Button variant="ghost" size="sm" onClick={onBack}><ArrowLeft className="h-4 w-4" /> Sessions</Button>
        <div className="font-semibold">{s.policy}</div>
        <Badge>{s.task}</Badge>
        <Badge tone="accent">{s.env}</Badge>
        <span className="ml-auto font-mono text-[12px] text-muted">{s.csv_path}</span>
      </div>
      <div className="grid gap-4 lg:grid-cols-[1fr_380px]">
        <Card className="p-5">
          {done ? (
            <EmptyState icon={<CheckCircle2 className="text-good" />} title={`Session complete — ${s.k}/${s.n} successes`}>
              {pct(s.k / s.n)} (95% Wilson CI {pct(s.ci[0])}–{pct(s.ci[1])}). All {s.n} trials are in the CSV. Compare policies in the Compare tab.
            </EmptyState>
          ) : (
            <div className="space-y-5">
              <div className="flex items-end justify-between">
                <div>
                  <div className="text-[13px] text-ink2">Trial</div>
                  <div className="text-[44px] font-semibold leading-none tabular">
                    {s.done + 1}
                    <span className="text-[22px] text-muted"> / {s.n}</span>
                  </div>
                </div>
                <div className="text-right text-[13px] text-ink2">
                  <Timer className="mr-1 inline h-4 w-4" />
                  <span className="tabular">{Math.floor(elapsed / 60)}:{String(elapsed % 60).padStart(2, "0")}</span> since last
                </div>
              </div>
              {pos && (
                <div className="flex items-center gap-3 rounded-lg border border-line p-3">
                  {pos.photo && <img src={fileUrl(pos.photo)} alt="" className="h-20 w-28 rounded object-cover" />}
                  <div>
                    <div className="text-[12px] text-muted">Start position</div>
                    <div className="font-semibold">{pos.label}</div>
                  </div>
                </div>
              )}
              <div className="grid grid-cols-2 gap-3">
                <Button className="h-24 justify-center rounded-xl text-[20px] bg-good text-white hover:bg-good/90" onClick={() => record.mutate(true)} loading={record.isPending}>
                  <CheckCircle2 className="h-6 w-6" /> Success <Kbd>S</Kbd>
                </Button>
                <Button className="h-24 justify-center rounded-xl text-[20px]" variant="danger" onClick={() => record.mutate(false)} loading={record.isPending}>
                  <XCircle className="h-6 w-6" /> Fail <Kbd>F</Kbd>
                </Button>
              </div>
              <div className="flex flex-wrap items-center gap-4">
                <Switch checked={fa} onCheckedChange={setFa} label={<>False action (unintended motion) <Kbd>X</Kbd></>} />
                <Button variant="ghost" size="sm" onClick={() => undo.mutate()} disabled={!s.can_undo}>
                  <Undo2 className="h-3.5 w-3.5" /> Undo last (10 s) <Kbd>U</Kbd>
                </Button>
              </div>
              <Textarea rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Notes for this trial — failure type, regrasp, aborted by safety stop…" />
              {(record.error || undo.error) && <Callout tone="bad">{errorText(record.error || undo.error)}</Callout>}
            </div>
          )}
        </Card>
        <div className="space-y-3">
          <Card className="p-4">
            <div className="mb-2 text-[13px] font-semibold">Live success rate</div>
            {s.done ? <CIForest rows={[row]} compact /> : <div className="text-[13px] text-muted">Appears after the first trial.</div>}
            <Progress value={s.done} max={s.n} className="mt-3" />
            <div className="mt-1 text-[12px] text-muted tabular">{s.done}/{s.n} trials · {s.false_actions} false action{s.false_actions === 1 ? "" : "s"}</div>
          </Card>
          <Card className="max-h-[360px] overflow-auto">
            <CardHeader title="Trials" />
            <div className="px-2 pb-2">
              {[...(s.trials ?? [])].reverse().map((t) => (
                <div key={t.trial} className="flex items-center gap-2 rounded px-2 py-1 text-[12.5px]">
                  <span className="w-8 tabular text-muted">#{t.trial + 1}</span>
                  {t.success ? <CheckCircle2 className="h-4 w-4 text-good" /> : <XCircle className="h-4 w-4 text-bad" />}
                  <span>{t.success ? "success" : "fail"}</span>
                  {!!t.false_action && <Badge tone="serious">false action</Badge>}
                  <span className="truncate text-ink2">{t.notes}</span>
                </div>
              ))}
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}

function Sessions() {
  const [sp, setSp] = useSearchParams();
  const sid = sp.get("session");
  const [open, setOpen] = useState(false);
  const qc = useQueryClient();
  const list = useQuery({ queryKey: ["sessions"], queryFn: () => api.get<{ sessions: EvalSession[] }>("/api/eval/sessions") });
  if (sid) return <Runner id={sid} onBack={() => { setSp({ tab: "sessions" }); qc.invalidateQueries({ queryKey: ["sessions"] }); }} />;
  const sessions = list.data?.sessions ?? [];
  return (
    <div className="space-y-3">
      <div className="flex justify-end">
        <Button variant="primary" onClick={() => setOpen(true)}><Plus className="h-4 w-4" /> New session</Button>
      </div>
      {!sessions.length ? (
        <Card>
          <EmptyState icon={<FlaskConical />} title="No evaluation sessions yet" action={<Button variant="primary" onClick={() => setOpen(true)}>New session</Button>}>
            A session fixes the policy, task, environment and number of trials in advance, then logs every trial to the week's <code>results/trials.csv</code>.
          </EmptyState>
        </Card>
      ) : (
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {sessions.map((s) => (
            <button key={s.id} onClick={() => setSp({ tab: "sessions", session: s.id })} className="text-left">
              <Card className="p-4 transition-colors hover:border-accent/40">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="font-semibold">{s.policy}</div>
                    <div className="text-[12.5px] text-ink2">{s.task} · {s.env} · Week {s.week}</div>
                  </div>
                  {s.done >= s.n ? <Badge tone="good">complete</Badge> : <Badge tone="accent">{s.done}/{s.n}</Badge>}
                </div>
                <Progress value={s.done} max={s.n} className="mt-3" />
                <div className="mt-2 flex justify-between text-[12px] text-ink2 tabular">
                  <span>{s.done ? `${s.k}/${s.done} · ${pct(s.k / s.done)} [${pct(s.ci[0])}, ${pct(s.ci[1])}]` : "not started"}</span>
                  <span className="text-muted">{relTime(s.created)}</span>
                </div>
              </Card>
            </button>
          ))}
        </div>
      )}
      <NewSession open={open} onOpenChange={setOpen} onCreated={(s) => { qc.invalidateQueries({ queryKey: ["sessions"] }); setSp({ tab: "sessions", session: s.id }); }} />
    </div>
  );
}

// ---------- results & compare ------------------------------------------------------------------------
function LogPicker({ logs, sel, setSel }: { logs: Log[]; sel: string[]; setSel: (s: string[]) => void }) {
  if (!logs.length)
    return <div className="text-[13px] text-muted">No trial logs yet. Run a session, or put <code>trials.csv</code> files in <code>weekNN/results/</code>.</div>;
  return (
    <div className="flex flex-wrap gap-1.5">
      {logs.map((l) => (
        <button
          key={l.path}
          onClick={() => setSel(sel.includes(l.path) ? sel.filter((x) => x !== l.path) : [...sel, l.path])}
          className={cn("rounded-full border px-2.5 py-1 text-[12px]", sel.includes(l.path) ? "border-accent bg-accent-soft text-accent" : "border-line text-ink2 hover:bg-ink/[0.04]")}
        >
          <span className="font-mono">{l.path}</span> <span className="text-muted">({l.rows})</span>
        </button>
      ))}
    </div>
  );
}

function useLogs() {
  const logs = useQuery({ queryKey: ["eval-logs"], queryFn: () => api.get<{ logs: Log[] }>("/api/eval/logs") });
  const [sel, setSel] = useState<string[]>([]);
  useEffect(() => {
    if (logs.data && !sel.length) setSel(logs.data.logs.filter((l) => l.rows).map((l) => l.path));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [logs.data]);
  return { logs: logs.data?.logs ?? [], sel, setSel };
}

function Results() {
  const { logs, sel, setSel } = useLogs();
  const [metric, setMetric] = useState("success");
  const sum = useQuery({
    queryKey: ["eval-summary", sel, metric],
    queryFn: () => api.get<{ rows: SummaryRow[]; policies: string[] }>("/api/eval/summary", { paths: sel, metric }),
    enabled: sel.length > 0,
  });
  const color = useMemo(() => new Map((sum.data?.policies ?? []).map((p, i) => [p, i])), [sum.data]);
  const groups = useMemo(() => {
    const g = new Map<string, SummaryRow[]>();
    (sum.data?.rows ?? []).forEach((r) => g.set(`${r.task} · ${r.env}`, [...(g.get(`${r.task} · ${r.env}`) ?? []), r]));
    return [...g.entries()];
  }, [sum.data]);
  return (
    <div className="space-y-4">
      <Card className="space-y-3 p-4">
        <LogPicker logs={logs} sel={sel} setSel={setSel} />
        <div className="flex items-center gap-2 text-[13px]">
          Metric
          <Select value={metric} onChange={(e) => setMetric(e.target.value)} className="h-8">
            <option value="success">success rate</option>
            <option value="false_action">false-action rate</option>
          </Select>
        </div>
      </Card>
      {sum.error && <Callout tone="bad">{errorText(sum.error)}</Callout>}
      {groups.map(([g, rows]) => (
        <Card key={g} className="p-4">
          <div className="mb-2 font-semibold">{g}</div>
          <CIForest rows={rows.map((r) => ({ key: r.policy, label: r.policy, k: r.k, n: r.n, rate: r.rate, lo: r.lo, hi: r.hi, colorIndex: color.get(r.policy) }))} />
          <div className="mt-2 text-[11.5px] text-muted">Dots: {metric === "success" ? "success" : "false-action"} rate. Bars: 95% Wilson confidence interval. Hover a row for exact values.</div>
        </Card>
      ))}
    </div>
  );
}

function Compare() {
  const { logs, sel, setSel } = useLogs();
  const sum = useQuery({ queryKey: ["eval-summary", sel, "success"], queryFn: () => api.get<{ policies: string[] }>("/api/eval/summary", { paths: sel }), enabled: sel.length > 0 });
  const pols = sum.data?.policies ?? [];
  const [a, setA] = useState("");
  const [b, setB] = useState("");
  const [metric, setMetric] = useState("success");
  const [out, setOut] = useState("");
  const askTutor = useStudio((s) => s.askTutor);
  useEffect(() => {
    if (pols.length >= 2 && (!a || !b)) {
      setA(pols[0]);
      setB(pols[1]);
    }
  }, [pols, a, b]);
  const cmp = useQuery({
    queryKey: ["eval-compare", sel, a, b, metric],
    queryFn: () => api.get<{ rows: CompareRow[] }>("/api/eval/compare", { paths: sel, a, b, metric }),
    enabled: !!a && !!b && a !== b && sel.length > 0,
  });
  const exp = useMutation({ mutationFn: () => api.post<{ path: string }>("/api/eval/export", { paths: sel, a, b, out, metric }) });
  return (
    <div className="space-y-4">
      <Card className="space-y-3 p-4">
        <LogPicker logs={logs} sel={sel} setSel={setSel} />
        <div className="flex flex-wrap items-center gap-2 text-[13px]">
          <Select value={a} onChange={(e) => setA(e.target.value)}>{pols.map((p) => <option key={p}>{p}</option>)}</Select>
          vs
          <Select value={b} onChange={(e) => setB(e.target.value)}>{pols.map((p) => <option key={p}>{p}</option>)}</Select>
          <Select value={metric} onChange={(e) => setMetric(e.target.value)}>
            <option value="success">success</option>
            <option value="false_action">false action</option>
          </Select>
        </div>
      </Card>
      {pols.length < 2 && <Callout tone="info">Comparisons need trials from at least two policies in the selected logs.</Callout>}
      {cmp.data?.rows.map((r) => {
        const excludes0 = r.bootstrap[0] > 0 || r.bootstrap[1] < 0;
        const x = (v: number) => `${((v + 1) / 2) * 100}%`;
        return (
          <Card key={`${r.task}-${r.env}`} className="p-4 space-y-3">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-semibold">{r.task} · {r.env}</span>
              <Badge tone="accent">{r.paired ? "paired · McNemar" : "independent · Fisher"}</Badge>
              <Badge tone={excludes0 ? "good" : "neutral"}>{excludes0 ? "CI excludes 0" : "no detectable difference at this n"}</Badge>
            </div>
            <div className="grid gap-3 sm:grid-cols-4 text-[13px]">
              <div><div className="text-ink2">{r.a}</div><div className="text-[20px] font-semibold tabular">{r.ka}/{r.na}</div></div>
              <div><div className="text-ink2">{r.b}</div><div className="text-[20px] font-semibold tabular">{r.kb}/{r.nb}</div></div>
              <div><div className="text-ink2">Difference ({r.a} − {r.b})</div><div className="text-[20px] font-semibold tabular">{r.diff >= 0 ? "+" : ""}{pct(r.diff)}</div></div>
              <div><div className="text-ink2">Cohen's h · p</div><div className="text-[20px] font-semibold tabular">{r.h.toFixed(2)} <span className="text-[13px] font-normal text-ink2">({r.h_label}) · p = {r.p.toFixed(3)}</span></div></div>
            </div>
            {/* difference on a −100…+100 % track */}
            <div className="relative h-10">
              <div className="absolute inset-x-0 top-1/2 h-px bg-line" />
              <div className="absolute top-1 bottom-1 w-px bg-ink/40" style={{ left: "50%" }} />
              <div className="absolute top-[13px] h-[2px] rounded" style={{ left: x(r.newcombe[0]), width: `${((r.newcombe[1] - r.newcombe[0]) / 2) * 100}%`, background: "var(--series-2)" }} title={`Newcombe ${pct(r.newcombe[0])} to ${pct(r.newcombe[1])}`} />
              <div className="absolute top-[24px] h-[2px] rounded" style={{ left: x(r.bootstrap[0]), width: `${((r.bootstrap[1] - r.bootstrap[0]) / 2) * 100}%`, background: "var(--series-1)" }} title={`bootstrap ${pct(r.bootstrap[0])} to ${pct(r.bootstrap[1])}`} />
              <div className="absolute top-1/2 h-3 w-3 -translate-x-1/2 -translate-y-1/2 rounded-full bg-ink ring-2 ring-surface" style={{ left: x(r.diff) }} />
              <span className="absolute bottom-[-4px] left-0 text-[10.5px] text-muted">−100%</span>
              <span className="absolute bottom-[-4px] left-1/2 -translate-x-1/2 text-[10.5px] text-muted">0</span>
              <span className="absolute bottom-[-4px] right-0 text-[10.5px] text-muted">+100%</span>
            </div>
            <div className="flex flex-wrap gap-4 text-[12px] text-ink2">
              <span className="inline-flex items-center gap-1.5"><span className="h-[2px] w-4" style={{ background: "var(--series-2)" }} /> Newcombe 95% CI [{pct(r.newcombe[0])}, {pct(r.newcombe[1])}]{r.paired ? " (unpaired)" : ""}</span>
              <span className="inline-flex items-center gap-1.5"><span className="h-[2px] w-4" style={{ background: "var(--series-1)" }} /> bootstrap 95% CI [{pct(r.bootstrap[0])}, {pct(r.bootstrap[1])}]</span>
            </div>
          </Card>
        );
      })}
      {!!cmp.data?.rows.length && (
        <Card className="flex flex-wrap items-end gap-2 p-4">
          <Field label="Export comparison report to">
            <Input value={out} onChange={(e) => setOut(e.target.value)} placeholder="week08/results/comparison.md" className="w-80" />
          </Field>
          <Button onClick={() => exp.mutate()} disabled={!out.trim()} loading={exp.isPending}><Download className="h-4 w-4" /> Export</Button>
          <Button variant="outline" onClick={() => askTutor({ question: `Help me write the interpretation of ${a} vs ${b}: what can and can't I conclude at this n?`, context: { extra: JSON.stringify(cmp.data?.rows) } })}>
            Ask tutor to interpret
          </Button>
          {exp.data && <span className="text-[12.5px] text-good">Written to {exp.data.path}</span>}
          {exp.error && <Callout tone="bad">{errorText(exp.error)}</Callout>}
        </Card>
      )}
    </div>
  );
}

// ---------- preflight -----------------------------------------------------------------------------------
function Preflight() {
  const [path, setPath] = useState("configs");
  const [strict, setStrict] = useState(false);
  const run = useMutation({
    mutationFn: () => api.post<{ path: string; findings: { path: string; line: number; rule: string; severity: string; message: string; text: string }[]; errors: number; review: number }>("/api/eval/preflight", { path, strict }),
  });
  const gpu = useMutation({ mutationFn: () => api.get<{ lines: string[] }>("/api/eval/gpu") });
  const r = run.data;
  return (
    <div className="space-y-4">
      <Card className="p-4 space-y-3">
        <div className="text-[13px] text-ink2">
          The remote GPU is a <b>Tesla V100 (sm_70)</b>: no native bf16 (use fp16 + GradScaler) and no FlashAttention 2 (use SDPA or eager). Point this at a cloned training repo or config folder before launching a job.
        </div>
        <div className="flex flex-wrap items-end gap-2">
          <Field label="Repo or config folder (absolute, or relative to this repo)">
            <Input value={path} onChange={(e) => setPath(e.target.value)} className="w-[420px] max-w-full font-mono" />
          </Field>
          <Switch checked={strict} onCheckedChange={setStrict} label="Strict (treat .py findings as errors)" />
          <Button variant="primary" onClick={() => run.mutate()} loading={run.isPending}><ShieldCheck className="h-4 w-4" /> Run preflight</Button>
          <Button variant="ghost" onClick={() => gpu.mutate()} loading={gpu.isPending}><Cpu className="h-4 w-4" /> Local GPU report</Button>
        </div>
      </Card>
      {run.error && <Callout tone="bad">{errorText(run.error)}</Callout>}
      {gpu.data && <Card className="p-4"><pre className="font-mono text-[12px] whitespace-pre-wrap">{gpu.data.lines.join("\n")}</pre></Card>}
      {r && (
        <Card>
          <CardHeader
            title={r.errors ? `${r.errors} error${r.errors === 1 ? "" : "s"} — fix before launching` : "No blocking errors"}
            subtitle={`${r.review} review item(s) · ${r.path}`}
            icon={r.errors ? <FileWarning className="h-4 w-4 text-bad" /> : <ShieldCheck className="h-4 w-4 text-good" />}
          />
          {!r.findings.length ? (
            <EmptyState icon={<Zap />} title="Clean">No bf16 / FlashAttention-2 / TF32 patterns found.</EmptyState>
          ) : (
            <div className="max-h-[480px] overflow-auto border-t border-line">
              {r.findings.map((f, i) => (
                <div key={i} className="flex items-start gap-3 border-b border-line/60 px-4 py-2 text-[12.5px]">
                  <Badge tone={f.severity === "ERROR" ? "bad" : f.severity === "REVIEW" ? "warn" : "neutral"}>{f.severity}</Badge>
                  <div className="min-w-0">
                    <div className="font-mono text-[12px] text-ink2 break-all">{f.path}:{f.line} · [{f.rule}]</div>
                    <div>{f.message}</div>
                    <code className="block truncate text-[11.5px] text-muted">{f.text}</code>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      )}
    </div>
  );
}

export default function EvalPage() {
  const [sp, setSp] = useSearchParams();
  const tab = sp.get("tab") ?? "sessions";
  return (
    <div className="mx-auto max-w-[1280px] px-6 py-5">
      <div className="mb-3 flex items-center gap-3">
        <h1 className="text-[22px] font-semibold tracking-tight">Evaluation</h1>
      </div>
      <Tabs value={tab} onValueChange={(v) => setSp({ tab: v }, { replace: true })}>
        <TabsList className="mb-4">
          <TabsTrigger value="sessions">Trial sessions</TabsTrigger>
          <TabsTrigger value="results">Results</TabsTrigger>
          <TabsTrigger value="compare">Compare</TabsTrigger>
          <TabsTrigger value="preflight">V100 preflight</TabsTrigger>
        </TabsList>
        <TabsContent value="sessions"><Sessions /></TabsContent>
        <TabsContent value="results"><Results /></TabsContent>
        <TabsContent value="compare"><Compare /></TabsContent>
        <TabsContent value="preflight"><Preflight /></TabsContent>
      </Tabs>
    </div>
  );
}
