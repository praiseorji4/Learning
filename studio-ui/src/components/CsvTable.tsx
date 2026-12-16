import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowDown, ArrowUp } from "lucide-react";
import { api } from "@/lib/api";
import { Loading } from "./ui";

/** Sortable table view of a repo CSV (results, trial logs, poses). */
export function CsvTable({ path, maxHeight = 420 }: { path: string; maxHeight?: number }) {
  const { data, isLoading } = useQuery({
    queryKey: ["csv", path],
    queryFn: () => api.get<{ header: string[]; rows: string[][]; total: number }>("/api/files/csv", { path }),
  });
  const [sort, setSort] = useState<{ col: number; dir: 1 | -1 } | null>(null);
  const rows = useMemo(() => {
    if (!data) return [];
    if (!sort) return data.rows;
    const num = data.rows.every((r) => r[sort.col] === "" || !Number.isNaN(Number(r[sort.col])));
    return [...data.rows].sort((a, b) => {
      const x = a[sort.col],
        y = b[sort.col];
      return (num ? Number(x) - Number(y) : x.localeCompare(y)) * sort.dir;
    });
  }, [data, sort]);
  if (isLoading || !data) return <Loading />;
  return (
    <div className="overflow-auto rounded-lg border border-line" style={{ maxHeight }}>
      <table className="w-full text-[12.5px]">
        <thead className="sticky top-0 bg-raised">
          <tr>
            {data.header.map((h, i) => (
              <th
                key={i}
                className="cursor-pointer select-none whitespace-nowrap border-b border-line px-2.5 py-1.5 text-left font-semibold text-ink2 hover:text-ink"
                onClick={() => setSort((s) => (s?.col === i ? { col: i, dir: s.dir === 1 ? -1 : 1 } : { col: i, dir: 1 }))}
              >
                <span className="inline-flex items-center gap-1">
                  {h}
                  {sort?.col === i && (sort.dir === 1 ? <ArrowUp className="h-3 w-3" /> : <ArrowDown className="h-3 w-3" />)}
                </span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className="hover:bg-ink/[0.03]">
              {r.map((c, j) => (
                <td key={j} className="whitespace-nowrap border-b border-line/60 px-2.5 py-1 tabular">
                  {c}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {data.total > data.rows.length && <div className="px-2.5 py-1.5 text-[12px] text-muted">Showing {data.rows.length} of {data.total} rows.</div>}
    </div>
  );
}
