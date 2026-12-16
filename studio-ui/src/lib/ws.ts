// One WebSocket to /api/ws for all live events; reconnects with backoff. Subscribe by topic.
import { useEffect, useRef, useSyncExternalStore } from "react";
import { TOKEN } from "./api";
import { useStudio } from "./store";
import "./errors"; // window.__STUDIO_BUILD__ typing

type Handler = (data: any) => void;

class Socket {
  private ws: WebSocket | null = null;
  private handlers = new Map<string, Set<Handler>>();
  private retry = 0;
  private statusListeners = new Set<() => void>();
  status: "connecting" | "open" | "closed" = "connecting";

  connect() {
    if (this.ws && this.ws.readyState <= 1) return;
    const proto = location.protocol === "https:" ? "wss" : "ws";
    this.setStatus("connecting");
    const ws = new WebSocket(`${proto}://${location.host}/api/ws?t=${encodeURIComponent(TOKEN)}`);
    this.ws = ws;
    ws.onopen = () => {
      this.retry = 0;
      this.setStatus("open");
    };
    ws.onmessage = (ev) => {
      try {
        const { topic, data } = JSON.parse(ev.data);
        // the UI was rebuilt since this tab loaded: offer a reload
        if (topic === "hello" && data?.build && window.__STUDIO_BUILD__ && data.build !== window.__STUDIO_BUILD__)
          useStudio.getState().setStale("updated");
        this.handlers.get(topic)?.forEach((h) => h(data));
        this.handlers.get("*")?.forEach((h) => h({ topic, data }));
      } catch {
        /* ignore malformed */
      }
    };
    ws.onclose = (ev) => {
      this.setStatus("closed");
      if (ev.code === 4403) {
        // rejected token: the server restarted with a new one; retrying with the old token can't work
        useStudio.getState().setStale("restarted");
        return;
      }
      const delay = Math.min(10000, 500 * 2 ** this.retry++);
      setTimeout(() => this.connect(), delay);
    };
  }

  on(topic: string, h: Handler): () => void {
    if (!this.handlers.has(topic)) this.handlers.set(topic, new Set());
    this.handlers.get(topic)!.add(h);
    return () => this.handlers.get(topic)?.delete(h);
  }

  private setStatus(s: Socket["status"]) {
    this.status = s;
    this.statusListeners.forEach((l) => l());
  }

  subscribeStatus = (l: () => void) => {
    this.statusListeners.add(l);
    return () => this.statusListeners.delete(l);
  };
}

export const socket = new Socket();

/** Subscribe to a topic for the lifetime of the component. Handler identity may change freely. */
export function useTopic(topic: string, handler: Handler) {
  const ref = useRef(handler);
  ref.current = handler;
  useEffect(() => socket.on(topic, (d) => ref.current(d)), [topic]);
}

export function useSocketStatus() {
  return useSyncExternalStore(socket.subscribeStatus, () => socket.status);
}
