// Thin fetch wrapper: adds the per-launch token, turns HTTP errors into ApiError with the server's detail.
import { useStudio } from "./store";

declare global {
  interface Window {
    __STUDIO_TOKEN__?: string;
  }
}

export const TOKEN: string = window.__STUDIO_TOKEN__ ?? "dev";

export class ApiError extends Error {
  status: number;
  detail: unknown;
  constructor(status: number, detail: unknown) {
    super(typeof detail === "string" ? detail : (detail as { message?: string })?.message ?? `HTTP ${status}`);
    this.status = status;
    this.detail = detail;
  }
}

type Query = Record<string, string | number | boolean | string[] | undefined | null>;

export function qs(q?: Query): string {
  if (!q) return "";
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(q)) {
    if (v === undefined || v === null) continue;
    if (Array.isArray(v)) v.forEach((x) => p.append(k, x));
    else p.set(k, String(v));
  }
  const s = p.toString();
  return s ? `?${s}` : "";
}

async function request<T>(method: string, path: string, body?: unknown, query?: Query): Promise<T> {
  const init: RequestInit = { method, headers: { "X-Studio-Token": TOKEN } };
  if (body instanceof FormData) init.body = body;
  else if (body !== undefined) {
    (init.headers as Record<string, string>)["Content-Type"] = "application/json";
    init.body = JSON.stringify(body);
  }
  const res = await fetch(`${path}${qs(query)}`, init);
  const text = await res.text();
  let data: unknown = text;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    /* plain text */
  }
  if (!res.ok) {
    const detail = (data as { detail?: unknown })?.detail ?? data;
    // the server was restarted since this tab loaded: its per-launch token no longer matches
    if (res.status === 403 && typeof detail === "string" && detail.includes("studio token")) useStudio.getState().setStale("restarted");
    throw new ApiError(res.status, detail);
  }
  return data as T;
}

export const api = {
  get: <T>(path: string, query?: Query) => request<T>("GET", path, undefined, query),
  post: <T>(path: string, body?: unknown, query?: Query) => request<T>("POST", path, body ?? {}, query),
  put: <T>(path: string, body?: unknown) => request<T>("PUT", path, body ?? {}),
  del: <T>(path: string) => request<T>("DELETE", path),
};

/** URL for <img>, pdf.js, downloads: token in the query string. */
export function fileUrl(path: string): string {
  return `/api/files/raw${qs({ path, t: TOKEN })}`;
}

export function apiUrl(path: string, query?: Query): string {
  return `${path}${qs({ ...(query ?? {}), t: TOKEN })}`;
}

export function errorText(e: unknown): string {
  if (e instanceof ApiError) return typeof e.detail === "string" ? e.detail : e.message;
  if (e instanceof Error) return e.message;
  return String(e);
}
