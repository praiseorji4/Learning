import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import { api } from "@/lib/api";
import { currentStep } from "@/features/lessons/LessonView";
import { SectionVideoPlayer, UnitChecklist, segmentClock, type SectionVideo, type Unit } from "./study";

vi.mock("@/lib/api", async (orig) => {
  const real = await orig<typeof import("@/lib/api")>();
  return { ...real, api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), del: vi.fn() } };
});
const get = api.get as unknown as ReturnType<typeof vi.fn>;
const put = api.put as unknown as ReturnType<typeof vi.fn>;
const post = api.post as unknown as ReturnType<typeof vi.fn>;

function wrap(ui: React.ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
}

const video: SectionVideo = {
  id: "right-hand-rule",
  book: "craig",
  section: "2.2",
  title: "The right-hand rule",
  summary: "Curl your fingers from x to y.",
  file: "videos/craig/s2_2_right_hand_rule.py",
  exists: true,
  scenes: ["LookFromAbove", "ThumbAndCurl"],
  scene_outputs: {},
  full: null,
  stale: false,
};

const unit: Unit = {
  done: 1,
  total: 3,
  steps: [
    { kind: "prequiz", ref: "cs223a:2", label: "Pre-quiz: try these before you study", questions: ["Which way is z?", "What is x × y?"], answers: [], updated: null, status: "todo" },
    { kind: "video", ref: "right-hand-rule", label: "Video: The right-hand rule", video, status: "done", takeaway: "curl x to y", confusion: "" },
    { kind: "book", book: "craig", ref: "2.8", label: "Craig §2.8", page: 54, optional: false, status: "todo", takeaway: "", confusion: "" },
    { kind: "lecture", ref: "3:47-55", label: "Lecture 3", lecture: 3, start_s: 2820, end_s: 3300, approx: true, optional: false, video: { id: "abc", duration_s: 4500 }, status: "todo", takeaway: "", confusion: "" },
    { kind: "lesson", ref: "cs223a:2", label: "Lesson 2 with the tutor", status: "todo" },
  ],
};

describe("study flow", () => {
  beforeEach(() => {
    get.mockReset();
    put.mockReset();
    post.mockReset();
  });

  it("formats lecture minutes as an estimate", () => {
    expect(segmentClock({ start_s: 2820, end_s: 3300, approx: true })).toBe("≈47:00–55:00");
    expect(segmentClock({ start_s: 0, end_s: 4500, approx: false })).toBe("whole lecture");
  });

  it("the diagnostic (Step 0) doesn't move the step tracker; a recap step still counts", () => {
    expect(currentStep(["## Step 0 · Diagnostic"])).toBe(0);
    expect(currentStep(["## Step 0 · Diagnostic", "## Step 1 · Picture (recap)"])).toBe(1);
  });

  it("lists the unit in study order with progress and opens the lecture at its minutes", async () => {
    get.mockImplementation((path: string) => {
      if (path.endsWith("/unit")) return Promise.resolve(unit);
      return Promise.resolve({ entries: [] });
    });
    const onLecture = vi.fn();
    wrap(<UnitChecklist track="cs223a" n={2} onLecture={onLecture} />);
    expect(await screen.findByText("1/3 before the lesson")).toBeInTheDocument();
    const items = screen.getAllByRole("listitem").map((li) => li.textContent ?? "");
    expect(items[0]).toContain("Pre-quiz");
    expect(items[1]).toContain("The right-hand rule");
    expect(items[2]).toContain("Craig §2.8");
    expect(items[3]).toContain("≈47:00–55:00");
    expect(items[4]).toContain("Lesson 2 with the tutor");
    expect(screen.getByRole("link", { name: /Craig §2.8/ })).toHaveAttribute("href", "/read/craig?page=54");
    fireEvent.click(screen.getByText(/Lecture 3/));
    expect(onLecture).toHaveBeenCalledWith(expect.objectContaining({ lecture: 3, start_s: 2820 }));
  });

  it("shows a web reading as a link that opens in a new tab and can be marked read", async () => {
    const withLink: Unit = {
      ...unit,
      steps: [
        { kind: "link", ref: "mj-overview", url: "https://mujoco.readthedocs.io/en/stable/overview.html", label: "MuJoCo Overview", optional: false, status: "todo", takeaway: "", confusion: "" },
        unit.steps[unit.steps.length - 1],
      ],
    };
    get.mockImplementation((path: string) => (path.endsWith("/unit") ? Promise.resolve(withLink) : Promise.resolve({ entries: [] })));
    put.mockResolvedValue({});
    wrap(<UnitChecklist track="mujoco" n={1} onLecture={() => {}} />);
    const a = await screen.findByRole("link", { name: /MuJoCo Overview/ });
    expect(a).toHaveAttribute("href", "https://mujoco.readthedocs.io/en/stable/overview.html");
    expect(a).toHaveAttribute("target", "_blank");
    expect(a).toHaveAttribute("rel", expect.stringContaining("noopener"));
    fireEvent.click(screen.getByRole("button", { name: "Mark MuJoCo Overview read" }));
    const dialog = await screen.findByRole("dialog");
    fireEvent.click(within(dialog).getByRole("button", { name: /Mark read/ }));
    await waitFor(() => expect(put).toHaveBeenCalledWith("/api/study", expect.objectContaining({ kind: "link", ref: "mj-overview", status: "done" })));
  });

  it("marks a Craig section read with a takeaway and a confusion", async () => {
    get.mockImplementation((path: string) => (path.endsWith("/unit") ? Promise.resolve(unit) : Promise.resolve({ entries: [] })));
    put.mockResolvedValue({});
    wrap(<UnitChecklist track="cs223a" n={2} onLecture={() => {}} />);
    fireEvent.click(await screen.findByRole("button", { name: "Mark Craig §2.8 read" }));
    const dialog = await screen.findByRole("dialog");
    const [take, conf] = within(dialog).getAllByRole("textbox");
    fireEvent.change(take, { target: { value: "X-Y-Z fixed = Z-Y-X Euler" } });
    fireEvent.change(conf, { target: { value: "why the order reverses" } });
    fireEvent.click(within(dialog).getByRole("button", { name: /Mark read/ }));
    await waitFor(() =>
      expect(put).toHaveBeenCalledWith("/api/study", { kind: "craig", ref: "2.8", status: "done", takeaway: "X-Y-Z fixed = Z-Y-X Euler", confusion: "why the order reverses" }),
    );
  });

  it("saves pre-quiz answers", async () => {
    get.mockImplementation((path: string) => (path.endsWith("/unit") ? Promise.resolve(unit) : Promise.resolve({ entries: [] })));
    post.mockResolvedValue({});
    wrap(<UnitChecklist track="cs223a" n={2} onLecture={() => {}} />);
    fireEvent.click(await screen.findByText(/Pre-quiz: try these/));
    const dialog = await screen.findByRole("dialog");
    fireEvent.change(within(dialog).getAllByRole("textbox")[0], { target: { value: "up, out of the table" } });
    fireEvent.click(within(dialog).getByRole("button", { name: "Save answers" }));
    await waitFor(() => expect(post).toHaveBeenCalledWith("/api/tracks/cs223a/lessons/2/prequiz", { answers: ["up, out of the table", ""] }));
  });

  it("offers to render a section video that isn't rendered yet, and plays one that is", async () => {
    get.mockResolvedValue({ status: "idle", output: "", video });
    post.mockResolvedValue({});
    const { unmount } = wrap(<SectionVideoPlayer video={video} />);
    fireEvent.click(await screen.findByRole("button", { name: /Render video/ }));
    await waitFor(() => expect(post).toHaveBeenCalledWith("/api/videos/render", { id: "right-hand-rule", quality: "medium", force: false }));
    unmount();

    const full = { path: "videos/craig/media/s2_2_right_hand_rule/s2_2_right_hand_rule_full.mp4", mtime: 5, size: 10 };
    get.mockResolvedValue({ status: "idle", output: "", video: { ...video, full } });
    const { container } = wrap(<SectionVideoPlayer video={{ ...video, full }} />);
    await waitFor(() => expect(container.querySelector("video")?.getAttribute("src")).toContain("s2_2_right_hand_rule_full.mp4"));
  });
});
