// Week 1 E6: capture joint readings, enter measured tool position in frame M, validate FK → artifact.
import { useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Beaker, CheckCircle2, Crosshair, FlaskConical, MessageCircleQuestion, Ruler, Save, Trash2 } from "lucide-react";
import { api, errorText, fileUrl } from "@/lib/api";
import { useStudio } from "@/lib/store";
import { Badge, Button, Callout, Card, CardHeader, EmptyState, Input, Progress, Switch, Tip } from "@/components/ui";
import { Markdown } from "@/components/Markdown";
import { PoseErrorBars } from "@/components/charts";

interface Capture {
  q_deg: Record<string, number>;
  q_rad: number[];
  pred_ref_mm: number[];
  pred_user_mm: number[] | null;
  user_error: string | null;
}

interface PoseRow {
  pose_id: string;
  x_mm: string;
  y_mm: string;
  z_mm: string;
  note: string;
  err_ref_mm: number;
  err_user_mm: number | null;
}

interface Validation {
  ok: boolean;
  stdout: string;
  stderr: string;
  summary_md: string | null;
  plot: string | null;
}

const J = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll"];
const SHORT: Record<string, string> = { shoulder_pan: "pan", shoulder_lift: "lift", elbow_flex: "elbow", wrist_flex: "wrist", wrist_roll: "roll" };

export function PoseRecorder() {
  const qc = useQueryClient();
  const robot = useStudio((s) => s.robot);
  const askTutor = useStudio((s) => s.askTutor);
  const poses = useQuery({ queryKey: ["poses"], queryFn: () => api.get<{ path: string; poses: PoseRow[]; user_fk_error: string | null }>("/api/poses") });
  const [cap, setCap] = useState<Capture | null>(null);
  const [xyz, setXyz] = useState(["", "", ""]);
  const [note, setNote] = useState("");
  const [fit, setFit] = useState(true);
  const [useRef, setUseRef] = useState(false);
  const [val, setVal] = useState<Validation | null>(null);

  const capture = useMutation({ mutationFn: () => api.post<Capture>("/api/poses/capture"), onSuccess: (c) => { setCap(c); setXyz(["", "", ""]); } });
  const save = useMutation({
    mutationFn: () => api.post("/api/poses", { q_deg: cap!.q_deg, xyz_mm: xyz.map(Number), note }),
    onSuccess: () => {
      setCap(null);
      setNote("");
      qc.invalidateQueries({ queryKey: ["poses"] });
    },
  });
  const del = useMutation({ mutationFn: (id: string) => api.del(`/api/poses/${id}`), onSuccess: () => qc.invalidateQueries({ queryKey: ["poses"] }) });
  const validate = useMutation({
    mutationFn: (dry: boolean) => api.post<Validation>("/api/poses/validate", { fit_frame: fit, use_reference: useRef || dry, dry_run: dry }),
    onSuccess: (v) => {
      setVal(v);
      qc.invalidateQueries();
    },
  });
  const dry = useMutation({ mutationFn: async () => { await api.post("/api/poses/dry-run-data"); return validate.mutateAsync(true); } });

  const rows = poses.data?.poses ?? [];
  const hasUser = rows.some((r) => r.err_user_mm != null);
  const chart = rows.map((r) => ({ id: r.pose_id, err: (hasUser ? r.err_user_mm : r.err_ref_mm) ?? 0 }));
  const valid = xyz.every((v) => v.trim() !== "" && !Number.isNaN(Number(v)));
  const connected = robot?.connected;

  return (
    <div className="grid gap-4 xl:grid-cols-[400px_1fr]">
      <div className="space-y-3">
        <Card>
          <CardHeader title="Record a pose" subtitle="Week 1 · E6 — FK validation on the real arm" icon={<Crosshair className="h-4 w-4" />} />
          <div className="space-y-3 px-4 pb-4">
            {!connected ? (
              <Callout tone="info" title="Connect the arm first">
                Use the <Link className="text-accent underline" to="/robot">3D twin tab</Link> to connect the real SO-101 (or the simulated arm to practise).
              </Callout>
            ) : (
              <>
                <ol className="list-decimal space-y-1 pl-5 text-[13px] text-ink2">
                  <li>Torque <b>off</b>, place the tool point on a grid mark (or a block of known height).</li>
                  <li>Press <b>Capture</b> — 5 readings are averaged.</li>
                  <li>Type the measured x, y, z in <b>frame M</b> (mm), then <b>Save</b>.</li>
                </ol>
                {robot?.torque && <Callout tone="warn">Torque is on — turn it off to pose the arm by hand.</Callout>}
                <Button variant="primary" className="w-full justify-center" onClick={() => capture.mutate()} loading={capture.isPending}>
                  <Crosshair className="h-4 w-4" /> Capture joint readings
                </Button>
              </>
            )}
            {capture.error && <Callout tone="bad">{errorText(capture.error)}</Callout>}
            {cap && (
              <div className="space-y-3 rounded-lg border border-line p-3">
                <div className="grid grid-cols-5 gap-1 text-center text-[11px]">
                  {J.map((j) => (
                    <div key={j}>
                      <div className="text-muted truncate">{SHORT[j]}</div>
                      <div className="tabular font-medium">{cap.q_deg[j].toFixed(1)}°</div>
                    </div>
                  ))}
                </div>
                <div className="text-[12px] text-ink2">
                  Predicted (reference FK): <span className="tabular font-medium text-ink">{cap.pred_ref_mm.map((v) => v.toFixed(1)).join(", ")}</span> mm
                  <br />
                  Predicted (your FK):{" "}
                  {cap.pred_user_mm ? <span className="tabular font-medium text-ink">{cap.pred_user_mm.map((v) => v.toFixed(1)).join(", ")}</span> : <span className="text-muted">not available yet</span>}
                </div>
                <div className="grid grid-cols-3 gap-1.5">
                  {["x", "y", "z"].map((a, i) => (
                    <label key={a} className="text-[12px] text-ink2">
                      {a} [mm]
                      <Input
                        value={xyz[i]}
                        onChange={(e) => setXyz(xyz.map((v, k) => (k === i ? e.target.value : v)))}
                        inputMode="decimal"
                        className="tabular"
                        autoFocus={i === 0}
                      />
                    </label>
                  ))}
                </div>
                {valid && (
                  <div className="text-[12px] text-ink2">
                    Error vs reference now:{" "}
                    <b className="tabular text-ink">
                      {Math.hypot(...cap.pred_ref_mm.map((p, i) => p - Number(xyz[i]))).toFixed(1)} mm
                    </b>
                  </div>
                )}
                <Input value={note} onChange={(e) => setNote(e.target.value)} placeholder="note (optional) — e.g. wrist flexed, on 50 mm block" />
                <Button variant="primary" className="w-full justify-center" disabled={!valid} onClick={() => save.mutate()} loading={save.isPending}>
                  <Save className="h-4 w-4" /> Save pose
                </Button>
                {save.error && <Callout tone="bad">{errorText(save.error)}</Callout>}
              </div>
            )}
          </div>
        </Card>
        <Card>
          <CardHeader title="Validate" subtitle="Runs week01/code/validate_fk.py" icon={<FlaskConical className="h-4 w-4" />} />
          <div className="space-y-3 px-4 pb-4">
            <div className="flex items-center justify-between text-[13px]">
              <span>{rows.length} / 10 poses</span>
              {rows.length >= 10 ? <Badge tone="good"><CheckCircle2 className="h-3 w-3" /> enough</Badge> : <Badge>need ≥ 10</Badge>}
            </div>
            <Progress value={Math.min(rows.length, 10)} max={10} tone={rows.length >= 10 ? "good" : "accent"} />
            <div className="space-y-2">
              <Switch checked={fit} onCheckedChange={setFit} label="Fit grid placement (x, y, z, yaw)" />
              <Tip content="Use the reference FK instead of your fk.py — to check the pipeline before your FK works.">
                <span className="block"><Switch checked={useRef} onCheckedChange={setUseRef} label="Use reference FK" /></span>
              </Tip>
            </div>
            <Button variant="primary" className="w-full justify-center" onClick={() => validate.mutate(false)} loading={validate.isPending && !dry.isPending} disabled={!rows.length}>
              <Ruler className="h-4 w-4" /> Validate FK → artifact
            </Button>
            <Button variant="ghost" size="sm" className="w-full justify-center" onClick={() => dry.mutate()} loading={dry.isPending}>
              <Beaker className="h-3.5 w-3.5" /> Try the pipeline on synthetic data
            </Button>
            {(validate.error || dry.error) && <Callout tone="bad">{errorText(validate.error || dry.error)}</Callout>}
          </div>
        </Card>
      </div>

      <div className="space-y-3 min-w-0">
        <Card>
          <CardHeader
            title="Recorded poses"
            subtitle={<span className="font-mono">{poses.data?.path}</span>}
            actions={
              <Button size="sm" variant="outline" onClick={() => askTutor({ question: "Look at my recorded poses and errors. Is the error mostly a fixture bias (grid placement) or a model error (joint sign/offset, link length)? What should I check first?", context: { week: 1, exercise: "E6", include_robot: true, extra: JSON.stringify(rows.slice(0, 40)) } })}>
                <MessageCircleQuestion className="h-3.5 w-3.5" /> Diagnose
              </Button>
            }
          />
          {!rows.length ? (
            <EmptyState icon={<Crosshair />} title="No poses yet">Capture ≥ 10 well-spread poses: near/far, left/right, low/high, wrist flexed.</EmptyState>
          ) : (
            <>
              <div className="px-3">
                <div className="px-1 text-[12px] text-ink2">Tool position error per pose ({hasUser ? "your FK" : "reference FK — your FK isn't working yet"})</div>
                <PoseErrorBars data={chart} />
              </div>
              <div className="max-h-80 overflow-auto border-t border-line">
                <table className="w-full text-[12.5px]">
                  <thead className="sticky top-0 bg-raised text-ink2">
                    <tr>
                      {["#", "x", "y", "z", "err (ref)", "err (yours)", "note", ""].map((h) => (
                        <th key={h} className="border-b border-line px-2.5 py-1.5 text-left font-semibold">{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((r) => (
                      <tr key={r.pose_id} className="group hover:bg-ink/[0.03]">
                        <td className="px-2.5 py-1 tabular">{r.pose_id}</td>
                        <td className="px-2.5 py-1 tabular">{r.x_mm}</td>
                        <td className="px-2.5 py-1 tabular">{r.y_mm}</td>
                        <td className="px-2.5 py-1 tabular">{r.z_mm}</td>
                        <td className="px-2.5 py-1 tabular">{r.err_ref_mm.toFixed(1)} mm</td>
                        <td className="px-2.5 py-1 tabular">{r.err_user_mm != null ? `${r.err_user_mm.toFixed(1)} mm` : "–"}</td>
                        <td className="px-2.5 py-1 text-ink2 truncate max-w-[200px]">{r.note}</td>
                        <td className="px-2.5 py-1 text-right">
                          <button className="opacity-0 group-hover:opacity-100" onClick={() => confirm(`Delete pose ${r.pose_id}?`) && del.mutate(r.pose_id)} aria-label="Delete pose">
                            <Trash2 className="h-3.5 w-3.5 text-muted hover:text-bad" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </Card>
        {val && (
          <Card>
            <CardHeader title={val.ok ? "Validation result" : "Validation failed"} subtitle={val.ok ? "Written to week01/results/ (or results/dryrun/ for synthetic data)" : undefined} icon={val.ok ? <CheckCircle2 className="h-4 w-4 text-good" /> : undefined} />
            <div className="space-y-3 px-4 pb-4">
              {val.summary_md && <Markdown text={val.summary_md.replace(/!\[FK error\]\(fk_error\.png\)/, "")} />}
              {val.plot && <img src={fileUrl(val.plot) + `&v=${Date.now()}`} alt="FK error plot" className="rounded-lg border border-line" />}
              {!val.ok && <pre className="max-h-64 overflow-auto rounded-lg bg-ink/[0.04] p-2.5 font-mono text-[11.5px] whitespace-pre-wrap">{val.stderr || val.stdout}</pre>}
              {val.ok && <Link to="/week/1?tab=overview" className="text-[13px] text-accent hover:underline">Go to Week 1 to mark the artifact done →</Link>}
            </div>
          </Card>
        )}
      </div>
    </div>
  );
}
