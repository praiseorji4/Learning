// Embedded YouTube player for Stanford's official CS223A uploads. Nothing is downloaded or copied:
// the video streams from YouTube (privacy-enhanced domain). Remembers where you stopped, per video.
import { useEffect, useRef, useState } from "react";
import { ExternalLink, History } from "lucide-react";

const ORIGIN = "https://www.youtube-nocookie.com";

function readPos(id: string): number {
  try {
    return Number(localStorage.getItem(`studio.video.${id}`) ?? 0) || 0;
  } catch {
    return 0;
  }
}

function writePos(id: string, t: number) {
  try {
    localStorage.setItem(`studio.video.${id}`, String(Math.floor(t)));
  } catch {
    /* storage blocked */
  }
}

export function fmtClock(s: number) {
  const h = Math.floor(s / 3600),
    m = Math.floor((s % 3600) / 60),
    sec = Math.floor(s % 60);
  return h ? `${h}:${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}` : `${m}:${String(sec).padStart(2, "0")}`;
}

/** `start` (seconds), when given, wins over the saved position: e.g. the start of a lesson's lecture segment.
 * Give the component a `key` that changes with it to jump again. */
export function VideoEmbed({ id, title, durationS, className, start: startAt }: { id: string; title: string; durationS?: number; className?: string; start?: number }) {
  const frame = useRef<HTMLIFrameElement>(null);
  const [start] = useState(() => (startAt != null ? startAt : readPos(id)));
  const [pos, setPos] = useState(start);

  // The YouTube iframe reports its current time via postMessage once we say we're listening.
  useEffect(() => {
    const onMsg = (e: MessageEvent) => {
      if (e.origin !== ORIGIN || typeof e.data !== "string") return;
      try {
        const d = JSON.parse(e.data);
        const t = d?.info?.currentTime;
        if (typeof t === "number" && t > 0) {
          setPos(t);
          writePos(id, t);
        }
      } catch {
        /* not ours */
      }
    };
    window.addEventListener("message", onMsg);
    const listen = () => frame.current?.contentWindow?.postMessage(JSON.stringify({ event: "listening", id }), ORIGIN);
    const iv = setInterval(listen, 2000);
    return () => {
      window.removeEventListener("message", onMsg);
      clearInterval(iv);
    };
  }, [id]);

  const params = new URLSearchParams({
    enablejsapi: "1",
    origin: window.location.origin,
    rel: "0",
    modestbranding: "1",
    ...(startAt != null ? (start > 0 ? { start: String(Math.floor(start)) } : {}) : start > 15 ? { start: String(Math.max(0, start - 5)) } : {}),
  });
  const pct = durationS ? Math.min(1, pos / durationS) : 0;
  return (
    <div className={className}>
      <div className="relative w-full overflow-hidden rounded-xl border border-line bg-black shadow-card" style={{ aspectRatio: "16 / 9" }}>
        <iframe
          ref={frame}
          src={`${ORIGIN}/embed/${id}?${params}`}
          title={title}
          className="absolute inset-0 h-full w-full"
          allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"
          referrerPolicy="strict-origin-when-cross-origin"
          allowFullScreen
        />
      </div>
      <div className="mt-2 flex items-center gap-3 text-[12px] text-ink2">
        {durationS ? (
          <>
            <History className="h-3.5 w-3.5" />
            <span className="tabular">
              {pos > 15 ? `${fmtClock(pos)} of ${fmtClock(durationS)}` : `${fmtClock(durationS)} long`}
            </span>
            <div className="h-1 flex-1 rounded-full bg-accent/15">
              <div className="h-full rounded-full bg-accent" style={{ width: `${pct * 100}%` }} />
            </div>
          </>
        ) : (
          <span className="flex-1" />
        )}
        <a href={`https://www.youtube.com/watch?v=${id}${pos > 15 ? `&t=${Math.floor(pos)}s` : ""}`} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 hover:text-ink">
          YouTube <ExternalLink className="h-3 w-3" />
        </a>
      </div>
    </div>
  );
}
