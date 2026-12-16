import { lazy, Suspense, useEffect } from "react";
import { Route, Routes, useLocation, useNavigate } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { Sidebar } from "./components/Sidebar";
import { TopBar } from "./components/TopBar";
import { StaleBanner } from "./components/StaleBanner";
import { CommandPalette } from "./components/CommandPalette";
import { Loading } from "./components/ui";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { TutorDrawer } from "./features/tutor/TutorDrawer";
import { Dashboard } from "./features/dashboard/Dashboard";
import { WeekPage } from "./features/week/WeekPage";
import { api } from "./lib/api";
import { useStudio } from "./lib/store";
import { useTopic } from "./lib/ws";
import type { RobotState } from "./lib/types";

const LibraryPage = lazy(() => import("./features/reader/LibraryPage"));
const ReaderPage = lazy(() => import("./features/reader/ReaderPage"));
const LecturePage = lazy(() => import("./features/reader/LecturePage"));
const NotesPage = lazy(() => import("./features/notes/NotesPage"));
const RobotPage = lazy(() => import("./features/robot/RobotPage"));
const EvalPage = lazy(() => import("./features/eval/EvalPage"));
const SettingsPage = lazy(() => import("./features/settings/SettingsPage"));
const GuidePage = lazy(() => import("./features/guide/GuidePage"));
const LessonsPage = lazy(() => import("./features/lessons/LessonsPage"));
const LessonView = lazy(() => import("./features/lessons/LessonView"));

function useGlobalEffects() {
  const setRobot = useStudio((s) => s.setRobot);
  const qc = useQueryClient();
  const loc = useLocation();
  const setPage = useStudio((s) => s.setPage);

  useTopic("hello", (d) => d?.robot && setRobot(d.robot as RobotState));
  useTopic("robot", (d) => setRobot(d as RobotState));
  useTopic("tests", (d) => {
    if (d?.event === "done") {
      qc.invalidateQueries({ queryKey: ["tests"] });
      qc.invalidateQueries({ queryKey: ["dashboard"] });
      qc.invalidateQueries({ queryKey: ["week"] });
    }
  });

  // first launch: open the Guide once
  const navigate = useNavigate();
  useEffect(() => {
    api
      .get<{ value: boolean | null }>("/api/flags/guide_seen")
      .then((r) => {
        if (!r.value) {
          api.put("/api/flags/guide_seen", { value: true }).catch(() => {});
          if (window.location.pathname === "/") navigate("/guide");
        }
      })
      .catch(() => {});
  }, [navigate]);

  // reset per-page tutor context on navigation (pages re-populate it)
  useEffect(() => {
    setPage({ route: loc.pathname + loc.search });
  }, [loc.pathname, loc.search, setPage]);

  // study-time tracking: 30 s heartbeats while the tab is visible and you were active in the last 5 min
  useEffect(() => {
    let lastActive = Date.now();
    const mark = () => (lastActive = Date.now());
    const evs = ["mousemove", "keydown", "scroll", "pointerdown"];
    evs.forEach((e) => window.addEventListener(e, mark, { passive: true }));
    const iv = setInterval(() => {
      if (document.visibilityState === "visible" && Date.now() - lastActive < 5 * 60_000) {
        api.post("/api/activity/heartbeat", { seconds: 30 }).catch(() => {});
      }
    }, 30_000);
    return () => {
      clearInterval(iv);
      evs.forEach((e) => window.removeEventListener(e, mark));
    };
  }, []);

  // global shortcuts: Ctrl+K palette, Ctrl+/ tutor, Esc STOP while the arm is moving or torque is on
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const st = useStudio.getState();
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        st.setPaletteOpen(!st.paletteOpen);
      } else if ((e.ctrlKey || e.metaKey) && e.key === "/") {
        e.preventDefault();
        st.setTutorOpen(!st.tutorOpen);
      } else if (e.key === "Escape" && st.robot?.connected && (st.robot.moving || st.robot.torque)) {
        api.post("/api/robot/stop").catch(() => {});
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);
}

export function App() {
  useGlobalEffects();
  const loc = useLocation();
  const tutorOpen = useStudio((s) => s.tutorOpen);
  return (
    <div className="flex h-full">
      <Sidebar />
      <div className="flex min-w-0 flex-1 flex-col">
        <TopBar />
        <StaleBanner />
        <div className="flex min-h-0 flex-1">
          <main className="min-w-0 flex-1 overflow-auto" id="main">
            <ErrorBoundary key={loc.pathname}>
            <Suspense fallback={<Loading />}>
              <Routes>
                <Route path="/" element={<Dashboard />} />
                <Route path="/week/:n" element={<WeekPage />} />
                <Route path="/library" element={<LibraryPage />} />
                <Route path="/read/:book" element={<ReaderPage />} />
                <Route path="/lecture/:n" element={<LecturePage />} />
                <Route path="/notes" element={<NotesPage />} />
                <Route path="/robot" element={<RobotPage />} />
                <Route path="/eval" element={<EvalPage />} />
                <Route path="/settings" element={<SettingsPage />} />
                <Route path="/guide" element={<GuidePage />} />
                <Route path="/lessons" element={<LessonsPage />} />
                <Route path="/lessons/:n" element={<LessonView />} />
                <Route path="/lessons/:track/:n" element={<LessonView />} />
                <Route path="*" element={<div className="p-8 text-ink2">Page not found.</div>} />
              </Routes>
            </Suspense>
            </ErrorBoundary>
          </main>
          {tutorOpen && <TutorDrawer />}
        </div>
      </div>
      <CommandPalette />
    </div>
  );
}
