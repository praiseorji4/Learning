import { useMemo, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, ChevronDown, ChevronRight, CircleDashed, Eye, MessageCircleQuestion, Play, Square, Terminal, XCircle, AlertOctagon, SkipForward } from "lucide-react";
import { api, errorText } from "@/lib/api";
import { useStudio } from "@/lib/store";
import type { TestResult, TestRunSummary } from "@/lib/types";
import { basename, cn, relTime } from "@/lib/utils";
import { useTopic } from "@/lib/ws";
import { Badge, Button, Callout, Card, EmptyState, Switch, Tip } from "@/components/ui";
import { PassSparkline } from "@/components/charts";

const KIND: Record<TestResult["kind"], { icon: JSX.Element; label: string; tone: "good" | "neutral" | "bad" | "warn" | "accent" }> = {
  pass: { icon: <CheckCircle2 className="h-4 w-4 text-good" />, label: "pass", tone: "good" },
  todo: { icon: <CircleDashed className="h-4 w-4 text-ink2" />, label: "not started", tone: "neutral" },
  fail: { icon: <XCircle className="h-4 w-4 text-bad" />, label: "fail", tone: "bad" },
  error: { icon: <AlertOctagon className="h-4 w-4 text-serious" />, label: "error", tone: "warn" },
  skip: { icon: <SkipForward className="h-4 w-4 text-muted" />, label: "skipped", tone: "neutral" },
};

function TestRow({ t, week }: { t: TestResult; week: number }) {
  const [open, setOpen] = useState(false);
  const askTutor = useStudio((s) => s.askTutor);
  const k = KIND[t.kind] ?? KIND.fail;
  const name = t.name.replace(/^test_/, "").replace(/_/g, " ");
  return (
    <div className="border-b border-line/70 last:border-0">
      <div className="flex items-start gap-2.5 px-3 py-2">
        <button className="mt-0.5" onClick={() => setOpen(!open)} aria-label={open ? "collapse" : "expand"} disabled={t.kind === "pass"}>
          {t.kind === "pass" ? <span className="block w-4" /> : open ? <ChevronDown className="h-4 w-4 text-muted" /> : <ChevronRight className="h-4 w-4 text-muted" />}
        </button>
        <div className="mt-0.5">{k.icon}</div>
        <div className="min-w-0 flex-1">
          <div className="text-[13px] font-medium">{name}</div>
          {t.kind !== "pass" && <div className={cn("text-[12.5px]", t.kind === "todo" ? "text-ink2" : "text-ink")}>{t.hint}</div>}
        </div>
        <Badge tone={k.tone}>{k.label}</Badge>
        {t.kind !== "pass" && t.kind !== "skip" && (
          <Tip content="Ask the tutor about this test">
            <Button
              size="icon"
              variant="ghost"
              aria-label="Ask tutor about this test"
              onClick={() =>
                askTutor({
                  question:
                    t.kind === "todo"
                      ? `I haven't started \`${t.name}\` yet. Give me a nudge on how to approach it (hints first).`
                      : `My test \`${t.name}\` fails: "${t.hint}". Help me find the mistake — hints first.`,
                  context: { week, include_tests: true, test_nodeid: t.nodeid },
                })
              }
            >
              <MessageCircleQuestion className="h-4 w-4" />
            </Button>
          </Tip>
        )}
      </div>
      {open && t.kind !== "pass" && (
        <pre className="mx-3 mb-2 max-h-72 overflow-auto rounded-lg border border-line bg-ink/[0.04] p-2.5 font-mono text-[11.5px] leading-snug whitespace-pre-wrap">
          {t.details || t.message}
        </pre>
      )}
    </div>
  );
}

export function TestPanel({ week, filter }: { week: number; filter?: string[] }) {
  const qc = useQueryClient();
  const [live, setLive] = useState<{ run_id: string; lines: string[]; running: boolean } | null>(null);
  const [showLog, setShowLog] = useState(false);
  const logRef = useRef<HTMLPreElement>(null);

  const latest = useQuery({
    queryKey: ["tests", "latest", week],
    queryFn: () => api.get<{ results: TestResult[]; last_run: TestRunSummary | null }>("/api/tests/latest", { week }),
  });
  const history = useQuery({
    queryKey: ["tests", "history", week],
    queryFn: () => api.get<{ runs: TestRunSummary[] }>("/api/tests/history", { week }),
  });
  const watch = useQuery({ queryKey: ["tests", "watch"], queryFn: () => api.get<{ weeks: number[] }>("/api/tests/watch") });
  const watching = watch.data?.weeks.includes(week) ?? false;

  const run = useMutation({
    mutationFn: (target?: string) => api.post<{ run_id: string; targets: string[] }>("/api/tests/run", { week, target }),
    onSuccess: (r) => setLive({ run_id: r.run_id, lines: [], running: r.targets.length > 0 }),
  });
  const setWatch = useMutation({
    mutationFn: (on: boolean) => api.post("/api/tests/watch", { week, on }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["tests", "watch"] }),
  });

  useTopic("tests", (d) => {
    if (d.week !== week) return;
    if (d.event === "start") setLive({ run_id: d.run_id, lines: [], running: true });
    else if (d.event === "line")
      setLive((l) => {
        if (!l || l.run_id !== d.run_id) return l ?? { run_id: d.run_id, lines: [d.line], running: true };
        const lines = [...l.lines, d.line].slice(-800);
        requestAnimationFrame(() => logRef.current?.scrollTo({ top: 1e9 }));
        return { ...l, lines };
      });
    else if (d.event === "done") setLive((l) => (l && l.run_id === d.run_id ? { ...l, running: false } : l));
  });

  const results = useMemo(() => {
    const r = latest.data?.results ?? [];
    return filter?.length ? r.filter((t) => filter.some((f) => t.nodeid.startsWith(f))) : r;
  }, [latest.data, filter]);
  const groups = useMemo(() => {
    const g = new Map<string, TestResult[]>();
    for (const t of results) {
      const f = t.nodeid.split("::")[0];
      g.set(f, [...(g.get(f) ?? []), t]);
    }
    return [...g.entries()];
  }, [results]);
  const passed = results.filter((t) => t.status === "passed").length;
  const running = live?.running ?? false;

  return (
    <Card>
      <div className="flex flex-wrap items-center gap-3 px-4 py-3 border-b border-line">
        <div className="min-w-0">
          <div className="font-semibold">Tests</div>
          <div className="text-[12.5px] text-ink2">
            {results.length ? (
              <>
                <span className="tabular font-medium text-ink">{passed}/{results.length}</span> passing
                {latest.data?.last_run && <> · last run {relTime(latest.data.last_run.finished)}</>}
              </>
            ) : (
              "Not run yet"
            )}
          </div>
        </div>
        <div className="w-36 hidden sm:block">{history.data && <PassSparkline runs={history.data.runs} />}</div>
        <div className="ml-auto flex items-center gap-3">
          <Tip content="Re-run this week's tests whenever you save a .py file in its code/ folder">
            <span>
              <Switch checked={watching} onCheckedChange={(v) => setWatch.mutate(v)} label={<span className="inline-flex items-center gap-1"><Eye className="h-3.5 w-3.5" /> Watch</span>} />
            </span>
          </Tip>
          <Button variant="ghost" size="sm" onClick={() => setShowLog(!showLog)} aria-pressed={showLog}>
            <Terminal className="h-3.5 w-3.5" /> Output
          </Button>
          {running ? (
            <Button variant="outline" onClick={() => live && api.post(`/api/tests/stop/${live.run_id}`)}>
              <Square className="h-3.5 w-3.5" /> Stop
            </Button>
          ) : (
            <Button variant="primary" onClick={() => run.mutate(undefined)} loading={run.isPending}>
              <Play className="h-3.5 w-3.5" /> Run tests
            </Button>
          )}
        </div>
      </div>
      {run.error && <Callout tone="bad" className="m-3">{errorText(run.error)}</Callout>}
      {running && (
        <div className="flex items-center gap-2 px-4 py-2 text-[12.5px] text-ink2 border-b border-line">
          <span className="h-2 w-2 rounded-full bg-accent animate-pulse2" /> Running pytest… {live?.lines.length ? `(${live.lines.length} lines)` : ""}
        </div>
      )}
      {showLog && (
        <pre ref={logRef} className="max-h-64 overflow-auto border-b border-line bg-ink/[0.035] px-4 py-2 font-mono text-[11.5px] leading-snug whitespace-pre-wrap">
          {live?.lines.join("\n") || "Run the tests to see pytest's output here."}
        </pre>
      )}
      {!results.length && !running ? (
        <EmptyState icon={<Play />} title="No results yet">
          Press <b>Run tests</b>. Failing tests are expected at first — each one tells you what to do next.
        </EmptyState>
      ) : (
        groups.map(([file, ts]) => (
          <div key={file}>
            <div className="flex items-center justify-between bg-ink/[0.025] px-4 py-1.5 text-[12px] text-ink2 border-b border-line">
              <span className="font-mono">{basename(file)}</span>
              <span className="flex items-center gap-2">
                <span className="tabular">
                  {ts.filter((t) => t.status === "passed").length}/{ts.length}
                </span>
                <button className="text-accent hover:underline" onClick={() => run.mutate(file)} disabled={running}>
                  run file
                </button>
              </span>
            </div>
            {ts.map((t) => (
              <TestRow key={t.nodeid} t={t} week={week} />
            ))}
          </div>
        ))
      )}
    </Card>
  );
}
