import { lazy, Suspense, useEffect, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft, ArrowRight, Bot, BookOpen, CheckCircle2, ChevronDown, Code2, ExternalLink, Eye, FileText, FlaskConical, GraduationCap,
  Film, Image as ImageIcon, Link2, ListChecks, MessageCircleQuestion, NotebookPen, Play, Sheet, Target, Video, XCircle,
} from "lucide-react";
import { api, errorText, fileUrl } from "@/lib/api";
import { useStudio } from "@/lib/store";
import type { Exercise, Material, WeekDetail } from "@/lib/types";
import { cn, fmtRange, relTime, weekDir } from "@/lib/utils";
import { Badge, Button, Callout, Card, CardHeader, Dialog, EmptyState, Field, Input, Loading, Select, StatusBadge, Tabs, TabsContent, TabsList, TabsTrigger, Textarea, Tip } from "@/components/ui";
import { Markdown } from "@/components/Markdown";
import { TestPanel } from "@/features/tests/TestPanel";
import { CsvTable } from "@/components/CsvTable";

const NotesWorkspace = lazy(() => import("@/features/notes/NotesWorkspace"));

function useRepoRoot() {
  const { data } = useQuery({ queryKey: ["system"], queryFn: () => api.get<{ repo_root: string }>("/api/system/info"), staleTime: Infinity });
  return data?.repo_root;
}

export function vscodeLink(root: string | undefined, rel: string) {
  return root ? `vscode://file/${(root + "/" + rel).replace(/\\/g, "/")}` : undefined;
}

// --- Overview ---------------------------------------------------------------------------------------
function CompleteDialog({ week, open, onOpenChange }: { week: number; open: boolean; onOpenChange: (o: boolean) => void }) {
  const qc = useQueryClient();
  const [result, setResult] = useState("");
  const [preview, setPreview] = useState<{ before: string; after: string } | null>(null);
  const prev = useMutation({
    mutationFn: () => api.post<{ before: string; after: string }>(`/api/weeks/${week}/complete`, { result, apply: false }),
    onSuccess: setPreview,
  });
  const apply = useMutation({
    mutationFn: () => api.post(`/api/weeks/${week}/complete`, { result, apply: true }),
    onSuccess: () => {
      qc.invalidateQueries();
      onOpenChange(false);
    },
  });
  return (
    <Dialog
      open={open}
      onOpenChange={onOpenChange}
      title={`Mark Week ${week} done`}
      description="This writes the Week row in PROGRESS.md (status, date and your headline result). You'll see the exact change first."
      footer={
        preview ? (
          <>
            <Button variant="ghost" onClick={() => setPreview(null)}>Back</Button>
            <Button variant="primary" onClick={() => apply.mutate()} loading={apply.isPending}>
              <CheckCircle2 className="h-4 w-4" /> Write to PROGRESS.md
            </Button>
          </>
        ) : (
          <Button variant="primary" onClick={() => prev.mutate()} loading={prev.isPending}>
            Preview change <ArrowRight className="h-4 w-4" />
          </Button>
        )
      }
    >
      {!preview ? (
        <Field label="Headline result" hint="e.g. mean 2.6 mm / max 5.0 mm after frame fit (n = 12)">
          <Input value={result} onChange={(e) => setResult(e.target.value)} placeholder="The number that proves the week's artifact" autoFocus />
        </Field>
      ) : (
        <div className="space-y-2 text-[12px] font-mono">
          <div className="rounded-md bg-bad/10 px-2 py-1.5 whitespace-pre-wrap break-all">- {preview.before}</div>
          <div className="rounded-md bg-good/10 px-2 py-1.5 whitespace-pre-wrap break-all">+ {preview.after}</div>
        </div>
      )}
      {(prev.error || apply.error) && <Callout tone="bad" className="mt-3">{errorText(prev.error || apply.error)}</Callout>}
    </Dialog>
  );
}

function Overview({ d }: { d: WeekDetail }) {
  const m = d.manifest;
  const qc = useQueryClient();
  const [doneOpen, setDoneOpen] = useState(false);
  const [readmeOpen, setReadmeOpen] = useState(false);
  const [blockers, setBlockers] = useState(d.summary.blockers ?? "");
  const setStatus = useMutation({
    mutationFn: (status: string) => api.put(`/api/weeks/${m.week}/status`, { status, blockers }),
    onSuccess: () => qc.invalidateQueries(),
  });
  const isDone = d.summary.status.toLowerCase() === "done";
  return (
    <div className="grid gap-4 lg:grid-cols-3">
      <div className="lg:col-span-2 space-y-4">
        {m.week === 1 && (
          <Card className="flex flex-wrap items-center gap-4 border-accent/40 bg-accent-soft/40 p-4">
            <GraduationCap className="h-6 w-6 text-accent" />
            <div className="min-w-0 flex-1">
              <div className="font-semibold">Start here: the 8 CS223A lessons</div>
              <div className="text-[13px] text-ink2">Frames → rotations → 4×4 transforms → planar FK, picture first. Do lessons 1–7 before E1–E3, and lesson 8 before E4b.</div>
            </div>
            <Link to="/lessons"><Button variant="primary">Open lessons <ArrowRight className="h-4 w-4" /></Button></Link>
          </Card>
        )}
        <Card>
          <CardHeader title="Objectives" icon={<Target className="h-4 w-4" />} />
          <ul className="px-4 pb-4 space-y-2">
            {m.objectives.map((o, i) => (
              <li key={i} className="flex gap-2.5 text-[13.5px]">
                <span className="mt-[3px] grid h-4 w-4 shrink-0 place-items-center rounded-full bg-accent-soft text-[10px] font-semibold text-accent">{i + 1}</span>
                <span>{o}</span>
              </li>
            ))}
          </ul>
        </Card>
        <Card>
          <button className="flex w-full items-center gap-2 px-4 py-3 text-left" onClick={() => setReadmeOpen(!readmeOpen)} aria-expanded={readmeOpen}>
            <FileText className="h-4 w-4 text-ink2" />
            <span className="font-semibold flex-1">Full week README</span>
            <ChevronDown className={cn("h-4 w-4 text-muted transition-transform", readmeOpen && "rotate-180")} />
          </button>
          {readmeOpen && (
            <div className="border-t border-line px-5 py-4">
              <Markdown text={d.readme} baseDir={weekDir(m.week)} />
            </div>
          )}
        </Card>
      </div>
      <div className="space-y-4">
        <Card>
          <CardHeader title="The artifact" subtitle="Every week ends with one concrete artifact" icon={<GraduationCap className="h-4 w-4" />} />
          <div className="px-4 pb-4 space-y-3">
            <p className="text-[13px]">{m.artifact.description}</p>
            <ul className="space-y-1.5">
              {d.summary.artifacts.map((a) => (
                <li key={a.pattern} className="flex items-center gap-2 text-[12.5px]">
                  {a.present ? <CheckCircle2 className="h-4 w-4 text-good" /> : <XCircle className="h-4 w-4 text-muted" />}
                  <span className="font-mono">{a.pattern}</span>
                  <span className="ml-auto text-[11.5px] text-muted">{a.present ? "present" : "missing"}</span>
                </li>
              ))}
              {m.artifact.tests.map((t) => (
                <li key={t} className="flex items-center gap-2 text-[12.5px]">
                  <Code2 className="h-4 w-4 text-ink2" />
                  <span className="font-mono truncate">{t.split("/").pop()}</span>
                  <span className="ml-auto text-[11.5px] text-muted">must pass</span>
                </li>
              ))}
            </ul>
            {isDone ? (
              <Callout tone="good" title={`Done on ${d.summary.done_on}`}>{d.summary.result}</Callout>
            ) : d.completion.ok ? (
              <Button variant="primary" className="w-full justify-center" onClick={() => setDoneOpen(true)}>
                <CheckCircle2 className="h-4 w-4" /> Mark week done
              </Button>
            ) : (
              <Tip content={d.completion.reasons.join(" · ")}>
                <span className="block">
                  <Button variant="secondary" className="w-full justify-center" disabled>
                    Mark week done
                  </Button>
                </span>
              </Tip>
            )}
            {!isDone && !d.completion.ok && <div className="text-[12px] text-muted">{d.completion.reasons.join(" · ")}</div>}
          </div>
        </Card>
        <Card>
          <CardHeader title="Status" icon={<ListChecks className="h-4 w-4" />} actions={<StatusBadge status={d.summary.status} />} />
          <div className="px-4 pb-4 space-y-2">
            <Textarea rows={2} value={blockers} onChange={(e) => setBlockers(e.target.value)} placeholder="Blockers (optional) — e.g. waiting for V100 access" />
            <div className="flex gap-2">
              <Button size="sm" variant="outline" onClick={() => setStatus.mutate("in progress")} disabled={isDone}>In progress</Button>
              <Button size="sm" variant="outline" onClick={() => setStatus.mutate("blocked")} disabled={isDone}>Blocked</Button>
              <Button size="sm" variant="ghost" onClick={() => setStatus.mutate("todo")} disabled={isDone}>To do</Button>
            </div>
            {setStatus.error && <Callout tone="bad">{errorText(setStatus.error)}</Callout>}
            <div className="text-[11.5px] text-muted">Saved into the Week {m.week} row of PROGRESS.md.</div>
          </div>
        </Card>
      </div>
      <CompleteDialog week={m.week} open={doneOpen} onOpenChange={setDoneOpen} />
    </div>
  );
}

// --- Materials ----------------------------------------------------------------------------------------
function attemptedKey(id: string) {
  return `studio.attempted.${id}`;
}

function MaterialRow({ m, week }: { m: Material; week: number }) {
  const nav = useNavigate();
  const askTutor = useStudio((s) => s.askTutor);
  const [attempted, setAttempted] = useState(() => {
    try {
      return localStorage.getItem(attemptedKey(m.book ?? "")) === "1";
    } catch {
      return false;
    }
  });
  const icon =
    m.kind === "lecture" ? <Video className="h-4 w-4" /> : m.kind === "link" ? <Link2 className="h-4 w-4" /> : m.kind === "homework" ? <NotebookPen className="h-4 w-4" /> : <BookOpen className="h-4 w-4" />;
  const ref = m.kind === "book" && m.ref ? (/^\d+\.\d+$/.test(m.ref) ? `§${m.ref}` : /^[A-Z]$/.test(m.ref) ? `App. ${m.ref}` : `Ch. ${m.ref}`) : null;
  return (
    <div className="flex items-start gap-3 px-4 py-3 border-b border-line/70 last:border-0">
      <div className="mt-0.5 text-ink2">{icon}</div>
      <div className="min-w-0 flex-1">
        <div className="text-[13.5px] font-medium">
          {m.kind === "book" && m.book_short && <span className="text-ink2">{m.book_short}{ref ? ` ${ref}` : ""} — </span>}
          {m.title}
        </div>
        {m.note && <div className="text-[12.5px] text-ink2">{m.note}</div>}
        {(m.kind === "book" || m.kind === "doc" || m.kind === "homework") && m.available === false && (
          <div className="text-[12px] text-serious">PDF not found on this laptop — check references/library.yaml.</div>
        )}
      </div>
      <div className="flex shrink-0 items-center gap-1.5">
        {(m.kind === "book" || m.kind === "doc" || m.kind === "homework") && (
          <>
            <Button size="sm" variant="secondary" disabled={m.available === false} onClick={() => nav(`/read/${m.book}?page=${m.page ?? 1}`)}>
              Open {m.page && m.page > 1 ? `p. ${m.page}` : ""}
            </Button>
            {m.kind === "homework" && m.solution &&
              (attempted ? (
                <Button size="sm" variant="ghost" onClick={() => nav(`/read/${m.solution}`)}>
                  Solutions
                </Button>
              ) : (
                <Tip content="Solutions unlock after you've tried the problems">
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={() => {
                      try {
                        localStorage.setItem(attemptedKey(m.book ?? ""), "1");
                      } catch {
                        /* ignore */
                      }
                      setAttempted(true);
                    }}
                  >
                    I've attempted it
                  </Button>
                </Tip>
              ))}
          </>
        )}
        {m.kind === "lecture" && (
          <Button size="sm" variant="secondary" onClick={() => nav(`/lecture/${m.n}`)}>
            <Video className="h-3.5 w-3.5" /> Watch
          </Button>
        )}
        {m.kind === "link" && m.url && (
          <a href={m.url} target="_blank" rel="noreferrer">
            <Button size="sm" variant="secondary">
              Open <ExternalLink className="h-3.5 w-3.5" />
            </Button>
          </a>
        )}
        <Tip content="Ask the tutor about this reading">
          <Button
            size="icon"
            variant="ghost"
            aria-label="Ask tutor"
            onClick={() =>
              askTutor({
                question: `Give me a 5-bullet preview of "${m.title}" and what I should pay most attention to for this week.`,
                context: { week, selection: m.book && m.page ? { book: m.book, page: m.page } : undefined, extra: m.url ? `Link: ${m.url}` : undefined },
              })
            }
          >
            <MessageCircleQuestion className="h-4 w-4" />
          </Button>
        </Tip>
      </div>
    </div>
  );
}

function Materials({ d }: { d: WeekDetail }) {
  const groups: [string, Material[]][] = [
    ["Textbooks", d.manifest.materials.filter((m) => m.kind === "book")],
    ["CS223A handouts", d.manifest.materials.filter((m) => m.kind === "doc")],
    ["Lectures (CS223A, Khatib)", d.manifest.materials.filter((m) => m.kind === "lecture")],
    ["Homework", d.manifest.materials.filter((m) => m.kind === "homework")],
    ["Papers & links", d.manifest.materials.filter((m) => m.kind === "link")],
  ];
  return (
    <div className="space-y-4">
      {groups
        .filter(([, ms]) => ms.length)
        .map(([title, ms]) => (
          <Card key={title}>
            <CardHeader title={title} />
            <div>
              {ms.map((m, i) => (
                <MaterialRow key={i} m={m} week={d.manifest.week} />
              ))}
            </div>
          </Card>
        ))}
    </div>
  );
}

// --- Exercises ----------------------------------------------------------------------------------------
function ExerciseCard({ e, week, root }: { e: Exercise; week: number; root?: string }) {
  const qc = useQueryClient();
  const nav = useNavigate();
  const askTutor = useStudio((s) => s.askTutor);
  const patchPage = useStudio((s) => s.patchPage);
  const toggle = useMutation({
    mutationFn: (done: boolean) => api.put(`/api/weeks/${week}/exercises/${e.id}`, { done }),
    onSuccess: () => qc.invalidateQueries(),
  });
  return (
    <Card className={cn("p-4", e.done && "opacity-80")} onMouseEnter={() => patchPage({ exercise: e.id })}>
      <div className="flex items-start gap-3">
        <input
          type="checkbox"
          checked={!!e.done}
          onChange={(ev) => toggle.mutate(ev.target.checked)}
          className="mt-1 h-4 w-4 accent-[rgb(var(--accent))]"
          aria-label={`Mark ${e.id} done`}
        />
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone="accent">{e.id}</Badge>
            <span className={cn("font-semibold", e.done && "line-through decoration-ink/30")}>{e.title}</span>
          </div>
          {e.summary && <p className="mt-1 text-[13px] text-ink2">{e.summary}</p>}
          {!!e.steps?.length && (
            <ol className="mt-2 space-y-1 text-[13px] list-decimal pl-5 marker:text-muted">
              {e.steps.map((s, i) => (
                <li key={i}>{s}</li>
              ))}
            </ol>
          )}
          {!!e.files?.length && (
            <div className="mt-3 flex flex-wrap gap-1.5">
              {e.files.map((f) => {
                const rel = `${weekDir(week)}/${f}`;
                const isNote = f.startsWith("notes/") && f.endsWith(".md");
                return isNote ? (
                  <Link key={f} to={`/notes?week=${week}&file=${encodeURIComponent(rel)}`}>
                    <Badge className="hover:bg-ink/10"><NotebookPen className="h-3 w-3" /> {f}</Badge>
                  </Link>
                ) : (
                  <a key={f} href={vscodeLink(root, rel)} title="Open in VS Code">
                    <Badge className="hover:bg-ink/10"><Code2 className="h-3 w-3" /> {f}</Badge>
                  </a>
                );
              })}
            </div>
          )}
        </div>
        <div className="flex shrink-0 flex-col gap-1.5">
          <Button size="sm" variant="outline" onClick={() => askTutor({ question: `Help me with ${e.id} (${e.title}) — hints first.`, context: { week, exercise: e.id, include_tests: !!e.tests?.length } })}>
            <MessageCircleQuestion className="h-3.5 w-3.5" /> Ask
          </Button>
          {e.where === "robot" && (
            <Button size="sm" variant="ghost" onClick={() => nav(e.id === "E6" ? "/robot?tab=recorder" : "/robot")}>
              <Bot className="h-3.5 w-3.5" /> Robot
            </Button>
          )}
          {e.where === "lessons" && (
            <Button size="sm" variant="primary" onClick={() => nav("/lessons")}>
              <GraduationCap className="h-3.5 w-3.5" /> Lessons
            </Button>
          )}
          {e.where === "eval" && (
            <Button size="sm" variant="ghost" onClick={() => nav("/eval")}>
              <FlaskConical className="h-3.5 w-3.5" /> Eval
            </Button>
          )}
        </div>
      </div>
    </Card>
  );
}

function Exercises({ d }: { d: WeekDetail }) {
  const root = useRepoRoot();
  const hasTests = d.manifest.exercises.some((e) => e.tests?.length) || d.manifest.artifact.tests.length > 0;
  return (
    <div className="grid gap-4 xl:grid-cols-[1fr_minmax(380px,520px)]">
      <div className="space-y-3">
        {d.manifest.exercises.map((e) => (
          <ExerciseCard key={e.id} e={e} week={d.manifest.week} root={root} />
        ))}
      </div>
      <div className="space-y-3">
        {hasTests ? (
          <TestPanel week={d.manifest.week} />
        ) : (
          <Card>
            <EmptyState icon={<Play />} title="No tests for this week yet">
              Code and tests for this week are written when the week starts. Add <code>weekNN/code/test_*.py</code> files and they appear here automatically.
            </EmptyState>
          </Card>
        )}
      </div>
    </div>
  );
}

// --- Results ------------------------------------------------------------------------------------------
interface ResultFile {
  path: string;
  name: string;
  kind: "image" | "video" | "csv" | "markdown" | "text" | "other";
  size: number;
  mtime: number;
}

function ResultView({ f }: { f: ResultFile }) {
  const text = useQuery({
    queryKey: ["file", f.path, f.mtime],
    queryFn: () => api.get<{ text: string }>("/api/files/text", { path: f.path }),
    enabled: f.kind === "markdown" || f.kind === "text",
  });
  if (f.kind === "image") return <img src={fileUrl(f.path) + `&v=${f.mtime}`} alt={f.name} className="max-w-full rounded-lg border border-line" />;
  if (f.kind === "video")
    return <video key={`${f.path}@${f.mtime}`} src={fileUrl(f.path) + `&v=${f.mtime}`} controls loop playsInline preload="metadata" className="w-full rounded-lg bg-black" />;
  if (f.kind === "csv") return <CsvTable path={f.path} />;
  if (f.kind === "markdown") return text.data ? <Markdown text={text.data.text} baseDir={f.path.split("/").slice(0, -1).join("/")} /> : <Loading />;
  if (f.kind === "text") return <pre className="max-h-96 overflow-auto rounded-lg bg-ink/[0.04] p-3 font-mono text-[12px]">{text.data?.text}</pre>;
  return (
    <a href={fileUrl(f.path)} className="text-accent hover:underline" target="_blank" rel="noreferrer">
      Download {f.name}
    </a>
  );
}

function Results({ week }: { week: number }) {
  const { data, isLoading } = useQuery({ queryKey: ["results", week], queryFn: () => api.get<{ files: ResultFile[] }>(`/api/weeks/${week}/results`) });
  const [sel, setSel] = useState<string | null>(null);
  if (isLoading) return <Loading />;
  const files = data?.files ?? [];
  if (!files.length)
    return (
      <Card>
        <EmptyState icon={<Sheet />} title="No results yet">
          Your artifact files land in <code>{weekDir(week)}/results/</code>. They'll show up here — plots inline, CSVs as tables.
        </EmptyState>
      </Card>
    );
  const cur = files.find((f) => f.path === sel) ?? files.find((f) => f.name === "summary.md") ?? files[0];
  const icon = (k: string) =>
    k === "image" ? <ImageIcon className="h-4 w-4" /> : k === "video" ? <Film className="h-4 w-4" /> : k === "csv" ? <Sheet className="h-4 w-4" /> : <FileText className="h-4 w-4" />;
  return (
    <div className="grid gap-4 lg:grid-cols-[260px_1fr]">
      <Card className="p-1.5 h-fit">
        {files.map((f) => (
          <button
            key={f.path}
            onClick={() => setSel(f.path)}
            className={cn("flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-left text-[13px]", f.path === cur.path ? "bg-accent-soft text-accent" : "hover:bg-ink/[0.04]")}
          >
            {icon(f.kind)}
            <span className="truncate flex-1">{f.name}</span>
            <span className="text-[11px] text-muted">{relTime(new Date(f.mtime * 1000).toISOString())}</span>
          </button>
        ))}
      </Card>
      <Card className="p-4 min-w-0">
        <div className="mb-3 flex items-center gap-2 text-[12.5px] text-ink2">
          <span className="font-mono">{cur.path}</span>
          <a className="ml-auto inline-flex items-center gap-1 text-accent hover:underline" href={fileUrl(cur.path)} target="_blank" rel="noreferrer">
            <Eye className="h-3.5 w-3.5" /> raw
          </a>
        </div>
        <ResultView f={cur} />
      </Card>
    </div>
  );
}

// --- Page ---------------------------------------------------------------------------------------------
export function WeekPage() {
  const n = Number(useParams().n);
  const [sp, setSp] = useSearchParams();
  const tab = sp.get("tab") ?? "overview";
  const patchPage = useStudio((s) => s.patchPage);
  const nav = useNavigate();
  const { data, isLoading, error } = useQuery({ queryKey: ["week", n], queryFn: () => api.get<WeekDetail>(`/api/weeks/${n}`) });

  useEffect(() => {
    patchPage({ week: n, include_tests: tab === "exercises" });
  }, [n, tab, patchPage]);

  if (isLoading) return <Loading />;
  if (error || !data) return <div className="p-8"><Callout tone="bad">{errorText(error)}</Callout></div>;
  const m = data.manifest;
  return (
    <div className="mx-auto max-w-[1280px] px-6 py-6">
      <div className="mb-4 flex flex-wrap items-start gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2 text-[13px] text-ink2">
            <span>Week {m.week}</span>·<span>{fmtRange(m.start, m.end)}</span>
            <StatusBadge status={data.summary.status} />
          </div>
          <h1 className="text-[24px] font-semibold tracking-tight">{m.title}</h1>
        </div>
        <div className="flex items-center gap-1.5">
          <Select value={String(n)} onChange={(e) => nav(`/week/${e.target.value}?tab=${tab}`)} aria-label="Jump to week">
            {Array.from({ length: 12 }, (_, i) => (
              <option key={i + 1} value={i + 1}>Week {i + 1}</option>
            ))}
          </Select>
          <Button variant="ghost" size="icon" disabled={n <= 1} onClick={() => nav(`/week/${n - 1}?tab=${tab}`)} aria-label="Previous week">
            <ArrowLeft className="h-4 w-4" />
          </Button>
          <Button variant="ghost" size="icon" disabled={n >= 12} onClick={() => nav(`/week/${n + 1}?tab=${tab}`)} aria-label="Next week">
            <ArrowRight className="h-4 w-4" />
          </Button>
        </div>
      </div>
      <Tabs value={tab} onValueChange={(v) => setSp({ tab: v }, { replace: true })}>
        <TabsList className="mb-4">
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="materials">Materials <span className="text-muted tabular">{m.materials.length}</span></TabsTrigger>
          <TabsTrigger value="exercises">Exercises <span className="text-muted tabular">{data.summary.exercises_done}/{m.exercises.length}</span></TabsTrigger>
          <TabsTrigger value="notes">Notes</TabsTrigger>
          <TabsTrigger value="results">Results</TabsTrigger>
        </TabsList>
        <TabsContent value="overview"><Overview d={data} /></TabsContent>
        <TabsContent value="materials"><Materials d={data} /></TabsContent>
        <TabsContent value="exercises"><Exercises d={data} /></TabsContent>
        <TabsContent value="notes">
          <Suspense fallback={<Loading />}>
            <div className="h-[calc(100vh-230px)] min-h-[480px]"><NotesWorkspace week={n} /></div>
          </Suspense>
        </TabsContent>
        <TabsContent value="results"><Results week={n} /></TabsContent>
      </Tabs>
    </div>
  );
}
