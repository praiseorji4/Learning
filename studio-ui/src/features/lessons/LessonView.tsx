// One lesson. A guided lesson (with do steps, e.g. micro-ROS) is GuidedLesson. A tutor-led one (CS223A, Learn ManimGL) has the lesson conversation (left) and the lesson
// workbench (right): the unit checklist (pre-quiz, section videos, Craig, lecture minutes), Run / Render, files.
import { useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import CodeMirror from "@uiw/react-codemirror";
import { python } from "@codemirror/lang-python";
import { ArrowLeft, ArrowRight, BookOpen, Check, CheckCircle2, Clapperboard, ClipboardCopy, FileCode2, Film, GraduationCap, ImageIcon, MonitorPlay, Play, RotateCcw, Send, Square, Terminal } from "lucide-react";
import { VideoEmbed } from "@/components/VideoEmbed";
import { api, errorText, fileUrl } from "@/lib/api";
import { useStudio } from "@/lib/store";
import type { Conversation } from "@/lib/types";
import { cn } from "@/lib/utils";
import { Badge, Button, Callout, Card, Dialog, EmptyState, Loading, Select, Textarea, Tip } from "@/components/ui";
import { LiveView, MessageView, useLive } from "@/features/tutor/Chat";
import { lessonHref, type LessonList } from "./LessonsPage";
import { MarkButton, UnitChecklist, segmentClock, type UnitStep } from "@/features/study/study";
import { RenderError, RenderProgress, SceneVideo, useLiveWindow, useSceneRender, useScenes } from "./ManimBlock";
import GuidedLesson from "./GuidedLesson";

interface RunInfo {
  file: string;
  status: "idle" | "running" | "ok" | "error";
  returncode?: number | null;
  output: string;
  note?: string;
  scene?: string;
}

function FileViewer({ path, onClose }: { path: string | null; onClose: () => void }) {
  const theme = useStudio((s) => s.theme);
  const { data } = useQuery({ queryKey: ["file", path], queryFn: () => api.get<{ text: string }>("/api/files/text", { path: path! }), enabled: !!path });
  return (
    <Dialog open={!!path} onOpenChange={(o) => !o && onClose()} title={path?.split("/").pop()} description="Read every line before you run it. Edit it in VS Code if you want to experiment." wide>
      {data ? <CodeMirror value={data.text} editable={false} theme={theme} extensions={[python()]} basicSetup={{ foldGutter: false }} /> : <Loading />}
    </Dialog>
  );
}

const STEPS = ["Picture", "Predict", "Run", "Symbols", "Check", "Break it", "Questions"];

/** Where the lesson is: the highest "Step N" the tutor has reached (from its messages). */
export function currentStep(texts: string[]) {
  let max = 0;
  for (const t of texts) for (const m of t.matchAll(/Step\s+([1-7])\b/g)) max = Math.max(max, Number(m[1]));
  return max;
}

function StepTracker({ texts, steps = STEPS }: { texts: string[]; steps?: string[] }) {
  const step = currentStep(texts);
  return (
    <div className="border-b border-line bg-surface px-5 py-2">
      <ol className="mx-auto flex max-w-[820px] items-center gap-1" aria-label="Lesson steps">
        {steps.map((s, i) => {
          const n = i + 1;
          const state = n < step ? "done" : n === step ? "now" : "todo";
          return (
            <li key={s} className="flex flex-1 items-center gap-1.5" aria-current={state === "now" ? "step" : undefined}>
              <span
                className={cn(
                  "grid h-5 w-5 shrink-0 place-items-center rounded-full text-[10.5px] font-semibold",
                  state === "done" && "bg-good text-white",
                  state === "now" && "bg-accent text-accent-ink ring-2 ring-accent/30",
                  state === "todo" && "bg-ink/[0.07] text-muted",
                )}
              >
                {state === "done" ? "✓" : n}
              </span>
              <span className={cn("hidden truncate text-[12px] md:inline", state === "now" ? "font-semibold text-ink" : "text-ink2")}>{s}</span>
              {n < steps.length && <span className={cn("h-px flex-1", n < step ? "bg-good/60" : "bg-line")} />}
            </li>
          );
        })}
      </ol>
    </div>
  );
}

function CopyCommand({ cmd }: { cmd: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <Tip content={`Copy the terminal command (run it from the Learning folder): ${cmd}`}>
      <Button variant="ghost" size="icon" onClick={() => (navigator.clipboard?.writeText(cmd), setCopied(true), setTimeout(() => setCopied(false), 1500))} aria-label="Copy command">
        {copied ? <Check className="h-4 w-4" /> : <ClipboardCopy className="h-4 w-4" />}
      </Button>
    </Tip>
  );
}

function RunOutput({ r }: { r?: RunInfo }) {
  if (!r || r.status === "idle") return null;
  return (
    <>
      {r.output.trim() && (
        <pre className={cn("max-h-56 overflow-auto rounded-lg border p-2 font-mono text-[11.5px] whitespace-pre-wrap", r.status === "error" ? "border-bad/40 bg-bad/[0.05]" : "border-line bg-ink/[0.04]")}>
          {r.output}
        </pre>
      )}
      {r.status === "error" && <div className="text-[12px] text-bad">It stopped with an error. Tell the tutor: it can read this output itself. Working out errors is part of the lesson.</div>}
      {r.status === "ok" && <div className="text-[12px] text-good">Finished without errors.</div>}
    </>
  );
}

/** Run a lesson file: a plain script opens its matplotlib window; a ManimGL file gets live window + render controls. */
function RunPanel({ file }: { file: string }) {
  const qc = useQueryClient();
  const scenes = useScenes(file);
  const [picked, setPicked] = useState<string | null>(null);
  const list = scenes.data?.scenes ?? [];
  const scene = picked && list.some((s) => s.name === picked) ? picked : (list[0]?.name ?? null);
  const isManim = !!scenes.data?.manim;
  const run = useQuery({
    queryKey: ["lesson-run", file],
    queryFn: () => api.get<RunInfo>("/api/lessons/run", { file }),
    refetchInterval: (q) => (q.state.data?.status === "running" ? 1000 : false),
  });
  const start = useMutation({
    mutationFn: () => api.post<RunInfo>("/api/lessons/run", { file }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["lesson-run", file] }),
  });
  const live = useLiveWindow(file);
  const render = useSceneRender(isManim ? file : null, scene);
  const r = run.data;
  const stopRun = () => api.post("/api/lessons/run/stop", { file }).then(() => run.refetch());
  if (scenes.isLoading) return <Loading />;

  if (!isManim) {
    return (
      <div className="space-y-2">
        <div className="flex gap-2">
          {r?.status === "running" ? (
            <Button variant="outline" className="flex-1 justify-center" onClick={stopRun}><Square className="h-3.5 w-3.5" /> Stop (or close the plot window)</Button>
          ) : (
            <Button variant="primary" className="flex-1 justify-center" onClick={() => start.mutate()} loading={start.isPending}><Play className="h-4 w-4" /> Run {file.split("/").pop()}</Button>
          )}
          <CopyCommand cmd={`python ${file}`} />
        </div>
        {r?.status === "running" && <div className="text-[12px] text-ink2">Running: the plot window should be open on your desktop (check the taskbar).</div>}
        {start.error && <Callout tone="bad">{errorText(start.error)}</Callout>}
        <RunOutput r={r} />
      </div>
    );
  }

  const rs = render.status.data;
  return (
    <div className="space-y-2.5">
      {list.length > 1 && (
        <label className="flex items-center gap-2 text-[12.5px] text-ink2">
          Scene
          <Select className="h-8 flex-1" value={scene ?? ""} onChange={(e) => setPicked(e.target.value)}>
            {list.map((s) => <option key={s.name} value={s.name}>{s.name}</option>)}
          </Select>
        </label>
      )}
      {!list.length && <Callout tone="warn">This file has no scene yet (a class based on LessonScene or InteractiveScene).</Callout>}
      <div className="flex gap-2">
        {r?.status === "running" ? (
          <Button variant="outline" className="flex-1 justify-center" onClick={stopRun}><Square className="h-3.5 w-3.5" /> Close the live window</Button>
        ) : (
          <Button variant="primary" className="flex-1 justify-center" onClick={() => live.mutate(scene)} loading={live.isPending} disabled={!scene}>
            <MonitorPlay className="h-4 w-4" /> Open live window
          </Button>
        )}
        <CopyCommand cmd={`.\\manimgl ${file} ${scene ?? ""}`.trim()} />
      </div>
      {r?.status === "running" && <div className="text-[12px] text-ink2">The {r.scene ?? "scene"} window is open on your desktop: drag to orbit, scroll to zoom, <kbd>r</kbd> resets the view, <kbd>Ctrl+Q</kbd> closes it.</div>}
      {live.error && <Callout tone="bad">{errorText(live.error)}</Callout>}
      <RunOutput r={r} />
      <div className="flex flex-wrap gap-1.5 border-t border-line pt-2.5">
        {render.running ? (
          <Button variant="outline" size="sm" onClick={render.stop}><Square className="h-3 w-3" /> Stop rendering</Button>
        ) : (
          <>
            <Button variant="secondary" size="sm" onClick={() => render.start.mutate({ quality: "low" })} disabled={!scene} loading={render.start.isPending}>
              <Clapperboard className="h-3.5 w-3.5" /> Render video
            </Button>
            <Tip content="720p: slower, for a video you want to keep">
              <Button variant="ghost" size="sm" onClick={() => render.start.mutate({ quality: "medium" })} disabled={!scene}>HD</Button>
            </Tip>
            <Tip content="Just the last frame, as a picture (fast)">
              <Button variant="ghost" size="sm" onClick={() => render.start.mutate({ still: true })} disabled={!scene}><ImageIcon className="h-3.5 w-3.5" /> Still</Button>
            </Tip>
          </>
        )}
      </div>
      {render.running && rs && <RenderProgress info={rs} />}
      {rs?.other_scene && <div className="text-[12px] text-ink2">Rendering {rs.other_scene}…</div>}
      {rs?.status === "error" && !rs.other_scene && rs.scene === scene && <RenderError info={rs} />}
      {rs?.status === "ok" && !rs.other_scene && rs.scene === scene && <div className="text-[12px] text-good">Rendered: it's in Videos below.</div>}
      {render.start.error && <Callout tone="bad">{errorText(render.start.error)}</Callout>}
    </div>
  );
}

/** Every rendered scene of the lesson file, as players. */
function VideosCard({ file }: { file: string }) {
  const scenes = useScenes(file);
  const [big, setBig] = useState<string | null>(null);
  if (!scenes.data?.manim) return null;
  const rendered = scenes.data.scenes.filter((s) => s.video || s.still);
  const cur = rendered.find((s) => s.name === big);
  return (
    <Card className="p-4">
      <div className="mb-2 flex items-center gap-2 font-semibold"><Film className="h-4 w-4 text-ink2" /> Videos</div>
      {!rendered.length && <div className="text-[12.5px] text-muted">Nothing rendered yet. Press Render video above.</div>}
      <div className="space-y-3">
        {rendered.map((s) => (
          <div key={s.name} className="space-y-1">
            <div className="flex items-center gap-2 text-[12.5px]">
              <span className="font-semibold">{s.name}</span>
              <button className="ml-auto text-accent hover:underline" onClick={() => setBig(s.name)}>Enlarge</button>
            </div>
            {s.video ? (
              <SceneVideo out={s.video} title={s.name} />
            ) : (
              s.still && <img src={`${fileUrl(s.still.path)}&v=${s.still.mtime}`} alt={`${s.name}, last frame`} className="w-full rounded-lg" />
            )}
          </div>
        ))}
      </div>
      <Dialog open={!!cur} onOpenChange={(o) => !o && setBig(null)} title={cur?.name} wide>
        {cur?.video ? <SceneVideo out={cur.video} title={cur.name} /> : cur?.still && <img src={`${fileUrl(cur.still.path)}&v=${cur.still.mtime}`} alt={cur.name} className="w-full rounded-lg" />}
      </Dialog>
    </Card>
  );
}

export default function LessonView() {
  const params = useParams();
  const track = params.track ?? "cs223a";
  const n = Number(params.n);
  const nav = useNavigate();
  const qc = useQueryClient();
  const patchPage = useStudio((s) => s.patchPage);
  const lessons = useQuery({ queryKey: ["lessons", track], queryFn: () => api.get<LessonList>(`/api/tracks/${track}/lessons`) });
  const t = lessons.data?.track;
  const count = lessons.data?.lessons.length ?? 0;
  const les = lessons.data?.lessons.find((l) => l.n === n);
  const cid = les?.conv_id ?? null;
  const conv = useQuery({ queryKey: ["conv", cid], queryFn: () => api.get<Conversation>(`/api/tutor/conversations/${cid}`), enabled: !!cid });
  const files = useQuery({
    queryKey: ["lesson-files", track],
    queryFn: () => api.get<{ entries: { name: string; path: string; ext: string; mtime: number }[] }>("/api/files/list", { path: t!.dir }),
    enabled: !!t,
  });
  const [live, setLive] = useLive(cid, () => {
    files.refetch();
    qc.invalidateQueries({ queryKey: ["lessons"] });
    qc.invalidateQueries({ queryKey: ["lesson-scenes"] });
  });
  const [input, setInput] = useState("");
  const [view, setView] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [restartOpen, setRestartOpen] = useState(false);
  const [video, setVideo] = useState<Extract<UnitStep, { kind: "lecture" }> | null>(null);
  const [noEntry, setNoEntry] = useState<string | null>(null);
  const endRef = useRef<HTMLDivElement>(null);
  const base = `/api/tracks/${track}/lessons/${n}`;

  useEffect(() => {
    patchPage({ week: t?.week ?? undefined, extra: les && t ? `${t.short} Lesson ${n}: ${les.title}` : undefined });
  }, [n, les, t, patchPage]);
  // block body: newer browsers return a Promise from scrollIntoView, and an effect must return nothing or a cleanup function
  useEffect(() => {
    endRef.current?.scrollIntoView({ block: "end" });
  }, [conv.data?.messages?.length, live?.text]);

  const start = useMutation({
    mutationFn: (restart: boolean) => api.post<{ conversation: Conversation; started: boolean }>(`${base}/${restart ? "restart" : "start"}`),
    onMutate: () => setLive({ text: "", tools: [] }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["lessons"] }),
    onError: (e) => {
      setLive(null);
      setErr(errorText(e));
    },
  });
  const send = useMutation({
    mutationFn: (q: string) => api.post(`/api/tutor/conversations/${cid}/ask`, { question: q, context: { week: t?.week ?? undefined, route: lessonHref(track, n) } }),
    onMutate: () => setLive({ text: "", tools: [] }),
    onSuccess: () => {
      setInput("");
      setErr(null);
      qc.invalidateQueries({ queryKey: ["conv", cid] });
    },
    onError: (e) => {
      setLive(null);
      setErr(errorText(e));
    },
  });
  const status = useMutation({
    mutationFn: (s: string) => api.put(`${base}/status`, { status: s }),
    onSuccess: () => {
      setNoEntry(null);
      qc.invalidateQueries({ queryKey: ["lessons"] });
    },
  });
  // Marking done without a progress.md entry loses the warm-up questions for the next lesson: warn first.
  const markDone = async () => {
    try {
      const r = await api.get<{ exists: boolean; path: string }>(`${base}/progress-entry`);
      if (!r.exists) return setNoEntry(r.path);
    } catch {
      /* can't check: don't block */
    }
    status.mutate("done");
  };

  if (lessons.isLoading) return <Loading />;
  if (lessons.error) return <div className="p-8"><Callout tone="bad">{errorText(lessons.error)}</Callout></div>;
  if (!les || !t) return <div className="p-8"><Callout tone="bad">No lesson {n} in this track.</Callout></div>;
  if (les.do?.length) return <GuidedLesson key={`${track}-${n}`} track={t} les={les} ns={lessons.data!.lessons.map((l) => l.n)} />;
  const running = !!live || !!conv.data?.running;
  const msgs = conv.data?.messages ?? [];
  const lessonFiles = (files.data?.entries ?? []).filter((f) => f.ext === ".py");
  const otherFiles = (files.data?.entries ?? []).filter((f) => f.name === "progress.md");
  const submit = () => input.trim() && !running && cid && send.mutate(input.trim());

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="flex flex-wrap items-center gap-2 border-b border-line bg-surface px-5 py-2.5">
        <Link to="/lessons"><Button variant="ghost" size="icon" aria-label="All lessons"><ArrowLeft className="h-4 w-4" /></Button></Link>
        <GraduationCap className="h-4 w-4 text-accent" />
        <div className="min-w-0">
          <div className="text-[12px] text-ink2">{t.short} lesson {n} of {count}</div>
          <div className="truncate font-semibold">{les.title}</div>
        </div>
        <div className="ml-auto flex items-center gap-1.5">
          {les.status === "done" ? <Badge tone="good"><CheckCircle2 className="h-3 w-3" /> done</Badge> : null}
          {n > 1 && <Button variant="ghost" size="sm" onClick={() => nav(lessonHref(track, n - 1))}><ArrowLeft className="h-3.5 w-3.5" /> Lesson {n - 1}</Button>}
          {n < count && <Button variant="ghost" size="sm" onClick={() => nav(lessonHref(track, n + 1))}>Lesson {n + 1} <ArrowRight className="h-3.5 w-3.5" /></Button>}
        </div>
      </div>

      <div className="grid min-h-0 flex-1 lg:grid-cols-[1fr_380px]">
        {/* conversation */}
        <div className="flex min-h-0 flex-col border-r border-line">
          {cid && <StepTracker steps={t.steps} texts={[...msgs.filter((m) => m.role === "assistant").map((m) => m.content), live?.text ?? ""]} />}
          <div className="min-h-0 flex-1 overflow-auto">
            <div className="lesson-chat mx-auto max-w-[820px] space-y-5 px-6 py-6">
              {!cid && !live ? (
                <EmptyState
                  icon={<GraduationCap />}
                  title={`Lesson ${n}: ${les.title}`}
                  action={<Button variant="primary" size="lg" onClick={() => start.mutate(false)} loading={start.isPending}>Start lesson {n}</Button>}
                >
                  {les.learn}
                  <div className="mt-2">The tutor starts with Step 0: up to 3 quick questions on what you've covered (the checklist on the right). What you already know becomes a short recap; Predict, Run, Break it and the check questions always run. Say "full lesson" any time to get every step.</div>
                </EmptyState>
              ) : (
                <>
                  {msgs.map((m, i) => <MessageView key={m.id} m={m} hideFirstUser={i === 0} textSize="text-[14.5px]" baseDir={t.dir} />)}
                  {live && <LiveView live={live} textSize="text-[14.5px]" baseDir={t.dir} />}
                </>
              )}
              {err && <Callout tone="bad">{err}</Callout>}
              <div ref={endRef} />
            </div>
          </div>
          {cid && (
            <div className="border-t border-line bg-surface p-3">
              <div className="mx-auto max-w-[760px]">
                <div className="relative">
                  <Textarea
                    rows={3}
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && !e.shiftKey) {
                        e.preventDefault();
                        submit();
                      }
                    }}
                    placeholder={running ? "The tutor is writing…" : "Your prediction, answer, or what you saw when you ran it (Enter to send)"}
                    className="pr-14 text-[14px]"
                  />
                  <div className="absolute bottom-2 right-2">
                    {running ? (
                      <Button size="icon" variant="outline" onClick={() => api.post(`/api/tutor/conversations/${cid}/stop`)} aria-label="Stop"><Square className="h-3.5 w-3.5" /></Button>
                    ) : (
                      <Button size="icon" variant="primary" onClick={submit} disabled={!input.trim()} aria-label="Send"><Send className="h-3.5 w-3.5" /></Button>
                    )}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* workbench */}
        <div className="min-h-0 space-y-3 overflow-auto bg-plane p-4">
          <Card className="p-4 space-y-3">
            <div className="flex items-center gap-2 font-semibold"><Terminal className="h-4 w-4 text-ink2" /> Run the lesson</div>
            {les.file_exists ? (
              <RunPanel file={les.path} />
            ) : (
              <div className="text-[12.5px] text-ink2">
                <span className="font-mono">{les.file}</span> appears here once the tutor writes it (step 3). Then press Run (or Render video for an animation).
              </div>
            )}
          </Card>
          {les.file_exists && <VideosCard file={les.path} />}
          <Card className="p-4">
            <div className="mb-2 flex items-center gap-2 font-semibold"><FileCode2 className="h-4 w-4 text-ink2" /> Files in {t.dir}</div>
            {!lessonFiles.length && <div className="text-[12.5px] text-muted">No code yet.</div>}
            <div className="space-y-0.5">
              {[...lessonFiles, ...otherFiles].map((f) => (
                <div key={f.path} className="flex items-center gap-2 rounded-md px-2 py-1 text-[12.5px] hover:bg-ink/[0.04]">
                  <button className="flex-1 truncate text-left font-mono" onClick={() => setView(f.path)}>{f.name}</button>
                  {f.name.startsWith("lesson_") && f.name !== les.file && (
                    <Tip content="Run this file (a ManimGL file with one scene opens its live window)">
                      <button onClick={() => api.post("/api/lessons/run", { file: f.path }).catch(() => {})} aria-label={`Run ${f.name}`}><Play className="h-3.5 w-3.5 text-ink2 hover:text-accent" /></button>
                    </Tip>
                  )}
                </div>
              ))}
            </div>
          </Card>
          {(!!les.readings.length || !!les.unit?.total) && (
            <Card className="p-4">
              <div className="mb-2 flex items-center gap-2 font-semibold"><BookOpen className="h-4 w-4 text-ink2" /> Before the lesson</div>
              <UnitChecklist track={track} n={n} onLecture={(seg) => (seg.video ? setVideo(seg) : nav(`/lecture/${seg.lecture}`))} />
              <div className="mt-2 text-[11.5px] text-muted">Tick what you've done and add a takeaway: the tutor reads it and skips what you know.</div>
            </Card>
          )}
          {!!les.source?.length && (
            <Card className="p-4">
              <div className="mb-2 flex items-center gap-2 font-semibold"><FileCode2 className="h-4 w-4 text-ink2" /> Source to read</div>
              <div className="space-y-0.5">
                {les.source.map((s) => (
                  <button key={s} onClick={() => setView(s)} className="block w-full truncate rounded-md px-2 py-1 text-left font-mono text-[12px] text-accent hover:bg-accent-soft/50">{s}</button>
                ))}
              </div>
            </Card>
          )}
          <Card className="p-4 space-y-2">
            {les.status !== "done" ? (
              <Button variant="primary" className="w-full justify-center" onClick={markDone} loading={status.isPending} disabled={!cid}>
                <CheckCircle2 className="h-4 w-4" /> Mark lesson done
              </Button>
            ) : (
              <Button variant="secondary" className="w-full justify-center" onClick={() => status.mutate("in progress")}>Mark as not finished</Button>
            )}
            {les.status === "done" && n < count && (
              <Button variant="outline" className="w-full justify-center" onClick={() => nav(lessonHref(track, n + 1))}>Next: Lesson {n + 1} <ArrowRight className="h-4 w-4" /></Button>
            )}
            {cid && (
              <Button variant="ghost" size="sm" className="w-full justify-center" onClick={() => setRestartOpen(true)}>
                <RotateCcw className="h-3.5 w-3.5" /> Start this lesson over
              </Button>
            )}
            <div className="text-[11.5px] text-muted">Mark done after you've answered the two check questions. The tutor then uses your answers for next lesson's warm-up.</div>
          </Card>
        </div>
      </div>
      <FileViewer path={view} onClose={() => setView(null)} />
      <Dialog
        open={video !== null}
        onOpenChange={(o) => !o && setVideo(null)}
        title={video?.label ?? ""}
        description={video?.approx ? `Only the minutes for this lesson: ${segmentClock(video)} (estimated from the transcript, so it starts 20 s early). Watch at 1.25–1.5×: you've already read Craig.` : "Stanford's lecture, streamed from YouTube. It remembers where you stopped."}
        wide
      >
        {video?.video && (
          <>
            <VideoEmbed key={video.ref} id={video.video.id} title={video.label} durationS={video.video.duration_s} start={video.approx ? Math.max(0, video.start_s - 20) : undefined} />
            <div className="mt-2 flex items-center gap-3">
              <Link to={`/lecture/${video.lecture}?t=${Math.round(video.start_s)}`} className="text-[12.5px] text-accent hover:underline">Open with the transcript →</Link>
              <span className="ml-auto"><MarkButton kind="lecture" ref_={video.ref} label={video.label} verb="watched" status={video.status} takeaway={video.takeaway} confusion={video.confusion} /></span>
            </div>
          </>
        )}
      </Dialog>
      <Dialog
        open={noEntry !== null}
        onOpenChange={(o) => !o && setNoEntry(null)}
        title="No progress.md entry for this lesson yet"
        description={`At the end of a lesson the tutor writes "## Lesson ${n} — …" in ${noEntry}, with the warm-up questions for next time. Without it, Lesson ${n + 1} can't start from what you got right and wrong.`}
        footer={
          <>
            <Button variant="ghost" onClick={() => status.mutate("done")}>Mark done anyway</Button>
            <Button variant="primary" onClick={() => { setNoEntry(null); setInput("We're done with this lesson: please write my progress.md entry (what I got right, what I got wrong, and the 2 warm-up questions for next lesson)."); }}>Ask the tutor to write it</Button>
          </>
        }
      />
      <Dialog
        open={restartOpen}
        onOpenChange={setRestartOpen}
        title={`Start Lesson ${n} over?`}
        description={`A fresh conversation begins from step 0 (the diagnostic). Files the tutor already wrote stay in ${t.dir}/, and progress.md keeps its notes.`}
        footer={<Button variant="primary" onClick={() => { setRestartOpen(false); start.mutate(true); }}>Start over</Button>}
      />
    </div>
  );
}
