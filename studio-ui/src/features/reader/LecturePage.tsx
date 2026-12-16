import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, ChevronLeft, ChevronRight, MessageCircleQuestion, PlayCircle, Search } from "lucide-react";
import { api } from "@/lib/api";
import { useStudio } from "@/lib/store";
import { Badge, Button, Callout, Card, Input, Loading } from "@/components/ui";
import { MarkButton, segmentClock, type LectureSegment } from "@/features/study/study";
import { VideoEmbed } from "@/components/VideoEmbed";
import { cn } from "@/lib/utils";

function highlight(text: string, q: string) {
  if (!q) return text;
  const parts = text.split(new RegExp(`(${q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")})`, "ig"));
  return parts.map((p, i) => (i % 2 ? <mark key={i} className="rounded bg-warn/40 px-0.5 text-ink">{p}</mark> : p));
}

export default function LecturePage() {
  const n = Number(useParams().n);
  const nav = useNavigate();
  const askTutor = useStudio((s) => s.askTutor);
  const patchPage = useStudio((s) => s.patchPage);
  const [q, setQ] = useState("");
  const [sp] = useSearchParams();
  const t0 = sp.get("t");
  // Where the player starts: ?t= (from a lesson's lecture minutes), or a segment picked below
  const [jump, setJump] = useState<number | undefined>(t0 != null && !Number.isNaN(Number(t0)) ? Math.max(0, Number(t0) - 20) : undefined);
  const segs = useQuery({
    queryKey: ["lecture-segments", n],
    queryFn: () => api.get<{ segments: LectureSegment[]; whole: { status: "done" | "todo"; takeaway: string; confusion: string } }>(`/api/lectures/${n}/segments`),
  });
  const { data, isLoading, error } = useQuery({
    queryKey: ["lecture", n],
    queryFn: () => api.get<{ n: number; title: string; paragraphs: string[]; video_page: string; video: { id: string; duration_s: number } | null }>(`/api/lectures/${n}`),
  });
  useEffect(() => {
    patchPage({ lecture: n });
  }, [n, patchPage]);
  const hits = useMemo(() => (q ? (data?.paragraphs ?? []).filter((p) => p.toLowerCase().includes(q.toLowerCase())).length : 0), [q, data]);

  const onMouseUp = () => {
    const t = window.getSelection()?.toString().trim();
    if (t) patchPage({ selection: { text: t } });
  };

  if (isLoading) return <Loading />;
  if (error || !data) return <div className="p-8"><Callout tone="bad">Transcript not found.</Callout></div>;
  const transcript = (
    <Card className="px-6 py-5" onMouseUp={onMouseUp}>
      <div className="space-y-3 text-[14.5px] leading-relaxed">
        {data.paragraphs.map((p, i) => {
          const m = /^(Instructor \([^)]+\)|Student|[A-Z][a-z]+ Speaker):\s*(.*)$/.exec(p);
          if (q && !p.toLowerCase().includes(q.toLowerCase())) return null;
          return (
            <p key={i}>
              {m ? (
                <>
                  <span className="mr-1.5 text-[12px] font-semibold uppercase tracking-wide text-accent">{m[1].startsWith("Instructor") ? "Khatib" : m[1]}</span>
                  {highlight(m[2], q)}
                </>
              ) : (
                highlight(p, q)
              )}
            </p>
          );
        })}
      </div>
    </Card>
  );
  return (
    <div className={cn("mx-auto px-6 py-5", data.video ? "max-w-[1500px]" : "max-w-[860px]")}>
      <div className="mb-4 flex flex-wrap items-center gap-2">
        <Link to="/library"><Button variant="ghost" size="icon" aria-label="Back"><ArrowLeft className="h-4 w-4" /></Button></Link>
        <div>
          <div className="text-[12.5px] text-ink2">CS223A Introduction to Robotics · Oussama Khatib · Stanford</div>
          <h1 className="text-[22px] font-semibold tracking-tight">Lecture {n}</h1>
        </div>
        <div className="ml-auto flex items-center gap-1.5">
          <Button variant="ghost" size="sm" disabled={n <= 1} onClick={() => nav(`/lecture/${n - 1}`)}><ChevronLeft className="h-4 w-4" /> Lecture {n - 1 || ""}</Button>
          <Button variant="ghost" size="sm" disabled={n >= 16} onClick={() => nav(`/lecture/${n + 1}`)}>Lecture {n < 16 ? n + 1 : ""} <ChevronRight className="h-4 w-4" /></Button>
          <Button
            variant="outline"
            size="sm"
            onClick={() => {
              const sel = window.getSelection()?.toString().trim();
              askTutor({ question: sel ? `Explain this part of Lecture ${n}: "${sel.slice(0, 600)}"` : `Summarise Lecture ${n} in 8 bullets and list the equations I should know.`, context: { lecture: n, selection: sel ? { text: sel } : undefined, extra: sel ? undefined : data.paragraphs.join("\n").slice(0, 3800) } });
            }}
          >
            <MessageCircleQuestion className="h-3.5 w-3.5" /> Ask tutor
          </Button>
        </div>
      </div>
      <div className={cn(data.video && "grid gap-5 xl:grid-cols-[minmax(0,1.35fr)_minmax(380px,1fr)]")}>
        {data.video && (
          <div className="xl:sticky xl:top-4 xl:self-start">
            <VideoEmbed key={`${n}@${jump ?? "saved"}`} id={data.video.id} title={`CS223A Lecture ${n}`} durationS={data.video.duration_s} start={jump} />
            <div className="mt-2 text-[12px] text-muted">Streaming from Stanford's YouTube channel. Select transcript text on the right, then press <b>Ask tutor</b> to ask about that part.</div>
            {segs.data && (
              <Card className="mt-3 p-3">
                <div className="mb-1.5 flex items-center gap-2 text-[13px] font-semibold">
                  Minutes your lessons use
                  <span className="ml-auto"><MarkButton kind="lecture" ref_={String(n)} label={`Lecture ${n}`} verb="watched" status={segs.data.whole.status} takeaway={segs.data.whole.takeaway} confusion={segs.data.whole.confusion} /></span>
                </div>
                {!segs.data.segments.length && <div className="text-[12px] text-muted">No lesson points at this lecture yet.</div>}
                <ol className="space-y-1">
                  {segs.data.segments.map((g) => (
                    <li key={`${g.track}-${g.lesson}-${g.ref}`} className="flex items-center gap-2 text-[12.5px]">
                      <button className="flex min-w-0 flex-1 items-center gap-1.5 text-left text-accent hover:underline" onClick={() => setJump(Math.max(0, g.start_s - 20))}>
                        <PlayCircle className="h-3.5 w-3.5 shrink-0" />
                        <span className="tabular">{segmentClock(g)}</span>
                        <span className="truncate text-ink2">Lesson {g.lesson}: {g.lesson_title}</span>
                      </button>
                      {g.optional && <Badge>optional</Badge>}
                      <MarkButton size="icon" className="h-6 w-6" kind="lecture" ref_={g.ref} label={g.label} verb="watched" status={g.status} takeaway={g.takeaway} confusion={g.confusion} />
                    </li>
                  ))}
                </ol>
                <div className="mt-1.5 text-[11px] text-muted">Times are estimated from the transcript (≈); playback starts 20 s early.</div>
              </Card>
            )}
          </div>
        )}
        <div className="min-w-0">
          <div className="sticky top-0 z-10 -mx-2 mb-3 bg-plane/90 px-2 py-2 backdrop-blur">
            <div className="relative">
              <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted" />
              <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Find in transcript" className="pl-9" />
              {q && <span className="absolute right-3 top-2 text-[12px] text-muted">{hits} paragraphs</span>}
            </div>
          </div>
          {data.video ? <div className="xl:max-h-[calc(100vh-190px)] xl:overflow-auto xl:pr-1">{transcript}</div> : transcript}
        </div>
      </div>
    </div>
  );
}
