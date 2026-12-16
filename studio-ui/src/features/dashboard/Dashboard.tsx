import { Link, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, CalendarClock, CheckCircle2, Circle, Clock, Flame, FlaskConical, GraduationCap, Hand, MessageCircleQuestion, PenLine, Sun, Target, TriangleAlert } from "lucide-react";
import { api } from "@/lib/api";
import { useStudio } from "@/lib/store";
import type { WeekSummary } from "@/lib/types";
import { cn, daysBetween, fmtDate, fmtDuration, fmtRange } from "@/lib/utils";
import { Badge, Button, Card, CardHeader, Loading, Progress, SectionTitle, StatTile, StatusBadge } from "@/components/ui";
import { StudyBars } from "@/components/charts";

interface TodayItem {
  kind: "lesson" | "exercise" | "notes";
  title: string;
  detail: string;
  link: string;
  minutes: number;
}

interface Dash {
  today: string;
  current: number;
  today_items: TodayItem[];
  next: { week: number; exercise: string | null; title: string; summary: string; where: string | null; overdue: boolean };
  weeks: WeekSummary[];
  signbridge: Record<string, string>[];
}

function Timeline({ weeks, current, today }: { weeks: WeekSummary[]; current: number; today: string }) {
  return (
    <div className="grid grid-cols-6 lg:grid-cols-12 gap-1.5">
      {weeks.map((w) => {
        const st = w.status.toLowerCase();
        const isCur = w.week === current;
        const past = w.end < today;
        const frac = isCur ? Math.min(1, Math.max(0, (daysBetween(w.start, today) + 1) / 7)) : 0;
        return (
          <Link
            key={w.week}
            to={`/week/${w.week}`}
            title={`Week ${w.week}: ${w.title} (${fmtRange(w.start, w.end)})`}
            className={cn(
              "group relative overflow-hidden rounded-lg border px-2 py-1.5 transition-colors hover:border-accent/50",
              isCur ? "border-accent bg-accent-soft/60" : "border-line bg-surface",
            )}
          >
            <div className="flex items-center justify-between">
              <span className={cn("text-[12px] font-semibold tabular", isCur ? "text-accent" : "text-ink2")}>W{w.week}</span>
              {st === "done" ? (
                <CheckCircle2 className="h-3.5 w-3.5 text-good" aria-label="done" />
              ) : st.includes("block") ? (
                <TriangleAlert className="h-3.5 w-3.5 text-bad" aria-label="blocked" />
              ) : past ? (
                <Clock className="h-3.5 w-3.5 text-serious" aria-label="past end date" />
              ) : (
                <Circle className="h-3.5 w-3.5 text-ink/20" aria-hidden />
              )}
            </div>
            <div className="text-[10.5px] text-muted truncate">{fmtRange(w.start, w.end)}</div>
            {isCur && <div className="absolute bottom-0 left-0 h-[3px] bg-accent" style={{ width: `${frac * 100}%` }} />}
          </Link>
        );
      })}
    </div>
  );
}

function WeekCard({ w, current }: { w: WeekSummary; current: number }) {
  return (
    <Link to={`/week/${w.week}`} className="block">
      <Card className={cn("h-full p-4 transition-colors hover:border-accent/40", w.week === current && "ring-1 ring-accent/40")}>
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <div className="text-[11.5px] text-muted">
              Week {w.week} · {fmtRange(w.start, w.end)}
            </div>
            <div className="font-semibold leading-snug mt-0.5">{w.title}</div>
          </div>
          <StatusBadge status={w.status} />
        </div>
        <div className="mt-2 text-[12.5px] text-ink2 line-clamp-2">{w.artifact}</div>
        <div className="mt-3 grid grid-cols-3 gap-3 text-[11.5px] text-ink2">
          <div>
            <div className="flex justify-between">
              <span>Exercises</span>
              <span className="tabular">{w.exercises_done}/{w.exercises_total}</span>
            </div>
            <Progress value={w.exercises_done} max={w.exercises_total} className="mt-1" />
          </div>
          <div>
            <div className="flex justify-between">
              <span>Tests</span>
              <span className="tabular">{w.tests_total ? `${w.tests_passed}/${w.tests_total}` : "–"}</span>
            </div>
            <Progress value={w.tests_passed} max={w.tests_total || 1} className="mt-1" tone="good" />
          </div>
          <div>
            <div className="flex justify-between">
              <span>Artifact</span>
              <span className="tabular">{w.artifacts_present}/{w.artifacts_total}</span>
            </div>
            <Progress value={w.artifacts_present} max={w.artifacts_total || 1} className="mt-1" tone="good" />
          </div>
        </div>
        {(w.headline || (w.result && !w.result.includes("__"))) && (
          <div className="mt-3 rounded-md bg-ink/[0.04] px-2 py-1 text-[12px] text-ink2 truncate">{w.result && !w.result.includes("__") ? w.result : w.headline}</div>
        )}
      </Card>
    </Link>
  );
}

function TodayCard({ items, week }: { items: TodayItem[]; week: number }) {
  const nav = useNavigate();
  const icon = (k: TodayItem["kind"]) =>
    k === "lesson" ? <GraduationCap className="h-4 w-4" /> : k === "notes" ? <PenLine className="h-4 w-4" /> : <Target className="h-4 w-4" />;
  const open = async (it: TodayItem) => {
    if (it.kind === "notes") {
      const r = await api.post<{ path: string }>("/api/notes/log", { week });
      nav(`/notes?week=${week}&file=${encodeURIComponent(r.path)}`);
    } else nav(it.link);
  };
  return (
    <Card>
      <CardHeader
        title="Today"
        subtitle="Do these in order. One at a time is plenty."
        icon={<Sun className="h-4 w-4" />}
        actions={<Link to="/guide" className="text-[12.5px] text-accent hover:underline">How this works</Link>}
      />
      <ol className="px-2 pb-2">
        {items.map((it, i) => (
          <li key={i}>
            <button onClick={() => open(it)} className="group flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left hover:bg-ink/[0.04]">
              <span className={cn("grid h-8 w-8 shrink-0 place-items-center rounded-full", i === 0 ? "bg-accent text-accent-ink" : "bg-ink/[0.06] text-ink2")}>{icon(it.kind)}</span>
              <span className="min-w-0 flex-1">
                <span className="block font-medium">{it.title}</span>
                <span className="block truncate text-[12.5px] text-ink2">{it.detail}</span>
              </span>
              <span className="hidden text-[12px] text-muted sm:block">~{it.minutes} min</span>
              <ArrowRight className="h-4 w-4 text-muted transition-transform group-hover:translate-x-0.5" />
            </button>
          </li>
        ))}
      </ol>
    </Card>
  );
}

export function Dashboard() {
  const nav = useNavigate();
  const askTutor = useStudio((s) => s.askTutor);
  const { data, isLoading } = useQuery({ queryKey: ["dashboard"], queryFn: () => api.get<Dash>("/api/dashboard") });
  const act = useQuery({
    queryKey: ["activity"],
    queryFn: () => api.get<{ series: { day: string; seconds: number }[]; streak_days: number; this_week_seconds: number; today_seconds: number }>("/api/activity/summary"),
    refetchInterval: 60_000,
  });
  if (isLoading || !data) return <Loading />;
  const cur = data.weeks.find((w) => w.week === data.current)!;
  const daysLeft = Math.max(0, daysBetween(data.today, cur.end));
  const done = data.weeks.filter((w) => w.status.toLowerCase() === "done").length;
  const n = data.next;
  const target = n.where === "robot" ? "/robot" : n.where === "eval" ? "/eval" : n.where === "lessons" ? "/lessons" : `/week/${n.week}?tab=exercises`;

  return (
    <div className="mx-auto max-w-[1280px] px-6 py-6 space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <div className="text-[13px] text-ink2">
            {new Date().toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" })}
          </div>
          <h1 className="text-[24px] font-semibold tracking-tight">
            Week {data.current}: {cur.title}
          </h1>
        </div>
        <div className="text-[13px] text-ink2">
          {daysLeft === 0 ? "Last day of this week" : `${daysLeft} day${daysLeft === 1 ? "" : "s"} left this week`} · ends {fmtDate(cur.end, { weekday: "short", day: "numeric", month: "short" })}
        </div>
      </div>

      {/* Today */}
      <TodayCard items={data.today_items} week={data.current} />

      {/* Next step */}
      <Card className="relative overflow-hidden">
        <div className="absolute inset-y-0 left-0 w-1 bg-accent" />
        <div className="flex flex-wrap items-center gap-4 p-5 pl-6">
          <div className="grid h-11 w-11 place-items-center rounded-xl bg-accent-soft text-accent">
            <Target className="h-5 w-5" />
          </div>
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-2 text-[12px] font-semibold uppercase tracking-wide text-accent">
              Next step
              {n.overdue && <Badge tone="serious">from Week {n.week}, past its end date</Badge>}
            </div>
            <div className="text-[17px] font-semibold mt-0.5">
              Week {n.week}
              {n.exercise ? ` · ${n.exercise}` : ""}: {n.title}
            </div>
            {n.summary && <div className="text-[13px] text-ink2 mt-0.5 line-clamp-2">{n.summary}</div>}
          </div>
          <div className="flex gap-2">
            <Button
              variant="outline"
              onClick={() => askTutor({ context: { week: n.week, exercise: n.exercise ?? undefined, include_tests: true }, question: n.exercise ? `I'm starting ${n.exercise} (${n.title}). Where should I begin, and what's the key idea?` : undefined })}
            >
              <MessageCircleQuestion className="h-4 w-4" /> Ask tutor
            </Button>
            <Button variant="primary" onClick={() => nav(target)}>
              Open <ArrowRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </Card>

      <div>
        <SectionTitle>Programme timeline</SectionTitle>
        <Timeline weeks={data.weeks} current={data.current} today={data.today} />
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <StatTile label="Weeks done" icon={<CheckCircle2 className="h-3.5 w-3.5" />} value={`${done} / 12`} sub="artifact + tests required" />
        <StatTile label="Studied today" icon={<Clock className="h-3.5 w-3.5" />} value={fmtDuration(act.data?.today_seconds ?? 0)} sub="active time in the app" />
        <StatTile label="This week" icon={<CalendarClock className="h-3.5 w-3.5" />} value={fmtDuration(act.data?.this_week_seconds ?? 0)} sub="since Monday" />
        <StatTile label="Streak" icon={<Flame className="h-3.5 w-3.5" />} value={`${act.data?.streak_days ?? 0} day${act.data?.streak_days === 1 ? "" : "s"}`} sub="days with ≥ 15 min" />
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="lg:col-span-2 space-y-3">
          <SectionTitle>Weeks</SectionTitle>
          <div className="grid gap-3 sm:grid-cols-2">
            {data.weeks
              .filter((w) => Math.abs(w.week - data.current) <= 1 || w.status.toLowerCase() !== "todo")
              .map((w) => (
                <WeekCard key={w.week} w={w} current={data.current} />
              ))}
          </div>
          <Link to={`/week/${Math.min(12, data.current + 2)}`} className="inline-flex items-center gap-1 text-[13px] text-accent hover:underline">
            Later weeks are in the sidebar <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
        <div className="space-y-4">
          <Card>
            <CardHeader title="Study time" subtitle="Last 28 days, minutes per day" icon={<Clock className="h-4 w-4" />} />
            <div className="px-3 pb-3">{act.data && <StudyBars data={act.data.series} />}</div>
          </Card>
          <Card>
            <CardHeader
              title="SignBridge"
              subtitle="Cyberwave Builders, Cohort 3 — parallel track"
              icon={<Hand className="h-4 w-4" />}
            />
            <div className="px-4 pb-4 space-y-2">
              {data.signbridge.map((s, i) => (
                <div key={i} className="flex items-center justify-between gap-2 text-[12.5px]">
                  <span className="truncate">{s["Sprint"]}</span>
                  <Badge tone={s["Status"]?.includes("waiting") ? "warn" : s["Status"] === "done" ? "good" : "neutral"}>{s["Status"]}</Badge>
                </div>
              ))}
              <a href="#" onClick={(e) => (e.preventDefault(), nav("/eval"))} className="inline-flex items-center gap-1 text-[12.5px] text-accent hover:underline">
                <FlaskConical className="h-3.5 w-3.5" /> Eval protocol uses the same harness
              </a>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
