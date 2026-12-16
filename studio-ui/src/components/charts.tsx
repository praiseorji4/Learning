// Charts follow the dataviz mark specs: thin marks (<= 24px bars, 4px rounded data-ends), 2px lines,
// hairline solid grids, recessive axes, text in ink tokens (never series colours), hover tooltips.
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis, Cell } from "recharts";
import { useStudio } from "@/lib/store";
import { cn, fmtDate, fmtDuration, pct } from "@/lib/utils";

/** Theme-aware chart colours (re-read when the theme flips). */
export function useChartColors() {
  const theme = useStudio((s) => s.theme);
  const css = (n: string) => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  return {
    theme,
    s: [1, 2, 3, 4, 5, 6, 7, 8].map((i) => css(`--series-${i}`)),
    grid: css("--chart-grid"),
    axis: css("--chart-axis"),
    ink: css("--chart-ink"),
    ink2: css("--chart-ink2"),
    muted: css("--chart-muted"),
    surface: css("--chart-surface"),
  };
}

function TipBox({ children }: { children: React.ReactNode }) {
  return <div className="rounded-lg border border-line bg-raised px-2.5 py-1.5 text-[12px] shadow-pop">{children}</div>;
}

// (1) study time: one series → slot 1, no legend (the title names it)
export function StudyBars({ data, height = 120 }: { data: { day: string; seconds: number }[]; height?: number }) {
  const c = useChartColors();
  const today = new Date().toISOString().slice(0, 10);
  if (!data.some((d) => d.seconds > 0))
    return <div className="grid place-items-center text-[12.5px] text-muted" style={{ height }}>Time spent in the app shows up here day by day.</div>;
  const max = Math.max(...data.map((d) => d.seconds));
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ top: 6, right: 4, bottom: 0, left: -18 }} barCategoryGap={2}>
        <CartesianGrid vertical={false} stroke={c.grid} strokeWidth={1} />
        <XAxis dataKey="day" tickFormatter={(d) => fmtDate(d, { day: "numeric" })} tick={{ fill: c.muted, fontSize: 10.5 }} axisLine={{ stroke: c.axis }} tickLine={false} interval={6} />
        <YAxis tickFormatter={(s) => `${Math.round(s / 60)}m`} ticks={[0, Math.ceil(max / 2 / 300) * 300, Math.ceil(max / 300) * 300]} domain={[0, Math.ceil(max / 300) * 300]} tick={{ fill: c.muted, fontSize: 10.5 }} axisLine={false} tickLine={false} width={44} />
        <Tooltip
          cursor={{ fill: c.grid, opacity: 0.5 }}
          content={({ active, payload }) =>
            active && payload?.length ? (
              <TipBox>
                <div className="text-ink2">{fmtDate(payload[0].payload.day, { weekday: "short", day: "numeric", month: "short" })}</div>
                <div className="font-semibold">{fmtDuration(payload[0].payload.seconds)}</div>
              </TipBox>
            ) : null
          }
        />
        <Bar dataKey="seconds" maxBarSize={24} radius={[4, 4, 0, 0]}>
          {data.map((d) => (
            <Cell key={d.day} fill={c.s[0]} fillOpacity={d.day === today ? 1 : 0.75} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

// (2) tests passing over runs — sparkline, end-dot labelled
export function PassSparkline({ runs, height = 44 }: { runs: { started: string; passed: number; total: number }[]; height?: number }) {
  const c = useChartColors();
  const data = [...runs].reverse().map((r, i) => ({ i, ...r }));
  if (data.length < 2) return null;
  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={{ top: 6, right: 6, bottom: 6, left: 6 }}>
        <YAxis hide domain={[0, Math.max(...data.map((d) => d.total), 1)]} />
        <Tooltip
          content={({ active, payload }) =>
            active && payload?.length ? (
              <TipBox>
                <div className="text-ink2">{new Date(payload[0].payload.started).toLocaleString()}</div>
                <div className="font-semibold tabular">
                  {payload[0].payload.passed}/{payload[0].payload.total} passing
                </div>
              </TipBox>
            ) : null
          }
        />
        <Line
          type="monotone"
          dataKey="passed"
          stroke={c.s[0]}
          strokeWidth={2}
          strokeLinecap="round"
          strokeLinejoin="round"
          isAnimationActive={false}
          dot={(p: any) =>
            p.index === data.length - 1 ? <circle key="end" cx={p.cx} cy={p.cy} r={4} fill={c.s[0]} stroke={c.surface} strokeWidth={2} /> : <g key={p.index} />
          }
          activeDot={{ r: 4, stroke: c.surface, strokeWidth: 2 }}
        />
      </LineChart>
    </ResponsiveContainer>
  );
}

// (3) success rates with Wilson CIs — forest plot (dot + CI line on a 0–100% track)
export interface CIRow {
  key: string;
  label: string;
  sub?: string;
  k: number;
  n: number;
  rate: number;
  lo: number;
  hi: number;
  colorIndex?: number;
}

export function CIForest({ rows, className, compact }: { rows: CIRow[]; className?: string; compact?: boolean }) {
  const c = useChartColors();
  const ticks = [0, 0.25, 0.5, 0.75, 1];
  if (compact)
    // narrow containers: label + numbers on one line, the full-width track below
    return (
      <div className={cn("w-full space-y-3", className)} role="table" aria-label="Success rate with 95% Wilson confidence interval">
        {rows.map((r) => {
          const color = c.s[(r.colorIndex ?? 0) % 8];
          return (
            <div key={r.key} role="row" title={`${r.label}: ${r.k}/${r.n} = ${pct(r.rate)} (95% CI ${pct(r.lo)}–${pct(r.hi)})`}>
              <div className="flex items-baseline justify-between gap-2 text-[12.5px]">
                <span className="flex min-w-0 items-center gap-1.5 font-medium"><span className="h-2.5 w-2.5 shrink-0 rounded-full" style={{ background: color }} /><span className="truncate">{r.label}</span></span>
                <span className="tabular whitespace-nowrap"><b>{pct(r.rate)}</b> <span className="text-muted">[{pct(r.lo)}, {pct(r.hi)}]</span></span>
              </div>
              <div className="relative mt-1.5 h-5">
                {ticks.map((t) => <div key={t} className="absolute top-0 bottom-0 w-px" style={{ left: `${t * 100}%`, background: c.grid }} />)}
                <div className="absolute top-1/2 h-[2px] -translate-y-1/2 rounded-full" style={{ left: `${r.lo * 100}%`, width: `${(r.hi - r.lo) * 100}%`, background: color }} />
                <div className="absolute top-1/2 h-3 w-3 -translate-x-1/2 -translate-y-1/2 rounded-full" style={{ left: `${r.rate * 100}%`, background: color, boxShadow: `0 0 0 2px ${c.surface}` }} />
              </div>
              <div className="relative h-3.5 text-[10px] text-muted">
                {[0, 0.5, 1].map((t) => <span key={t} className={cn("absolute", t === 0 ? "left-0" : t === 1 ? "right-0" : "-translate-x-1/2")} style={t === 0.5 ? { left: "50%" } : undefined}>{t * 100}%</span>)}
              </div>
            </div>
          );
        })}
      </div>
    );
  return (
    <div className={cn("w-full", className)} role="table" aria-label="Success rate with 95% Wilson confidence interval">
      {rows.map((r) => {
        const color = c.s[(r.colorIndex ?? 0) % 8];
        return (
          <div key={r.key} role="row" className="group grid grid-cols-[minmax(110px,180px)_1fr_auto] items-center gap-3 py-1.5" title={`${r.label}: ${r.k}/${r.n} = ${pct(r.rate)} (95% CI ${pct(r.lo)}–${pct(r.hi)})`}>
            <div role="cell" className="min-w-0">
              <div className="flex items-center gap-1.5 text-[13px] font-medium truncate">
                <span className="h-2.5 w-2.5 shrink-0 rounded-full" style={{ background: color }} aria-hidden />
                <span className="truncate">{r.label}</span>
              </div>
              {r.sub && <div className="text-[11.5px] text-muted truncate">{r.sub}</div>}
            </div>
            <div role="cell" className="relative h-6">
              {ticks.map((t) => (
                <div key={t} className="absolute top-0 bottom-0 w-px" style={{ left: `${t * 100}%`, background: c.grid }} />
              ))}
              <div className="absolute top-1/2 h-[2px] -translate-y-1/2 rounded-full" style={{ left: `${r.lo * 100}%`, width: `${(r.hi - r.lo) * 100}%`, background: color }} />
              <div className="absolute top-1/2 h-3 w-[2px] -translate-y-1/2" style={{ left: `calc(${r.lo * 100}% - 1px)`, background: color }} />
              <div className="absolute top-1/2 h-3 w-[2px] -translate-y-1/2" style={{ left: `calc(${r.hi * 100}% - 1px)`, background: color }} />
              <div
                className="absolute top-1/2 h-3 w-3 -translate-x-1/2 -translate-y-1/2 rounded-full transition-transform group-hover:scale-125"
                style={{ left: `${r.rate * 100}%`, background: color, boxShadow: `0 0 0 2px ${c.surface}` }}
              />
            </div>
            <div role="cell" className="text-right text-[12.5px] tabular whitespace-nowrap">
              <span className="font-semibold">{pct(r.rate)}</span>
              <span className="text-muted">
                {" "}
                {r.k}/{r.n} · [{pct(r.lo)}, {pct(r.hi)}]
              </span>
            </div>
          </div>
        );
      })}
      <div className="grid grid-cols-[minmax(110px,180px)_1fr_auto] gap-3">
        <div />
        <div className="relative h-4 text-[10.5px] text-muted">
          {ticks.map((t) => (
            <span key={t} className="absolute -translate-x-1/2" style={{ left: `${t * 100}%` }}>
              {t * 100}%
            </span>
          ))}
        </div>
        <div className="invisible text-[12.5px]">100% 20/20 · [00%, 00%]</div>
      </div>
    </div>
  );
}

// (4) per-pose FK error — single series bars + mean reference line in the legend text
export function PoseErrorBars({ data, height = 180 }: { data: { id: string; err: number }[]; height?: number }) {
  const c = useChartColors();
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ top: 8, right: 4, bottom: 0, left: -14 }} barCategoryGap={2}>
        <CartesianGrid vertical={false} stroke={c.grid} />
        <XAxis dataKey="id" tick={{ fill: c.muted, fontSize: 10.5 }} axisLine={{ stroke: c.axis }} tickLine={false} />
        <YAxis tick={{ fill: c.muted, fontSize: 10.5 }} axisLine={false} tickLine={false} unit=" mm" width={56} />
        <Tooltip
          cursor={{ fill: c.grid, opacity: 0.5 }}
          content={({ active, payload }) =>
            active && payload?.length ? (
              <TipBox>
                <div className="text-ink2">Pose {payload[0].payload.id}</div>
                <div className="font-semibold tabular">{(payload[0].value as number).toFixed(1)} mm</div>
              </TipBox>
            ) : null
          }
        />
        <Bar dataKey="err" fill={c.s[0]} maxBarSize={24} radius={[4, 4, 0, 0]} isAnimationActive={false} />
      </BarChart>
    </ResponsiveContainer>
  );
}
