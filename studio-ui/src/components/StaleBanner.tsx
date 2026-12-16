// Shown when this tab is out of date: the app server was restarted (new security token) or rebuilt.
import { RotateCw } from "lucide-react";
import { useStudio } from "@/lib/store";

export function StaleBanner() {
  const stale = useStudio((s) => s.stale);
  if (!stale) return null;
  return (
    <div role="alert" className="flex flex-wrap items-center gap-3 border-b border-warn/50 bg-warn/15 px-4 py-2 text-[13px]">
      <span className="font-semibold">
        {stale === "restarted" ? "The app was restarted — this tab lost its connection." : "A newer version of the app is available."}
      </span>
      <span className="text-ink2">
        {stale === "restarted"
          ? "Nothing in this tab can load or save until you reload. Unsaved note text is kept and offered back after the reload."
          : "Reload to use it. Unsaved note text is kept."}
      </span>
      <button onClick={() => window.location.reload()} className="ml-auto inline-flex h-8 items-center gap-1.5 rounded-lg bg-accent px-3 text-[13px] font-medium text-accent-ink">
        <RotateCw className="h-3.5 w-3.5" /> Reload
      </button>
    </div>
  );
}
