import { NavLink } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Bot, BookOpen, FlaskConical, GraduationCap, LayoutDashboard, LifeBuoy, NotebookPen, Settings } from "lucide-react";
import { api } from "@/lib/api";
import type { WeekSummary } from "@/lib/types";
import { cn } from "@/lib/utils";

const main = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/guide", label: "Guide", icon: LifeBuoy },
  { to: "/lessons", label: "Lessons", icon: GraduationCap },
  { to: "/library", label: "Library", icon: BookOpen },
  { to: "/notes", label: "Notes", icon: NotebookPen },
  { to: "/robot", label: "Robot", icon: Bot },
  { to: "/eval", label: "Evaluation", icon: FlaskConical },
];

function statusDot(s: WeekSummary) {
  const st = s.status.toLowerCase();
  if (st === "done") return "bg-good";
  if (st.includes("block")) return "bg-bad";
  if (st.includes("progress")) return "bg-accent";
  return "bg-ink/20";
}

export function Sidebar() {
  const { data } = useQuery({
    queryKey: ["weeks"],
    queryFn: () => api.get<{ current: number; weeks: WeekSummary[] }>("/api/weeks"),
    staleTime: 30_000,
  });
  const link = ({ isActive }: { isActive: boolean }) =>
    cn(
      "flex items-center gap-2.5 rounded-lg px-2.5 h-8 text-[13.5px] transition-colors",
      isActive ? "bg-accent-soft text-accent font-medium" : "text-ink2 hover:bg-ink/[0.05] hover:text-ink",
    );
  return (
    <aside className="hidden md:flex w-[232px] shrink-0 flex-col border-r border-line bg-surface">
      <div className="flex items-center gap-2.5 px-4 h-14 border-b border-line">
        <img src="/favicon.svg" alt="" className="h-7 w-7" />
        <div className="leading-tight">
          <div className="font-semibold text-[14px]">Study Studio</div>
          <div className="text-[11.5px] text-muted">Manipulation → Robot learning</div>
        </div>
      </div>
      <nav className="flex-1 overflow-auto px-2.5 py-3 space-y-0.5" aria-label="Main">
        {main.map((m) => (
          <NavLink key={m.to} to={m.to} end={m.end} className={link}>
            <m.icon className="h-4 w-4" />
            {m.label}
          </NavLink>
        ))}
        <div className="pt-4 pb-1 px-2.5 text-[11px] font-semibold uppercase tracking-wide text-muted">Weeks</div>
        {(data?.weeks ?? []).map((w) => (
          <NavLink key={w.week} to={`/week/${w.week}`} className={link} title={w.title}>
            <span className={cn("h-2 w-2 rounded-full shrink-0", statusDot(w))} aria-hidden />
            <span className="tabular w-5 text-muted text-[12px]">{w.week}</span>
            <span className="truncate">{w.title}</span>
            {data?.current === w.week && (
              <span className="ml-auto text-[10px] font-semibold uppercase text-accent">now</span>
            )}
          </NavLink>
        ))}
      </nav>
      <div className="border-t border-line px-2.5 py-2">
        <NavLink to="/settings" className={link}>
          <Settings className="h-4 w-4" /> Settings
        </NavLink>
      </div>
    </aside>
  );
}
