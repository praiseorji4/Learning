import { useQuery } from "@tanstack/react-query";
import { useSearchParams } from "react-router-dom";
import { api } from "@/lib/api";
import { Select } from "@/components/ui";
import NotesWorkspace from "./NotesWorkspace";

export default function NotesPage() {
  const [sp, setSp] = useSearchParams();
  const weeks = useQuery({ queryKey: ["weeks"], queryFn: () => api.get<{ current: number; weeks: { week: number; title: string }[] }>("/api/weeks") });
  const week = Number(sp.get("week") ?? weeks.data?.current ?? 1);
  return (
    <div className="flex h-full flex-col px-6 py-5">
      <div className="mb-3 flex items-center gap-3">
        <h1 className="text-[22px] font-semibold tracking-tight">Notes</h1>
        <Select value={week} onChange={(e) => setSp({ week: e.target.value })} aria-label="Week">
          {(weeks.data?.weeks ?? []).map((w) => (
            <option key={w.week} value={w.week}>
              Week {w.week} · {w.title}
            </option>
          ))}
        </Select>
        <span className="ml-auto hidden text-[12.5px] text-muted lg:block">Markdown + LaTeX ($…$, $$…$$). Paste or drop photos. Ctrl+S saves (it also autosaves).</span>
      </div>
      <div className="min-h-0 flex-1">
        <NotesWorkspace key={week} week={week} />
      </div>
    </div>
  );
}
