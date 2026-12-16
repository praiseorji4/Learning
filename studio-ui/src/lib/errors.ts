// Sends browser-side errors to the local server (.studio/client-errors.log) so a crash can be
// diagnosed after the fact, with the page, component stack and build it happened in.
import { TOKEN } from "./api";

const seen = new Map<string, number>();

export function reportError(kind: "render" | "error" | "unhandledrejection" | "effect", err: unknown, componentStack = "") {
  const e = err instanceof Error ? err : new Error(String((err as { message?: string })?.message ?? err));
  const key = `${kind}:${e.message}:${location.pathname}`;
  const now = Date.now();
  if (now - (seen.get(key) ?? 0) < 30_000) return; // don't flood the log with repeats
  seen.set(key, now);
  fetch("/api/client-errors", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Studio-Token": TOKEN },
    body: JSON.stringify({
      kind,
      message: e.message,
      stack: e.stack ?? "",
      component_stack: componentStack,
      url: location.pathname + location.search,
      build: window.__STUDIO_BUILD__ ?? "",
    }),
    keepalive: true,
  }).catch(() => {});
}

/** Benign noise that isn't an app bug (browser resize-observer warnings, aborted media, extensions). */
function ignorable(msg: string) {
  return /ResizeObserver loop|AbortError|The play\(\) request|chrome-extension:|moz-extension:/i.test(msg);
}

export function installGlobalErrorReporting() {
  window.addEventListener("error", (ev) => {
    const msg = ev.error?.message ?? ev.message ?? "";
    if (!ignorable(msg + (ev.filename ?? ""))) reportError("error", ev.error ?? new Error(msg));
  });
  window.addEventListener("unhandledrejection", (ev) => {
    const msg = String(ev.reason?.message ?? ev.reason ?? "");
    if (!ignorable(msg)) reportError("unhandledrejection", ev.reason);
  });
}

declare global {
  interface Window {
    __STUDIO_BUILD__?: string;
  }
}
