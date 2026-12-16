import { create } from "zustand";
import type { RobotState } from "./types";

export interface Selection {
  book?: string;
  page?: number;
  text?: string;
}

/** What the learner is looking at — the tutor reads this to build its context file. */
export interface PageContext {
  route?: string;
  week?: number;
  exercise?: string;
  selection?: Selection;
  lecture?: number;
  note_path?: string;
  include_tests?: boolean;
  include_robot?: boolean;
  test_nodeid?: string;
  fk?: Record<string, unknown>;
  extra?: string;
}

interface TutorRequest {
  question?: string;
  context?: PageContext;
  images?: string[];
  autoSend?: boolean;
}

interface StudioState {
  theme: "light" | "dark";
  setTheme: (t: "light" | "dark") => void;
  angleUnit: "deg" | "rad";
  setAngleUnit: (u: "deg" | "rad") => void;

  page: PageContext;
  setPage: (p: PageContext) => void;
  patchPage: (p: Partial<PageContext>) => void;

  tutorOpen: boolean;
  setTutorOpen: (o: boolean) => void;
  tutorRequest: TutorRequest | null;
  askTutor: (r: TutorRequest) => void;
  clearTutorRequest: () => void;

  paletteOpen: boolean;
  setPaletteOpen: (o: boolean) => void;

  robot: RobotState | null;

  /** this tab is out of date: the server restarted (new token) or the UI was rebuilt */
  stale: "restarted" | "updated" | null;
  setStale: (s: "restarted" | "updated") => void;
  setRobot: (r: RobotState) => void;
}

function initialTheme(): "light" | "dark" {
  const a = document.documentElement.getAttribute("data-theme");
  return a === "dark" ? "dark" : "light";
}

function persist(key: string, value: string) {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* private mode */
  }
}

function read(key: string, fallback: string) {
  try {
    return localStorage.getItem(key) ?? fallback;
  } catch {
    return fallback;
  }
}

export const useStudio = create<StudioState>((set) => ({
  theme: initialTheme(),
  setTheme: (t) => {
    document.documentElement.setAttribute("data-theme", t);
    persist("studio.theme", t);
    set({ theme: t });
  },
  angleUnit: read("studio.angleUnit", "deg") === "rad" ? "rad" : "deg",
  setAngleUnit: (u) => {
    persist("studio.angleUnit", u);
    set({ angleUnit: u });
  },

  page: {},
  setPage: (p) => set({ page: p }),
  patchPage: (p) => set((s) => ({ page: { ...s.page, ...p } })),

  tutorOpen: read("studio.tutorOpen", "0") === "1",
  setTutorOpen: (o) => {
    persist("studio.tutorOpen", o ? "1" : "0");
    set({ tutorOpen: o });
  },
  tutorRequest: null,
  askTutor: (r) => {
    persist("studio.tutorOpen", "1");
    set({ tutorOpen: true, tutorRequest: r });
  },
  clearTutorRequest: () => set({ tutorRequest: null }),

  paletteOpen: false,
  setPaletteOpen: (o) => set({ paletteOpen: o }),

  robot: null,
  setRobot: (r) => set({ robot: r }),

  stale: null,
  setStale: (s) => set((st) => (st.stale === "restarted" ? {} : { stale: s })),
}));
