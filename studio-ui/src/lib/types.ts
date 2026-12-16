export interface ArtifactStatus {
  pattern: string;
  present: boolean;
  paths: string[];
}

export interface WeekSummary {
  week: number;
  title: string;
  start: string;
  end: string;
  artifact: string;
  artifacts: ArtifactStatus[];
  artifacts_present: number;
  artifacts_total: number;
  exercises_done: number;
  exercises_total: number;
  tests_passed: number;
  tests_total: number;
  status: string;
  done_on: string;
  result: string;
  blockers: string;
  headline: string | null;
}

export interface Material {
  kind: "book" | "doc" | "homework" | "lecture" | "link";
  title: string;
  note?: string;
  book?: string;
  ref?: string;
  page?: number;
  available?: boolean;
  book_short?: string;
  solution?: string;
  n?: number;
  url?: string;
}

export interface Exercise {
  id: string;
  title: string;
  summary?: string;
  steps?: string[];
  files?: string[];
  tests?: string[];
  where?: "robot" | "eval" | "notes" | "lessons" | null;
  done?: boolean;
}

export interface Manifest {
  week: number;
  title: string;
  start: string;
  end: string;
  artifact: { description: string; files: string[]; tests: string[] };
  objectives: string[];
  materials: Material[];
  exercises: Exercise[];
}

export interface WeekDetail {
  manifest: Manifest;
  readme: string;
  summary: WeekSummary;
  completion: { ok: boolean; reasons: string[] };
}

export interface TestResult {
  nodeid: string;
  file: string;
  name: string;
  status: "passed" | "failed" | "error" | "skipped";
  time: number;
  message: string;
  details: string;
  kind: "pass" | "todo" | "fail" | "error" | "skip";
  hint: string;
}

export interface TestRunSummary {
  id: string;
  target: string;
  started: string;
  finished: string | null;
  passed: number;
  failed: number;
  errors: number;
  skipped: number;
  total: number;
}

export interface Book {
  id: string;
  title: string;
  short: string;
  author?: string;
  edition?: string;
  kind: "textbook" | "handout" | "homework" | "solution" | "paper";
  available: boolean;
  path: string | null;
  pages: number | null;
  chapters: Record<string, { title: string; page: number }>;
  sections: Record<string, number>;
  section_titles?: Record<string, string>;
  solution?: string;
  url?: string;
  last?: { page: number; zoom: number | null; updated: string } | null;
}

export interface OutlineItem {
  title: string;
  page: number | null;
  children: OutlineItem[];
}

export interface RobotState {
  connected: boolean;
  mode: "sim" | "real" | null;
  torque: boolean;
  motion_enabled: boolean;
  moving: boolean;
  goal_deg: Record<string, number> | null;
  q_deg: Record<string, number> | null;
  q_rad: number[] | null;
  hz: number;
  latency_ms: number;
  error: string | null;
}

export interface TutorMessage {
  id: number;
  role: "user" | "assistant";
  content: string;
  meta: Record<string, any>;
  created: string;
}

export interface Conversation {
  id: string;
  week: number | null;
  title: string;
  claude_session_id: string | null;
  created: string;
  updated: string;
  messages?: TutorMessage[];
  running?: boolean;
}

export interface TrialRow {
  ts: string;
  run_id: string;
  policy: string;
  task: string;
  env: string;
  trial: number;
  seed: string;
  success: number;
  false_action: number;
  notes: string;
}

export interface EvalSession {
  id: string;
  week: number;
  policy: string;
  task: string;
  env: string;
  n: number;
  csv_path: string;
  positions: { id: string | number; label: string; photo: string | null }[];
  created: string;
  finished: string | null;
  trials?: TrialRow[];
  done: number;
  k: number;
  false_actions: number;
  ci: [number, number];
  can_undo: boolean;
}

export interface SummaryRow {
  policy: string;
  task: string;
  env: string;
  n: number;
  k: number;
  rate: number;
  lo: number;
  hi: number;
}

export interface CompareRow {
  task: string;
  env: string;
  paired: boolean;
  test: string;
  a: string;
  b: string;
  ka: number;
  na: number;
  kb: number;
  nb: number;
  diff: number;
  newcombe: [number, number];
  bootstrap: [number, number];
  h: number;
  h_label: string;
  p: number;
}
