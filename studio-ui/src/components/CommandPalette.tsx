// Ctrl+K: jump to weeks, books (incl. "craig 81" → page 81, "mr 5.3" → section), notes, actions.
import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Command } from "cmdk";
import { useQuery } from "@tanstack/react-query";
import { Bot, BookOpen, CalendarDays, FlaskConical, MessageCircleQuestion, NotebookPen, Play, Settings, Square, LayoutDashboard } from "lucide-react";
import { api } from "@/lib/api";
import { useStudio } from "@/lib/store";
import type { Book, WeekSummary } from "@/lib/types";

export function CommandPalette() {
  const { paletteOpen: open, setPaletteOpen: setOpen, askTutor } = useStudio();
  const nav = useNavigate();
  const [q, setQ] = useState("");
  const weeks = useQuery({
    queryKey: ["weeks"],
    queryFn: () => api.get<{ current: number; weeks: WeekSummary[] }>("/api/weeks"),
    enabled: open,
  });
  const lib = useQuery({ queryKey: ["library"], queryFn: () => api.get<{ books: Book[] }>("/api/library"), enabled: open });

  // "craig 81" / "mr 5.3" / "craig §3.4" quick jumps
  const quick = useMemo(() => {
    const m = /^\s*([a-z][\w-]*)\s+§?([\dA-Z.]+)\s*$/i.exec(q);
    if (!m || !lib.data) return null;
    const book = lib.data.books.find((b) => b.id === m[1].toLowerCase() || b.short.toLowerCase().startsWith(m[1].toLowerCase()));
    if (!book) return null;
    const ref = m[2];
    const page = book.sections[ref] ?? book.chapters[ref]?.page ?? (/^\d+$/.test(ref) ? Number(ref) : null);
    return page ? { book, page, label: book.sections[ref] ? `§${ref}` : book.chapters[ref] ? `Ch. ${ref}` : `p. ${ref}` } : null;
  }, [q, lib.data]);

  const go = (path: string) => {
    setOpen(false);
    setQ("");
    nav(path);
  };
  const run = (fn: () => void) => {
    setOpen(false);
    setQ("");
    fn();
  };
  const cur = weeks.data?.current ?? 1;

  if (!open) return null;
  return (
    <div className="fixed inset-0 z-[70] bg-black/30 animate-fade-in" onMouseDown={() => setOpen(false)}>
      <div className="mx-auto mt-[12vh] w-[calc(100vw-32px)] max-w-xl" onMouseDown={(e) => e.stopPropagation()}>
        <Command
          label="Command palette"
          className="overflow-hidden rounded-xl border border-line bg-raised shadow-pop"
          onKeyDown={(e) => e.key === "Escape" && setOpen(false)}
        >
          <Command.Input
            autoFocus
            value={q}
            onValueChange={setQ}
            placeholder='Type a command, a week, or "craig 3.4", "mr 81"…'
            className="h-12 w-full border-b border-line bg-transparent px-4 text-[14.5px] outline-none placeholder:text-muted"
          />
          <Command.List className="max-h-[60vh] overflow-auto p-1.5 [&_[cmdk-group-heading]]:px-2.5 [&_[cmdk-group-heading]]:pt-2 [&_[cmdk-group-heading]]:pb-1 [&_[cmdk-group-heading]]:text-[11px] [&_[cmdk-group-heading]]:font-semibold [&_[cmdk-group-heading]]:uppercase [&_[cmdk-group-heading]]:text-muted">
            <Command.Empty className="px-3 py-6 text-center text-[13px] text-ink2">No match.</Command.Empty>
            {quick && (
              <Command.Group heading="Open page">
                <Item icon={<BookOpen />} onSelect={() => go(`/read/${quick.book.id}?page=${quick.page}`)} value={q}>
                  {quick.book.short} — {quick.label} (PDF p. {quick.page})
                </Item>
              </Command.Group>
            )}
            <Command.Group heading="Go to">
              <Item icon={<LayoutDashboard />} onSelect={() => go("/")}>Dashboard</Item>
              <Item icon={<CalendarDays />} onSelect={() => go(`/week/${cur}`)}>This week (Week {cur})</Item>
              <Item icon={<BookOpen />} onSelect={() => go("/library")}>Library</Item>
              <Item icon={<NotebookPen />} onSelect={() => go(`/notes?week=${cur}`)}>Notes</Item>
              <Item icon={<Bot />} onSelect={() => go("/robot")}>Robot — 3D twin & live arm</Item>
              <Item icon={<Bot />} onSelect={() => go("/robot?tab=recorder")}>Pose recorder (Week 1 artifact)</Item>
              <Item icon={<FlaskConical />} onSelect={() => go("/eval")}>Evaluation center</Item>
              <Item icon={<FlaskConical />} onSelect={() => go("/eval?tab=preflight")}>V100 preflight check</Item>
              <Item icon={<Settings />} onSelect={() => go("/settings")}>Settings & diagnostics</Item>
            </Command.Group>
            <Command.Group heading="Actions">
              <Item icon={<Play />} onSelect={() => run(() => api.post("/api/tests/run", { week: cur }).then(() => nav(`/week/${cur}?tab=exercises`)))}>
                Run Week {cur} tests
              </Item>
              <Item icon={<MessageCircleQuestion />} onSelect={() => run(() => askTutor({}))}>Ask the tutor</Item>
              <Item icon={<Bot />} onSelect={() => run(() => api.post("/api/robot/connect", { mode: "sim" }).then(() => nav("/robot")))}>
                Connect simulated arm
              </Item>
              <Item icon={<Square />} onSelect={() => run(() => api.post("/api/robot/stop"))}>STOP arm (torque off)</Item>
            </Command.Group>
            <Command.Group heading="Weeks">
              {(weeks.data?.weeks ?? []).map((w) => (
                <Item key={w.week} icon={<CalendarDays />} onSelect={() => go(`/week/${w.week}`)} value={`week ${w.week} ${w.title}`}>
                  Week {w.week} · {w.title}
                </Item>
              ))}
            </Command.Group>
            <Command.Group heading="Books">
              {(lib.data?.books ?? [])
                .filter((b) => b.kind === "textbook" || b.kind === "handout" || b.kind === "paper")
                .map((b) => (
                  <Item key={b.id} icon={<BookOpen />} onSelect={() => go(`/read/${b.id}`)} value={`${b.id} ${b.title}`}>
                    {b.title}
                  </Item>
                ))}
            </Command.Group>
          </Command.List>
        </Command>
      </div>
    </div>
  );
}

function Item({ icon, children, onSelect, value }: { icon: React.ReactNode; children: React.ReactNode; onSelect: () => void; value?: string }) {
  return (
    <Command.Item
      value={value}
      onSelect={onSelect}
      className="flex cursor-pointer items-center gap-2.5 rounded-lg px-2.5 py-2 text-[13.5px] text-ink data-[selected=true]:bg-accent-soft data-[selected=true]:text-accent [&_svg]:h-4 [&_svg]:w-4 [&_svg]:text-ink2"
    >
      {icon}
      <span className="truncate">{children}</span>
    </Command.Item>
  );
}
