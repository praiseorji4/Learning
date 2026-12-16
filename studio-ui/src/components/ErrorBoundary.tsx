// Catches render errors so a problem on one page never blanks the whole app.
// A stale tab (opened before the app was rebuilt) fails to load page code; we reload once to fix that.
// Every caught error is written to .studio/client-errors.log (see lib/errors.ts).
import { Component, type ErrorInfo, type ReactNode } from "react";
import { AlertTriangle, Check, ClipboardCopy, LayoutDashboard, RotateCw } from "lucide-react";
import { reportError } from "@/lib/errors";

const CHUNK_ERROR = /dynamically imported module|Importing a module script failed|ChunkLoadError|Loading chunk|text\/html.*MIME|MIME type of "text\/html"/i;
const RELOAD_KEY = "studio.chunkReloadAt";

export function isChunkError(e: unknown) {
  return CHUNK_ERROR.test(String((e as Error)?.message ?? e));
}

interface State {
  error: Error | null;
  componentStack: string;
  copied: boolean;
}

/** "at LessonView (…)" → "LessonView": the component that threw, for a readable error card. */
function firstComponent(stack: string) {
  const m = /^\s*at (\w+)/m.exec(stack) ?? /^\s*(\w+)@/m.exec(stack);
  return m?.[1] ?? null;
}

export class ErrorBoundary extends Component<{ children: ReactNode }, State> {
  state: State = { error: null, componentStack: "", copied: false };

  static getDerivedStateFromError(error: Error): Partial<State> {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    this.setState({ componentStack: info.componentStack ?? "" });
    if (!isChunkError(error)) {
      reportError("render", error, info.componentStack ?? "");
      return;
    }
    let last = 0;
    try {
      last = Number(sessionStorage.getItem(RELOAD_KEY) ?? 0);
    } catch {
      /* storage blocked */
    }
    // reload at most once per 30 s, so a real outage doesn't loop
    if (Date.now() - last > 30_000) {
      try {
        sessionStorage.setItem(RELOAD_KEY, String(Date.now()));
      } catch {
        /* ignore */
      }
      window.location.reload();
    }
  }

  render() {
    const { error, componentStack, copied } = this.state;
    if (!error) return this.props.children;
    const chunk = isChunkError(error);
    const where = firstComponent(componentStack);
    const details = `${error.message}\n\nPage: ${location.pathname}${location.search}\nBuild: ${window.__STUDIO_BUILD__ ?? "?"}\n\n${error.stack ?? ""}\n\nComponents:${componentStack}`;
    return (
      <div className="mx-auto mt-[12vh] max-w-lg px-6">
        <div className="rounded-xl border border-line bg-surface p-6 shadow-card">
          <div className="flex items-center gap-2 text-[16px] font-semibold">
            <AlertTriangle className="h-5 w-5 text-serious" />
            {chunk ? "The app was updated — this tab needs a reload" : "This page hit an error"}
          </div>
          <p className="mt-2 text-[13.5px] text-ink2">
            {chunk
              ? "This tab was opened before the app was rebuilt, so it's looking for old files. Reloading fixes it. Your notes and progress are saved."
              : "Nothing was lost — your notes, results and progress are saved in the repo. The details were written to .studio/client-errors.log so the cause can be found."}
          </p>
          {!chunk && (
            <pre className="mt-3 max-h-40 overflow-auto rounded-lg bg-ink/[0.05] p-2 font-mono text-[11.5px] whitespace-pre-wrap">
              {error.message}
              {where ? `\n(in ${where})` : ""}
            </pre>
          )}
          <div className="mt-4 flex flex-wrap gap-2">
            <button onClick={() => window.location.reload()} className="inline-flex h-9 items-center gap-2 rounded-lg bg-accent px-3.5 text-[13.5px] font-medium text-accent-ink">
              <RotateCw className="h-4 w-4" /> Reload
            </button>
            <button onClick={() => (window.location.href = "/")} className="inline-flex h-9 items-center gap-2 rounded-lg border border-line px-3.5 text-[13.5px] font-medium">
              <LayoutDashboard className="h-4 w-4" /> Dashboard
            </button>
            {!chunk && (
              <button
                onClick={() => navigator.clipboard?.writeText(details).then(() => this.setState({ copied: true }))}
                className="inline-flex h-9 items-center gap-2 rounded-lg border border-line px-3.5 text-[13.5px] font-medium"
              >
                {copied ? <Check className="h-4 w-4" /> : <ClipboardCopy className="h-4 w-4" />} Copy details
              </button>
            )}
          </div>
        </div>
      </div>
    );
  }
}
