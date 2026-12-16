// Markdown with GFM tables, LaTeX math (KaTeX), studio:// book citations as chips, repo-relative images
// and videos (a .mp4/.webm/.mov image link plays as a video), and the tutor's ```frames / ```manim blocks.
import { memo } from "react";
import ReactMarkdown, { defaultUrlTransform } from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import { useNavigate } from "react-router-dom";
import { BookOpen, ExternalLink } from "lucide-react";
import { fileUrl } from "@/lib/api";
import { cn } from "@/lib/utils";
import { FramesBlock, LessonBox, remarkBoxes } from "./LessonBlocks";
import { ManimBlock } from "@/features/lessons/ManimBlock";
import { VIDEO_EXT } from "@/features/lessons/manimSpec";

/** Plain text of a hast node (used to read the JSON inside a ```frames block). */
function hastText(n: any): string {
  if (!n) return "";
  if (n.type === "text") return n.value ?? "";
  return (n.children ?? []).map(hastText).join("");
}

const STUDIO_READ = /^studio:\/\/read\/([\w-]+)\?page=(\d+)/;

function joinPath(base: string, rel: string) {
  const parts = base.split("/").filter(Boolean);
  for (const seg of rel.split("/")) {
    if (seg === "..") parts.pop();
    else if (seg !== ".") parts.push(seg);
  }
  return parts.join("/");
}

/**
 * Make LaTeX from the tutor parse reliably:
 *  - \( \) and \[ \] become $ / $$ (but not the row spacing in `\\[4pt]`);
 *  - every $$…$$ display equation gets its $$ on lines of their own. remark-math only opens a display
 *    block when $$ stands alone on a line; "$$x = 1$$" written inline at the start of a line otherwise
 *    swallows everything up to the next $$ and the rest of the message renders as red raw LaTeX.
 * Code (``` fences and `inline`) is left untouched. Blockquote prefixes ("> ") are kept on new lines.
 */
export function normaliseMath(s: string) {
  const parts = s.split(/(```[\s\S]*?(?:```|$)|`[^`\n]*`)/g);
  return parts
    .map((part, i) => {
      if (i % 2 === 1) return part; // code: leave alone
      let t = part
        .replace(/(?<!\\)\\\[([\s\S]+?)(?<!\\)\\\]/g, (_m, x) => `$$${x}$$`)
        .replace(/(?<!\\)\\\(([\s\S]+?)(?<!\\)\\\)/g, (_m, x) => `$${x}$`);
      t = t.replace(/\$\$([\s\S]+?)\$\$/g, (_m, inner: string, offset: number) => {
        const lineStart = t.lastIndexOf("\n", offset - 1) + 1;
        const prefix = /^(?:[ \t]*>[ \t]?)*/.exec(t.slice(lineStart, offset))?.[0] ?? "";
        const before = t.slice(lineStart, offset).slice(prefix.length);
        const body = inner
          .trim()
          .split("\n")
          .map((l) => l.replace(/^(?:[ \t]*>[ \t]?)*/, ""))
          .join(`\n${prefix}`);
        return `${before.trim() ? `\n${prefix}\n${prefix}` : ""}$$\n${prefix}${body}\n${prefix}$$\n${prefix}`;
      });
      return t;
    })
    .join("");
}

function Citation({ book, page, label }: { book: string; page: number; label: React.ReactNode }) {
  const nav = useNavigate();
  return (
    <button
      type="button"
      onClick={() => nav(`/read/${book}?page=${page}`)}
      className="inline-flex items-center gap-1 rounded-md bg-accent-soft px-1.5 py-0 align-baseline text-[0.92em] font-medium text-accent hover:bg-accent-soft/70 no-underline"
      title={`Open ${book} at PDF page ${page}`}
    >
      <BookOpen className="h-3 w-3" />
      {label}
    </button>
  );
}

export const Markdown = memo(function Markdown({
  text,
  baseDir,
  className,
  streaming,
}: {
  text: string;
  /** repo-relative directory that relative links/images resolve against (e.g. "week01/notes") */
  baseDir?: string;
  className?: string;
  /** the text is still arriving (tutor stream): don't try to draw half-written figures */
  streaming?: boolean;
}) {
  return (
    <div className={cn("prose-studio", className)}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm, remarkMath, remarkBoxes]}
        rehypePlugins={[[rehypeKatex, { throwOnError: false, strict: "ignore" }]]}
        urlTransform={(url) => (url.startsWith("studio://") ? url : defaultUrlTransform(url))}
        components={{
          a({ href, children }) {
            const m = href ? STUDIO_READ.exec(href) : null;
            if (m) return <Citation book={m[1]} page={Number(m[2])} label={children} />;
            if (href && /^https?:/.test(href))
              return (
                <a href={href} target="_blank" rel="noreferrer">
                  {children}
                  <ExternalLink className="ml-0.5 inline h-3 w-3 align-[-1px] opacity-60" />
                </a>
              );
            if (href && baseDir && !href.startsWith("#") && !href.includes(":"))
              return (
                <a href={fileUrl(joinPath(baseDir, href))} target="_blank" rel="noreferrer">
                  {children}
                </a>
              );
            return <a href={href}>{children}</a>;
          },
          pre({ node, children }) {
            const code: any = node?.children?.[0];
            const cls: string[] = code?.properties?.className ?? [];
            if (code?.tagName === "code" && cls.includes("language-frames")) {
              return <FramesBlock source={hastText(code)} streaming={streaming} />;
            }
            if (code?.tagName === "code" && cls.includes("language-manim")) {
              return <ManimBlock source={hastText(code)} baseDir={baseDir} streaming={streaming} />;
            }
            return <pre>{children}</pre>;
          },
          aside(props: any) {
            const type = props["data-box"];
            if (!type) return <aside>{props.children}</aside>;
            return (
              <LessonBox type={type} title={props["data-title"] || undefined}>
                {props.children}
              </LessonBox>
            );
          },
          img({ src, alt }) {
            // a repo file: "/week01/x.png" from the repo root, "x.png" from baseDir
            const local = !!src && !/^(https?:|data:)/.test(src);
            const s = !local ? src : src!.startsWith("/") ? fileUrl(src!.slice(1)) : baseDir ? fileUrl(joinPath(baseDir, src!)) : src;
            if (src && VIDEO_EXT.test(src.split("?")[0]))
              return <video src={s} controls loop playsInline preload="metadata" aria-label={alt ?? "video"} className="my-2 w-full rounded-lg bg-black" />;
            return <img src={s} alt={alt ?? ""} loading="lazy" />;
          },
        }}
      >
        {normaliseMath(text)}
      </ReactMarkdown>
    </div>
  );
});
