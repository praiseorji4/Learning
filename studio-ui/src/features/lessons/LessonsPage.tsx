import { Link, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, BookOpen, CheckCircle2, CircleDashed, Clapperboard, Code2, Compass, Eye, FlaskConical, GraduationCap, Lightbulb, Link2, ListChecks, MessageSquareText, Play, PlayCircle, Puzzle, Shapes, Sigma, Stethoscope } from "lucide-react";
import { api } from "@/lib/api";
import { cn, relTime } from "@/lib/utils";
import { Badge, Button, Card, Loading, Progress } from "@/components/ui";

export interface Lesson {
  n: number;
  title: string;
  learn: string;
  file: string;
  path: string;
  /** Guided lessons (micro-ROS): the lesson's own steps, done on its page without the tutor */
  do?: { text: string; cmd?: string; see?: string; if?: { you_see: string; do: string }[] }[];
  prequiz?: string[];
  check?: string[];
  /** shown under "Compare with" once your own answer is saved */
  check_answers?: string[];
  /** the longer explanation, on the laptop */
  reference?: string;
  /** Read the code: blocks cut from the real source file, each with questions and hidden answers */
  read?: { file: string; code: string | null; first_line?: number; last_line?: number; problem?: string; explain?: string; q: string[]; a: string[] }[];
  /** the lesson's narrated video (videos/<book>/videos.yaml); video_info is filled in by the server */
  video?: string;
  video_info?: { id: string; title: string; summary: string; file: string; full: { path: string; mtime: number } | null };
  /** teaching, read before any question: prose, and maybe code cut from a file and a command to try */
  teach?: { title: string; text: string; file?: string; code?: string | null; first_line?: number; last_line?: number; problem?: string; cmd?: string; see?: string }[];
  /** Write it yourself: rebuild the lesson's file from a skeleton or a blank file, then compare */
  make?: { text: string; skeleton?: string; steps?: { text: string; cmd?: string; see?: string; if?: { you_see: string; do: string }[] }[] };
  readings: { book?: string; ref?: string; page?: number; url?: string; id?: string; lecture?: number; from_min?: number; to_min?: number; optional?: boolean; label: string }[];
  /** Steps of the unit done before the lesson (pre-quiz, videos, Craig, lecture minutes; optional ones excluded) */
  unit?: { done: number; total: number };
  /** Learn ManimGL: the manimlib files this lesson reads */
  source?: string[];
  status: "not started" | "in progress" | "done";
  conv_id: string | null;
  updated: string | null;
  file_exists: boolean;
}

export interface TrackInfo {
  id: string;
  title: string;
  short: string;
  subtitle: string;
  dir: string;
  week: number | null;
  steps: string[];
  count?: number;
  done?: number;
  next?: number | null;
}

export interface LessonList {
  track: TrackInfo;
  lessons: Lesson[];
  next: number | null;
  helpers_exists: boolean;
}

export function readingHref(r: Lesson["readings"][number]) {
  if (r.lecture) return `/lecture/${r.lecture}${r.from_min != null ? `?t=${Math.round(r.from_min * 60)}` : ""}`;
  return `/read/${r.book}?page=${r.page ?? 1}`;
}

/** One reading on the lesson list: web readings open in a new tab, books and lectures stay in Studio. */
export function ReadingChip({ r }: { r: Lesson["readings"][number] }) {
  const icon = r.lecture ? <PlayCircle className="h-3 w-3" /> : r.url ? <Link2 className="h-3 w-3" /> : <BookOpen className="h-3 w-3" />;
  const badge = <Badge className="hover:bg-ink/10">{icon} {r.label}</Badge>;
  if (r.url != null) {
    if (!/^https:\/\//.test(r.url)) return badge;
    return (
      <a href={r.url} target="_blank" rel="noopener noreferrer">
        {badge}
      </a>
    );
  }
  return <Link to={readingHref(r)}>{badge}</Link>;
}

/** Link to a lesson: CS223A keeps its short /lessons/N links. */
export const lessonHref = (track: string, n: number) => (track === "cs223a" ? `/lessons/${n}` : `/lessons/${track}/${n}`);

export const STEP_HELP: Record<string, { icon: typeof Shapes; text: string }> = {
  Diagnostic: { icon: Stethoscope, text: "≤3 questions on what you covered; what you know becomes a recap" },
  Picture: { icon: Shapes, text: "the idea in words, no notation yet" },
  Predict: { icon: Lightbulb, text: "you answer first; the tutor waits" },
  Run: { icon: Play, text: "read the code, then run it or render the animation" },
  Symbols: { icon: Sigma, text: "connect the picture to the slide notation" },
  Source: { icon: Code2, text: "find the manimlib lines that did what you saw" },
  Docs: { icon: BookOpen, text: "find the docs section that explains what you saw" },
  "Why here": { icon: Compass, text: "the question of the unit this paper answers" },
  Read: { icon: BookOpen, text: "the key section: picture, then equation, then a tiny case" },
  Explain: { icon: MessageSquareText, text: "you explain the method back in your own words" },
  Implement: { icon: Code2, text: "agree what the unit exercise builds; you write it" },
  Check: { icon: FlaskConical, text: "asserts confirm it" },
  Guess: { icon: Lightbulb, text: "type your guesses before the board runs anything" },
  Do: { icon: Play, text: "numbered steps with the commands, what you should see, and what to do if you don't" },
  Answer: { icon: ListChecks, text: "answer in your own words, then compare with the answer shown" },
  "What stuck": { icon: MessageSquareText, text: "one line to keep, which Mark done writes to progress.md" },
  "Break it": { icon: Puzzle, text: "change one number, predict again" },
  Questions: { icon: MessageSquareText, text: "answers only after you try" },
};

const FLOW: { icon: typeof Shapes; label: string; time: string; text: string }[] = [
  { icon: ListChecks, label: "Pre-quiz", time: "2 min", text: "guess 3 answers first: it primes what to look for" },
  { icon: Clapperboard, label: "Section video", time: "2–4 min", text: "the picture, before any notation" },
  { icon: BookOpen, label: "Craig", time: "20–40 min", text: "the main text: notation and derivations" },
  { icon: PlayCircle, label: "Lecture minutes", time: "10–25 min", text: "only the matching part, at 1.25–1.5×" },
  { icon: GraduationCap, label: "Studio lesson", time: "20–40 min", text: "diagnose, then predict, run, break it" },
];

export const ABOUT: Record<string, React.ReactNode> = {
  cs223a: (
    <>
      Week 1 foundation, Stanford CS223A. From Lesson 2 the visuals are 3Blue1Brown-style ManimGL animations: open them live (drag to orbit) or render them to a video right in the lesson.
    </>
  ),
  manim: (
    <>
      A side track: learn 3Blue1Brown's own animation engine by reading its source in <code className="font-mono text-[12px]">third_party/manim</code>, building the frames, matrices and 3D views the CS223A lessons use.
    </>
  ),
  mujoco: (
    <>
      The simulator the programme runs on, learned with the MuJoCo docs open and checked against your own maths. Lessons 1 and 2 are Sim Lab S0 and S1. Lesson 3 feeds units 1 and 2, lesson 4 feeds unit 3.
    </>
  ),
  cyberwave: (
    <>
      The platform SignBridge runs on, learned with the Cyberwave docs open. Lessons 1 and 2 drive the SO-101 twin in the free playground and then in simulation. Lesson 3 pairs the Pi and moves the real arm, once it arrives.
    </>
  ),
  microros: (
    <>
      The Yahboom board from a counter to one wheel, on this laptop with ROS 2 Lyrical. Each lesson is one page and a terminal. Every step says what you should see and what to do when you don't, and the same pages are on the hub's Study page on your phone.
    </>
  ),
  papers: (
    <>
      One paper per unit, read for the question that unit asks. Each lesson says why the paper is read there and which later unit it feeds.
    </>
  ),
};

export default function LessonsPage() {
  const [sp, setSp] = useSearchParams();
  const track = sp.get("track") ?? "cs223a";
  const tracks = useQuery({ queryKey: ["tracks"], queryFn: () => api.get<{ tracks: TrackInfo[] }>("/api/tracks") });
  const { data, isLoading } = useQuery({ queryKey: ["lessons", track], queryFn: () => api.get<LessonList>(`/api/tracks/${track}/lessons`) });
  if (isLoading || !data) return <Loading />;
  const t = data.track;
  const guided = data.lessons.some((l) => !!l.do?.length);
  const done = data.lessons.filter((l) => l.status === "done").length;
  return (
    <div className="mx-auto max-w-[1100px] space-y-5 px-6 py-6">
      <div className="grid gap-2.5 sm:grid-cols-2" role="tablist" aria-label="Lesson tracks">
        {(tracks.data?.tracks ?? [t]).map((x) => (
          <button
            key={x.id}
            role="tab"
            aria-selected={x.id === track}
            onClick={() => setSp(x.id === "cs223a" ? {} : { track: x.id })}
            className={cn("flex items-start gap-3 rounded-xl border p-3.5 text-left transition-colors", x.id === track ? "border-accent/60 bg-accent-soft/50" : "border-line bg-surface hover:bg-ink/[0.03]")}
          >
            {x.id === "manim" ? <Clapperboard className="mt-0.5 h-5 w-5 text-accent" /> : <GraduationCap className="mt-0.5 h-5 w-5 text-accent" />}
            <div className="min-w-0 flex-1">
              <div className="font-semibold">{x.title}</div>
              <div className="text-[12.5px] text-ink2">{x.subtitle}</div>
            </div>
            {x.count != null && <span className="text-[12px] tabular text-ink2">{x.done}/{x.count}</span>}
          </button>
        ))}
      </div>

      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <div className="text-[13px] text-ink2">{t.week ? `Week ${t.week} · ` : ""}{t.title}</div>
          <h1 className="text-[24px] font-semibold tracking-tight">{t.subtitle.charAt(0).toUpperCase() + t.subtitle.slice(1)}</h1>
        </div>
        <div className="text-[13px] text-ink2"><span className="font-semibold text-ink tabular">{done}/{data.lessons.length}</span> lessons done</div>
      </div>

      {t.id === "cs223a" && (
        <Card className="p-4">
          <div className="mb-3 flex items-center gap-2 font-semibold"><ListChecks className="h-4 w-4 text-accent" /> One pass per topic: each source has one job</div>
          <ol className="grid gap-2 sm:grid-cols-2 lg:grid-cols-5">
            {FLOW.map((x, i) => (
              <li key={x.label} className="flex items-start gap-2 rounded-lg bg-ink/[0.03] px-3 py-2">
                <x.icon className="mt-0.5 h-4 w-4 shrink-0 text-accent" />
                <div className="text-[12.5px]"><span className="font-semibold">{i + 1}. {x.label}</span> <span className="text-ink2">{x.time}</span><div className="text-ink2">{x.text}</div></div>
              </li>
            ))}
          </ol>
          <div className="mt-3 text-[12.5px] text-ink2">Open a lesson to see its checklist. Tick each item with a one-line takeaway (and anything that confused you): the tutor reads them, asks at most 3 diagnostic questions, and spends the lesson on prediction, code and breaking things rather than re-explaining what you've read.</div>
        </Card>
      )}

      <Card className="p-4">
        <div className="mb-3 flex items-center gap-2 font-semibold"><GraduationCap className="h-4 w-4 text-accent" /> How every lesson runs</div>
        <ol className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
          {(guided ? t.steps : ["Diagnostic", ...t.steps]).map((label, i) => {
            const s = STEP_HELP[label] ?? STEP_HELP.Picture;
            return (
              <li key={label} className="flex items-start gap-2 rounded-lg bg-ink/[0.03] px-3 py-2">
                <s.icon className="mt-0.5 h-4 w-4 shrink-0 text-accent" />
                <div className="text-[12.5px]"><span className="font-semibold">{guided ? i + 1 : i}. {label}</span> <span className="text-ink2">: {s.text}</span></div>
              </li>
            );
          })}
        </ol>
        <div className="mt-3 text-[12.5px] text-ink2">
          {ABOUT[t.id]} {guided ? (
            <>One lesson per sitting. Mark done adds the lesson, with your guesses and answers, to <code className="font-mono text-[12px]">{t.dir}/progress.md</code>.</>
          ) : (
            <>One lesson per sitting. The tutor follows <code className="font-mono text-[12px]">{t.dir}/TUTOR_PROMPT.md</code>, writes the lesson code into <code className="font-mono text-[12px]">{t.dir}/</code> for you to read and run, and remembers what you got right and wrong in <code className="font-mono text-[12px]">progress.md</code>.</>
          )}
        </div>
      </Card>

      {!data.lessons.length && <Card className="p-6 text-[13px] text-ink2">No lessons in <code>{t.dir}/lessons.yaml</code> yet.</Card>}
      <div className="space-y-2.5">
        {data.lessons.map((l) => {
          const isNext = l.n === data.next;
          return (
            <Card key={l.n} className={cn("flex flex-wrap items-center gap-4 p-4", isNext && "ring-1 ring-accent/50")}>
              <div className={cn("grid h-10 w-10 shrink-0 place-items-center rounded-full text-[15px] font-semibold", l.status === "done" ? "bg-good/10 text-good" : isNext ? "bg-accent text-accent-ink" : "bg-ink/[0.06] text-ink2")}>
                {l.status === "done" ? <CheckCircle2 className="h-5 w-5" /> : l.n}
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-semibold">Lesson {l.n}: {l.title}</span>
                  {l.status === "in progress" && <Badge tone="accent"><CircleDashed className="h-3 w-3" /> in progress</Badge>}
                  {l.status === "done" && <Badge tone="good">done</Badge>}
                  {isNext && l.status === "not started" && <Badge tone="accent">next</Badge>}
                </div>
                <div className="text-[13px] text-ink2">{l.learn}</div>
                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  {l.readings.filter((r) => !r.optional).map((r, i) => (
                    <ReadingChip key={i} r={r} />
                  ))}
                  {l.file_exists && <Badge tone="good"><Eye className="h-3 w-3" /> {l.file}</Badge>}
                </div>
                {!!l.unit?.total && !l.do?.length && l.status !== "done" && (
                  <div className="mt-2 flex max-w-[360px] items-center gap-2">
                    <Progress value={l.unit.done} max={l.unit.total} tone={l.unit.done === l.unit.total ? "good" : "accent"} />
                    <span className="shrink-0 text-[11.5px] tabular text-ink2">{l.unit.done}/{l.unit.total} before the lesson</span>
                  </div>
                )}
              </div>
              <div className="flex flex-col items-end gap-1">
                <Link to={lessonHref(t.id, l.n)}>
                  <Button variant={isNext ? "primary" : "secondary"}>
                    {l.status === "not started" ? "Start" : l.status === "done" ? "Review" : "Continue"} <ArrowRight className="h-4 w-4" />
                  </Button>
                </Link>
                {l.updated && <span className="text-[11px] text-muted">{relTime(l.updated)}</span>}
              </div>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
