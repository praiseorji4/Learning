import { Link } from "react-router-dom";
import { Bot, MessageCircleQuestion, Moon, Search, Sun, WifiOff } from "lucide-react";
import { api } from "@/lib/api";
import { useStudio } from "@/lib/store";
import { useSocketStatus } from "@/lib/ws";
import { cn } from "@/lib/utils";
import { Button, Kbd, Tip } from "./ui";

function RobotChip() {
  const r = useStudio((s) => s.robot);
  if (!r?.connected)
    return (
      <Link to="/robot" className="hidden sm:inline-flex items-center gap-1.5 rounded-full border border-line px-2.5 h-7 text-[12px] text-ink2 hover:bg-ink/[0.04]">
        <Bot className="h-3.5 w-3.5" /> Arm offline
      </Link>
    );
  return (
    <div className="flex items-center gap-1.5">
      <Link
        to="/robot"
        className="inline-flex items-center gap-1.5 rounded-full border border-line px-2.5 h-7 text-[12px] hover:bg-ink/[0.04]"
        title={r.error ?? undefined}
      >
        <span className={cn("h-2 w-2 rounded-full", r.error ? "bg-warn" : "bg-good", r.moving && "animate-pulse2")} />
        {r.mode === "sim" ? "Simulated arm" : "SO-101"} · <span className="tabular">{r.hz.toFixed(0)} Hz</span>
        {r.torque && <span className="text-[11px] font-semibold text-serious">TORQUE</span>}
      </Link>
      {(r.torque || r.moving) && (
        <Tip content="Emergency stop: cancel motion and cut torque (Esc)">
          <Button variant="danger" size="sm" onClick={() => api.post("/api/robot/stop")} className="font-bold tracking-wide">
            STOP
          </Button>
        </Tip>
      )}
    </div>
  );
}

export function TopBar() {
  const { theme, setTheme, setPaletteOpen, tutorOpen, setTutorOpen } = useStudio();
  const ws = useSocketStatus();
  return (
    <header className="flex h-14 shrink-0 items-center gap-3 border-b border-line bg-surface/80 backdrop-blur px-4">
      <button
        onClick={() => setPaletteOpen(true)}
        className="flex h-9 w-full max-w-md items-center gap-2 rounded-lg border border-line bg-raised px-3 text-[13px] text-muted hover:border-ink/20"
      >
        <Search className="h-4 w-4" />
        <span className="flex-1 text-left">Jump to a week, book page, action…</span>
        <Kbd>Ctrl</Kbd>
        <Kbd>K</Kbd>
      </button>
      <div className="ml-auto flex items-center gap-2">
        {ws !== "open" && (
          <Tip content="Live connection to the local server lost — reconnecting">
            <span className="inline-flex items-center gap-1 text-[12px] text-serious">
              <WifiOff className="h-3.5 w-3.5" /> offline
            </span>
          </Tip>
        )}
        <RobotChip />
        <Tip content={theme === "dark" ? "Light theme" : "Dark theme"}>
          <Button variant="ghost" size="icon" aria-label="Toggle theme" onClick={() => setTheme(theme === "dark" ? "light" : "dark")}>
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </Button>
        </Tip>
        <Button variant={tutorOpen ? "subtle" : "primary"} size="md" onClick={() => setTutorOpen(!tutorOpen)} aria-pressed={tutorOpen}>
          <MessageCircleQuestion className="h-4 w-4" />
          <span className="hidden sm:inline">Ask tutor</span>
          <span className="hidden lg:inline-flex opacity-80">
            <Kbd>Ctrl</Kbd>
            <Kbd>/</Kbd>
          </span>
        </Button>
      </div>
    </header>
  );
}
