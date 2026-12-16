// Renders GUIDE.md (repo root) with a table of contents built from its ## and ### headings.
import { useEffect, useMemo } from "react";
import { useLocation } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { LifeBuoy } from "lucide-react";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";
import { Loading } from "@/components/ui";
import { Markdown } from "@/components/Markdown";

export interface GuideSection {
  id: string;
  level: 1 | 2 | 3;
  title: string;
  body: string;
}

export function slug(s: string) {
  return s
    .toLowerCase()
    .replace(/[`*_…]/g, "")
    .replace(/[^\p{L}\p{N}]+/gu, "-")
    .replace(/^-+|-+$/g, "");
}

/** Split markdown into sections at #, ## and ### headings (outside fenced code blocks). */
export function splitGuide(text: string): GuideSection[] {
  const out: GuideSection[] = [];
  let cur: GuideSection = { id: "top", level: 1, title: "", body: "" };
  let fence = false;
  for (const line of text.split("\n")) {
    if (/^```/.test(line.trim())) fence = !fence;
    const m = !fence && /^(#{1,3})\s+(.+)$/.exec(line);
    if (m) {
      if (cur.title || cur.body.trim()) out.push(cur);
      cur = { id: slug(m[2]), level: m[1].length as 1 | 2 | 3, title: m[2].trim(), body: "" };
    } else cur.body += line + "\n";
  }
  if (cur.title || cur.body.trim()) out.push(cur);
  // the page draws its own separators, so drop markdown rules at section edges
  return out.map((x) => ({ ...x, body: x.body.replace(/^\s*-{3,}\s*$/gm, "") }));
}

export default function GuidePage() {
  const { data } = useQuery({ queryKey: ["guide"], queryFn: () => api.get<{ text: string }>("/api/guide") });
  const loc = useLocation();
  const sections = useMemo(() => (data ? splitGuide(data.text) : []), [data]);
  useEffect(() => {
    if (!sections.length || !loc.hash) return;
    document.getElementById(loc.hash.slice(1))?.scrollIntoView({ block: "start" });
  }, [sections, loc.hash]);
  if (!data) return <Loading />;
  const toc = sections.filter((s) => s.level >= 2);
  return (
    <div className="mx-auto grid max-w-[1180px] gap-8 px-6 py-6 lg:grid-cols-[230px_1fr]">
      <nav className="hidden lg:block" aria-label="Guide contents">
        <div className="sticky top-4 space-y-0.5">
          <div className="mb-2 flex items-center gap-2 text-[12px] font-semibold uppercase tracking-wide text-muted"><LifeBuoy className="h-3.5 w-3.5" /> Guide</div>
          {toc.map((s) => (
            <a
              key={s.id}
              href={`#${s.id}`}
              onClick={(e) => {
                e.preventDefault();
                document.getElementById(s.id)?.scrollIntoView({ behavior: "smooth", block: "start" });
                history.replaceState(null, "", `#${s.id}`);
              }}
              className={cn("block truncate rounded px-2 py-1 hover:bg-ink/[0.05]", s.level === 2 ? "text-[13px] font-medium text-ink" : "pl-5 text-[12.5px] text-ink2")}
            >
              {s.title.replace(/^…/, "")}
            </a>
          ))}
        </div>
      </nav>
      <article className="min-w-0 max-w-[820px]">
        {sections.map((s) => (
          <section key={s.id} id={s.id} className="scroll-mt-4">
            {s.level === 1 && s.title && <h1 className="mb-3 text-[26px] font-semibold tracking-tight">{s.title}</h1>}
            {s.level === 2 && <h2 className="mb-2 mt-8 border-t border-line pt-6 text-[20px] font-semibold tracking-tight">{s.title}</h2>}
            {s.level === 3 && <h3 className="mb-1.5 mt-5 text-[16px] font-semibold">{s.title}</h3>}
            <Markdown text={s.body} className="text-[14.5px]" />
          </section>
        ))}
      </article>
    </div>
  );
}
