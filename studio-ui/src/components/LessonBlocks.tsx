// Rich blocks the tutor can write in markdown:
//   > [!PREDICT] Optional title          → a styled box (types below)
//   ```frames {json}```                   → interactive 3D frames figure (see features/lessons/framesSpec.ts)
import { lazy, Suspense, type ReactNode } from "react";
import { AlertTriangle, BookOpen, CircleHelp, Lightbulb, Play, RotateCcw, Shapes, Sigma, Sparkles, Target, Wrench } from "lucide-react";
import { cn } from "@/lib/utils";

const FramesFigure = lazy(() => import("@/features/lessons/FramesFigure"));

export const BOX_TYPES = {
  PICTURE: { label: "Picture", icon: Shapes, cls: "border-l-[#2a78d6] bg-[#2a78d6]/[0.06]", ink: "text-[#2a78d6]" },
  PREDICT: { label: "Your turn — predict", icon: Lightbulb, cls: "border-l-[#eda100] bg-[#eda100]/[0.10]", ink: "text-[#b07800] dark:text-[#eda100]" },
  RUN: { label: "Run it", icon: Play, cls: "border-l-[#1baf7a] bg-[#1baf7a]/[0.07]", ink: "text-[#12845b] dark:text-[#1baf7a]" },
  SYMBOLS: { label: "Symbols", icon: Sigma, cls: "border-l-[#6250d6] bg-[#6250d6]/[0.06]", ink: "text-[#6250d6] dark:text-[#9085e9]" },
  IDEA: { label: "Key idea", icon: Sparkles, cls: "border-l-[#2a78d6] bg-accent-soft/60", ink: "text-accent" },
  CHECK: { label: "Check", icon: Target, cls: "border-l-[#1baf7a] bg-[#1baf7a]/[0.06]", ink: "text-[#12845b] dark:text-[#1baf7a]" },
  BREAK: { label: "Break it", icon: Wrench, cls: "border-l-[#eb6834] bg-[#eb6834]/[0.07]", ink: "text-[#c4521f] dark:text-[#eb6834]" },
  QUESTION: { label: "Check question", icon: CircleHelp, cls: "border-l-[#e87ba4] bg-[#e87ba4]/[0.08]", ink: "text-[#b8457a] dark:text-[#e87ba4]" },
  MIRROR: { label: "Mirror case", icon: RotateCcw, cls: "border-l-[#6250d6] bg-[#6250d6]/[0.06]", ink: "text-[#6250d6] dark:text-[#9085e9]" },
  WARNING: { label: "Watch out", icon: AlertTriangle, cls: "border-l-[#d03b3b] bg-[#d03b3b]/[0.06]", ink: "text-[#b03030] dark:text-[#e66767]" },
  READ: { label: "Read", icon: BookOpen, cls: "border-l-ink/30 bg-ink/[0.03]", ink: "text-ink2" },
} as const;
export type BoxType = keyof typeof BOX_TYPES;

/** remark plugin: turn `> [!TYPE] title` blockquotes into <aside data-box="TYPE" data-title="title">. */
export function remarkBoxes() {
  return (tree: any) => {
    const walk = (node: any) => {
      if (node.type === "blockquote") {
        const p = node.children?.[0];
        const t = p?.type === "paragraph" ? p.children?.[0] : null;
        const m = t?.type === "text" ? /^\[!([A-Za-z]+)\][ \t]*([^\n]*)\n?/.exec(t.value) : null;
        if (m && m[1].toUpperCase() in BOX_TYPES) {
          t.value = t.value.slice(m[0].length);
          if (!t.value && p.children.length === 1) node.children.shift();
          else if (!t.value) p.children.shift();
          node.data = { hName: "aside", hProperties: { "data-box": m[1].toUpperCase(), "data-title": m[2].trim() } };
        }
      }
      node.children?.forEach(walk);
    };
    walk(tree);
  };
}

export function LessonBox({ type, title, children }: { type: string; title?: string; children: ReactNode }) {
  const t = BOX_TYPES[(type as BoxType) ?? "IDEA"] ?? BOX_TYPES.IDEA;
  const Icon = t.icon;
  return (
    <aside className={cn("not-prose my-3 rounded-r-xl border-l-4 px-4 py-3", t.cls)} data-box={type}>
      <div className={cn("mb-1 flex items-center gap-1.5 text-[12px] font-bold uppercase tracking-wide", t.ink)}>
        <Icon className="h-4 w-4" />
        {t.label}
        {title && <span className="ml-1 font-semibold normal-case tracking-normal text-ink">— {title}</span>}
      </div>
      <div className="prose-studio [&>*:first-child]:mt-0">{children}</div>
    </aside>
  );
}

export function FramesBlock({ source, streaming }: { source: string; streaming?: boolean }) {
  if (streaming) {
    // while the answer is still arriving the JSON may be incomplete — wait until it parses
    try {
      JSON.parse(source);
    } catch {
      return <div className="my-3 grid h-24 place-items-center rounded-xl border border-dashed border-line text-[12.5px] text-muted">Drawing the figure…</div>;
    }
  }
  return (
    <Suspense fallback={<div className="my-3 grid h-[300px] place-items-center rounded-xl border border-line text-[12.5px] text-muted">Loading 3D figure…</div>}>
      <FramesFigure source={source} />
    </Suspense>
  );
}
