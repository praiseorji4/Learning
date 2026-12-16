// Shared tutor chat pieces used by the tutor drawer and the CS223A lesson view.
import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { Check, ClipboardCopy, FilePen, FileSearch, Loader2, NotebookPen } from "lucide-react";
import { api } from "@/lib/api";
import type { TutorMessage } from "@/lib/types";
import { weekDir } from "@/lib/utils";
import { useTopic } from "@/lib/ws";
import { Callout, Tip } from "@/components/ui";
import { Markdown } from "@/components/Markdown";

export interface Live {
  text: string;
  tools: string[];
  retry?: string;
}

/** Streams the in-progress answer of one conversation; refreshes its queries when the answer is done. */
export function useLive(cid: string | null, onDone?: () => void) {
  const qc = useQueryClient();
  const [live, setLive] = useState<Live | null>(null);
  useTopic("tutor", (d) => {
    if (!cid || d.conv_id !== cid) return;
    if (d.type === "start") setLive({ text: "", tools: [] });
    else if (d.type === "delta") setLive((l) => ({ ...(l ?? { tools: [] }), text: (l?.text ?? "") + d.text, tools: l?.tools ?? [] }));
    else if (d.type === "tool") setLive((l) => ({ text: l?.text ?? "", tools: [...(l?.tools ?? []), d.summary] }));
    else if (d.type === "retry") setLive((l) => ({ text: l?.text ?? "", tools: l?.tools ?? [], retry: `retrying (${d.error ?? "api"})…` }));
    else if (d.type === "done") {
      setLive(null);
      qc.invalidateQueries({ queryKey: ["conv", cid] });
      qc.invalidateQueries({ queryKey: ["convs"] });
      onDone?.();
    }
  });
  return [live, setLive] as const;
}

function ToolChip({ t }: { t: string }) {
  const write = /^(Write|Edit) /.test(t);
  return (
    <span className={`inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[11px] ${write ? "bg-accent-soft text-accent" : "bg-ink/[0.04] text-muted"}`}>
      {write ? <FilePen className="h-3 w-3" /> : <FileSearch className="h-3 w-3" />} {t}
    </span>
  );
}

/** baseDir: the folder relative links, images, videos and ```manim files resolve against (a lesson's folder). */
export function LiveView({ live, textSize = "text-[13.5px]", baseDir }: { live: Live; textSize?: string; baseDir?: string }) {
  return (
    <div>
      {!!live.tools.length && (
        <div className="mb-1.5 flex flex-wrap gap-1">
          {live.tools.map((t, i) => <ToolChip key={i} t={t} />)}
        </div>
      )}
      {live.text ? (
        <Markdown text={live.text} className={textSize} baseDir={baseDir} streaming />
      ) : (
        <div className="flex items-center gap-2 text-[13px] text-ink2">
          <Loader2 className="h-4 w-4 animate-spin" /> {live.retry ?? (live.tools.length ? "Reading your files…" : "Thinking…")}
        </div>
      )}
    </div>
  );
}

export function MessageView({ m, week, textSize = "text-[13.5px]", hideFirstUser, baseDir }: { m: TutorMessage; week?: number; textSize?: string; hideFirstUser?: boolean; baseDir?: string }) {
  const [copied, setCopied] = useState(false);
  const [saved, setSaved] = useState(false);
  if (m.role === "user") {
    if (hideFirstUser) return null;
    return (
      <div className={`ml-8 rounded-xl rounded-br-sm bg-accent-soft px-3 py-2 ${textSize} whitespace-pre-wrap`}>
        {m.content}
        {!!m.meta?.images?.length && <div className="mt-1 text-[11.5px] text-ink2">📎 {m.meta.images.length} image(s)</div>}
      </div>
    );
  }
  const err = m.meta?.error;
  return (
    <div className="group">
      {!!m.meta?.tool_calls?.length && (
        <div className="mb-1.5 flex flex-wrap gap-1">
          {(m.meta.tool_calls as string[]).slice(0, 10).map((t, i) => <ToolChip key={i} t={t} />)}
        </div>
      )}
      {m.content && <Markdown text={m.content} className={textSize} baseDir={baseDir} />}
      {err && err !== "stopped" && (
        <Callout tone="bad" title="The tutor couldn't answer" className="mt-2">
          <span className="whitespace-pre-wrap">{String(err).slice(0, 600)}</span>
        </Callout>
      )}
      {err === "stopped" && <div className="text-[12px] text-muted">Stopped.</div>}
      <div className="mt-1.5 flex items-center gap-2 text-[11px] text-muted opacity-70 group-hover:opacity-100">
        {m.meta?.elapsed_s != null && <span>{m.meta.elapsed_s}s</span>}
        {m.meta?.cost_usd != null && (
          <Tip content="Claude Code's estimate of the equivalent API cost. With your subscription this counts against your plan's usage limits — you are not billed per answer.">
            <span>≈ ${Number(m.meta.cost_usd).toFixed(3)} of plan usage</span>
          </Tip>
        )}
        {m.content && (
          <>
            <button className="inline-flex items-center gap-1 hover:text-ink" onClick={() => (navigator.clipboard?.writeText(m.content), setCopied(true), setTimeout(() => setCopied(false), 1500))}>
              {copied ? <Check className="h-3 w-3" /> : <ClipboardCopy className="h-3 w-3" />} copy
            </button>
            {week && (
              <button
                className="inline-flex items-center gap-1 hover:text-ink"
                onClick={() =>
                  api
                    .post("/api/notes/append", { path: `${weekDir(week)}/notes/tutor-log.md`, text: `## ${new Date().toLocaleString()}\n\n${m.content}\n` })
                    .then(() => setSaved(true))
                }
              >
                {saved ? <Check className="h-3 w-3" /> : <NotebookPen className="h-3 w-3" />} {saved ? "saved to tutor-log.md" : "save to notes"}
              </button>
            )}
          </>
        )}
      </div>
    </div>
  );
}
