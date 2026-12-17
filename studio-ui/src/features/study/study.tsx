// The study flow shared by the Lessons, Reader and Lecture pages: each lesson's unit (pre-quiz -> section
// videos -> Craig -> lecture minutes -> lesson), marking items read/watched with a takeaway or confusion,
// and the 3Blue1Brown-style section videos.
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BookOpen, CheckCircle2, Circle, Clapperboard, GraduationCap, Link2, ListChecks, PlayCircle, Square } from "lucide-react";
import { api, errorText, fileUrl } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Badge, Button, Callout, Dialog, Field, Progress, Textarea } from "@/components/ui";
import { fmtClock } from "@/components/VideoEmbed";

// --- types -------------------------------------------------------------------------------------------
export interface Output {
  path: string;
  mtime: number;
  size: number;
}

export interface SectionVideo {
  id: string;
  book: string;
  section: string;
  title: string;
  summary: string;
  file: string;
  exists: boolean;
  scenes: string[];
  scene_outputs: Record<string, Output | null>;
  full: Output | null;
  stale: boolean;
}

interface Marked {
  status: "done" | "todo";
  takeaway?: string;
  confusion?: string;
}

export type UnitStep =
  | ({ kind: "prequiz"; ref: string; label: string; questions: string[]; answers: string[]; updated: string | null } & Marked)
  | ({ kind: "video"; ref: string; label: string; video: SectionVideo } & Marked)
  | ({ kind: "book"; book: string; ref: string; label: string; page: number | null; optional: boolean } & Marked)
  | ({ kind: "lecture"; ref: string; label: string; lecture: number; start_s: number; end_s: number | null; approx: boolean; optional: boolean; video: { id: string; duration_s: number } | null } & Marked)
  | ({ kind: "link"; ref: string; url: string; label: string; optional: boolean } & Marked)
  | ({ kind: "lesson"; ref: string; label: string } & Marked);

export interface Unit {
  steps: UnitStep[];
  done: number;
  total: number;
}

export interface LectureSegment {
  ref: string;
  label: string;
  lecture: number;
  start_s: number;
  end_s: number | null;
  approx: boolean;
  optional: boolean;
  track: string;
  lesson: number;
  lesson_title: string;
  status: "done" | "todo";
  takeaway: string;
  confusion: string;
}

// --- hooks -------------------------------------------------------------------------------------------
export function useUnit(track: string, n: number) {
  return useQuery({ queryKey: ["unit", track, n], queryFn: () => api.get<Unit>(`/api/tracks/${track}/lessons/${n}/unit`) });
}

export function useVideos(book?: string) {
  return useQuery({ queryKey: ["videos", book ?? "all"], queryFn: () => api.get<{ videos: SectionVideo[] }>("/api/videos", book ? { book } : undefined) });
}

/** Mark a book section, lecture (or minutes of one) or video as done / not done, with notes. */
export function useMark() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (b: { kind: string; ref: string; status: "done" | "todo"; takeaway?: string; confusion?: string }) => api.put("/api/study", b),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["unit"] });
      qc.invalidateQueries({ queryKey: ["lessons"] });
      qc.invalidateQueries({ queryKey: ["study"] });
      qc.invalidateQueries({ queryKey: ["lecture-segments"] });
    },
  });
}

export function useStudyLog(kind: string) {
  return useQuery({ queryKey: ["study", kind], queryFn: () => api.get<{ entries: ({ kind: string; ref: string } & Marked)[] }>("/api/study", { kind }) });
}

/** "≈12:30–24:10" for lecture minutes. */
export function segmentClock(s: { start_s: number; end_s: number | null; approx: boolean }) {
  if (!s.approx) return "whole lecture";
  return `≈${fmtClock(s.start_s)}–${fmtClock(s.end_s ?? 0)}`;
}

// --- marking ----------------------------------------------------------------------------------------
/** "Mark read" / "Mark watched": a dialog that also takes a one-line takeaway and what confused you.
 * The tutor reads both before the lesson. */
export function MarkButton({ kind, ref_, label, status, takeaway, confusion, verb = "read", size = "sm", className }: { kind: string; ref_: string; label: string; status: "done" | "todo"; takeaway?: string; confusion?: string; verb?: "read" | "watched"; size?: "sm" | "icon"; className?: string }) {
  const [open, setOpen] = useState(false);
  const [take, setTake] = useState(takeaway ?? "");
  const [conf, setConf] = useState(confusion ?? "");
  const mark = useMark();
  const done = status === "done";
  const save = (s: "done" | "todo") => mark.mutate({ kind, ref: ref_, status: s, takeaway: take, confusion: conf }, { onSuccess: () => setOpen(false) });
  return (
    <>
      <Button
        variant={done ? "ghost" : "outline"}
        size={size}
        className={cn(done && "text-good", className)}
        onClick={() => {
          setTake(takeaway ?? "");
          setConf(confusion ?? "");
          setOpen(true);
        }}
        aria-label={done ? `${label}: ${verb}` : `Mark ${label} ${verb}`}
      >
        {done ? <CheckCircle2 className="h-3.5 w-3.5" /> : <Circle className="h-3.5 w-3.5" />}
        {size !== "icon" && (done ? (verb === "read" ? "Read" : "Watched") : `Mark ${verb}`)}
      </Button>
      <Dialog
        open={open}
        onOpenChange={setOpen}
        title={done ? `${label}` : `Mark ${verb}: ${label}`}
        description="Two short lines help most: the tutor reads them before your lesson, and starts from what confused you instead of from scratch."
        footer={
          <>
            {done && <Button variant="ghost" onClick={() => save("todo")} loading={mark.isPending}>Mark not {verb}</Button>}
            <Button variant="primary" onClick={() => save("done")} loading={mark.isPending}>
              <CheckCircle2 className="h-4 w-4" /> {done ? "Save" : `Mark ${verb}`}
            </Button>
          </>
        }
      >
        <div className="space-y-3">
          <Field label="Your takeaway (one line, in your own words)">
            <Textarea rows={2} value={take} onChange={(e) => setTake(e.target.value)} placeholder="e.g. the columns of R are B's arrows written in A" />
          </Field>
          <Field label="What confused you (optional)" hint="Be specific: the tutor tackles this first.">
            <Textarea rows={2} value={conf} onChange={(e) => setConf(e.target.value)} placeholder="e.g. why the minus sign moves to the bottom row in R_Y" />
          </Field>
          {mark.error && <Callout tone="bad">{errorText(mark.error)}</Callout>}
        </div>
      </Dialog>
    </>
  );
}

// --- pre-quiz ------------------------------------------------------------------------------------------
export function PrequizDialog({ open, onOpenChange, track, n, step }: { open: boolean; onOpenChange: (o: boolean) => void; track: string; n: number; step: Extract<UnitStep, { kind: "prequiz" }> }) {
  const qc = useQueryClient();
  const [answers, setAnswers] = useState<string[]>(() => step.questions.map((_, i) => step.answers[i] ?? ""));
  const save = useMutation({
    mutationFn: () => api.post(`/api/tracks/${track}/lessons/${n}/prequiz`, { answers }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["unit", track, n] });
      qc.invalidateQueries({ queryKey: ["lessons"] });
      onOpenChange(false);
    },
  });
  return (
    <Dialog
      open={open}
      onOpenChange={onOpenChange}
      title={`Lesson ${n} pre-quiz`}
      description="Guess before you study: a wrong guess is fine, and helps you notice the answer when you read. Not graded; the tutor sees your answers."
      wide
      footer={<Button variant="primary" onClick={() => save.mutate()} loading={save.isPending}>Save answers</Button>}
    >
      <ol className="space-y-4">
        {step.questions.map((q, i) => (
          <li key={i} className="space-y-1.5">
            <div className="text-[13.5px] font-medium">{i + 1}. {q}</div>
            <Textarea rows={2} value={answers[i] ?? ""} onChange={(e) => setAnswers((a) => a.map((x, j) => (j === i ? e.target.value : x)))} placeholder="Your best guess" />
          </li>
        ))}
      </ol>
      {save.error && <Callout tone="bad" className="mt-3">{errorText(save.error)}</Callout>}
    </Dialog>
  );
}

// --- section videos ----------------------------------------------------------------------------------
interface RenderStatus {
  status: "idle" | "running" | "ok" | "error";
  output: string;
  elapsed_s?: number;
  video?: SectionVideo;
}

/** One section video: the joined mp4 if rendered, else a Render button (renders every scene, then joins them). */
export function SectionVideoPlayer({ video, compact }: { video: SectionVideo; compact?: boolean }) {
  const qc = useQueryClient();
  const status = useQuery({
    queryKey: ["video-render", video.id],
    queryFn: () => api.get<RenderStatus>("/api/videos/render", { id: video.id }),
    refetchInterval: (q) => (q.state.data?.status === "running" ? 1500 : false),
  });
  const start = useMutation({
    mutationFn: (force: boolean) => api.post("/api/videos/render", { id: video.id, quality: "medium", force }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["video-render", video.id] }),
  });
  const s = status.data;
  const running = s?.status === "running";
  const full = s?.video?.full ?? video.full;
  const finished = s?.status === "ok" ? s.video?.full?.mtime : undefined;
  // a render just finished: refresh the video lists (unit checklists, reader) so they show the new mp4
  useEffect(() => {
    if (finished) {
      qc.invalidateQueries({ queryKey: ["videos"] });
      qc.invalidateQueries({ queryKey: ["unit"] });
    }
  }, [finished, qc]);
  const lines = (s?.output ?? "").trim().split("\n");
  const doneScenes = lines.filter((l) => l.trim().startsWith("ok ") || l.trim().startsWith("...")).length;
  return (
    <div className="space-y-2">
      {!compact && <div className="text-[12.5px] text-ink2">{video.summary}</div>}
      {full && !running ? (
        <video key={`${full.path}@${full.mtime}`} src={`${fileUrl(full.path)}&v=${full.mtime}`} controls playsInline preload="metadata" title={video.title} className="w-full rounded-lg bg-black" />
      ) : running ? (
        <div className="space-y-1 rounded-lg border border-line p-3">
          <Progress value={Math.max(0, doneScenes - 1)} max={video.scenes.length} />
          <div className="text-[11.5px] text-ink2">Rendering {video.scenes.length} scenes, then joining them… {Math.round(s?.elapsed_s ?? 0)} s</div>
          <Button size="sm" variant="ghost" onClick={() => api.post("/api/videos/render/stop", { id: video.id }).then(() => qc.invalidateQueries({ queryKey: ["video-render", video.id] }))}><Square className="h-3 w-3" /> Stop</Button>
        </div>
      ) : (
        <div className="flex flex-col items-center gap-2 rounded-lg border border-dashed border-line py-4 text-center">
          <div className="text-[12.5px] text-ink2">{video.exists ? `Not rendered yet (${video.scenes.length} scenes, a few minutes at 720p).` : "This video hasn't been written yet."}</div>
          {video.exists && (
            <Button size="sm" variant="primary" onClick={() => start.mutate(false)} loading={start.isPending}>
              <Clapperboard className="h-3.5 w-3.5" /> Render video
            </Button>
          )}
        </div>
      )}
      {full && video.stale && !running && (
        <div className="flex items-center gap-2 text-[12px] text-ink2">
          The scene file changed since this was rendered.
          <Button size="sm" variant="ghost" onClick={() => start.mutate(false)}>Re-render</Button>
        </div>
      )}
      {s?.status === "error" && <Callout tone="bad" title="The render stopped with an error"><pre className="max-h-40 overflow-auto whitespace-pre-wrap font-mono text-[11px]">{lines.slice(-8).join("\n")}</pre></Callout>}
      {start.error && <Callout tone="bad">{errorText(start.error)}</Callout>}
    </div>
  );
}

/** A dialog with one or more section videos (e.g. all the videos of a Craig section). */
export function VideosDialog({ videos, title, open, onOpenChange }: { videos: SectionVideo[]; title: string; open: boolean; onOpenChange: (o: boolean) => void }) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange} title={title} description="3Blue1Brown-style, with captions. Watch before reading: it's the picture; the book is the notation." wide>
      <div className="space-y-5">
        {videos.map((v) => (
          <div key={v.id} className="space-y-1.5">
            <div className="flex items-center gap-2">
              <span className="font-semibold">{v.title}</span>
              <span className="ml-auto"><VideoWatched video={v} /></span>
            </div>
            <SectionVideoPlayer video={v} />
          </div>
        ))}
      </div>
    </Dialog>
  );
}

function VideoWatched({ video }: { video: SectionVideo }) {
  const log = useStudyLog("video");
  const e = log.data?.entries.find((x) => x.ref === video.id);
  return <MarkButton kind="video" ref_={video.id} label={video.title} verb="watched" status={e?.status ?? "todo"} takeaway={e?.takeaway} confusion={e?.confusion} />;
}

// --- a lesson's unit --------------------------------------------------------------------------------------
const ICON = { prequiz: ListChecks, video: Clapperboard, book: BookOpen, lecture: PlayCircle, link: Link2, lesson: GraduationCap } as const;

/** The unit as a checklist, in study order, each with its action. */
export function UnitChecklist({ track, n, onLecture }: { track: string; n: number; onLecture: (s: Extract<UnitStep, { kind: "lecture" }>) => void }) {
  const unit = useUnit(track, n);
  const [quiz, setQuiz] = useState(false);
  const [videos, setVideos] = useState<SectionVideo[] | null>(null);
  if (!unit.data) return null;
  const { steps, done, total } = unit.data;
  return (
    <div className="space-y-2">
      <div className="flex items-center gap-2">
        <Progress value={done} max={total || 1} tone={done === total ? "good" : "accent"} className="flex-1" />
        <span className="text-[11.5px] tabular text-ink2">{done}/{total} before the lesson</span>
      </div>
      <ol className="space-y-1">
        {steps.map((s, i) => {
          const Icon = ICON[s.kind];
          const isDone = s.status === "done";
          return (
            <li key={`${s.kind}-${s.ref}-${i}`} className={cn("flex items-start gap-2 rounded-md px-1.5 py-1 text-[12.5px]", s.kind === "lesson" && "border-t border-line pt-2")}>
              <span className={cn("mt-0.5 grid h-4 w-4 shrink-0 place-items-center", isDone ? "text-good" : "text-muted")}>
                {isDone ? <CheckCircle2 className="h-4 w-4" /> : <Icon className="h-3.5 w-3.5" />}
              </span>
              <div className="min-w-0 flex-1">
                {s.kind === "prequiz" ? (
                  <button className="text-left text-accent hover:underline" onClick={() => setQuiz(true)}>{isDone ? "Pre-quiz (answered: review)" : `${s.label} (${s.questions.length} questions)`}</button>
                ) : s.kind === "video" ? (
                  <button className="text-left text-accent hover:underline" onClick={() => setVideos([s.video])}>{s.label}</button>
                ) : s.kind === "book" ? (
                  <Link to={`/read/${s.book}?page=${s.page ?? 1}`} className="text-accent hover:underline">{s.label}{s.page ? ` · p. ${s.page}` : ""}</Link>
                ) : s.kind === "link" ? (
                  <a href={s.url} target="_blank" rel="noopener noreferrer" className="text-accent hover:underline">{s.label}</a>
                ) : s.kind === "lecture" ? (
                  <button className="text-left text-accent hover:underline" onClick={() => onLecture(s)}>
                    {s.label} <span className="tabular text-ink2">· {segmentClock(s)}</span>
                  </button>
                ) : (
                  <span className="font-medium">{s.label}</span>
                )}
                {"optional" in s && s.optional && <Badge className="ml-1.5">optional</Badge>}
                {(s.kind === "book" || s.kind === "lecture" || s.kind === "video" || s.kind === "link") && s.confusion && <div className="mt-0.5 text-[11.5px] text-ink2">Confused by: {s.confusion}</div>}
              </div>
              {(s.kind === "book" || s.kind === "lecture" || s.kind === "video" || s.kind === "link") && (
                <MarkButton
                  size="icon"
                  className="h-6 w-6"
                  kind={s.kind === "book" ? s.book : s.kind}
                  ref_={s.ref}
                  label={s.label}
                  verb={s.kind === "book" || s.kind === "link" ? "read" : "watched"}
                  status={s.status}
                  takeaway={s.takeaway}
                  confusion={s.confusion}
                />
              )}
            </li>
          );
        })}
      </ol>
      {steps[0]?.kind === "prequiz" && <PrequizDialog open={quiz} onOpenChange={setQuiz} track={track} n={n} step={steps[0]} />}
      <VideosDialog videos={videos ?? []} title={videos?.[0]?.title ?? ""} open={!!videos} onOpenChange={(o) => !o && setVideos(null)} />
    </div>
  );
}
