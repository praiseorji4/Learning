// A taught lesson: watch, learn, walk through the code, do, the task, and only then the questions.
import { render, screen, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import { api } from "@/lib/api";
import GuidedLesson from "./GuidedLesson";
import type { Lesson, TrackInfo } from "./LessonsPage";

vi.mock("@/lib/api", async (orig) => {
  const real = await orig<typeof import("@/lib/api")>();
  return { ...real, api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), del: vi.fn() } };
});
const get = api.get as unknown as ReturnType<typeof vi.fn>;

const track: TrackInfo = { id: "microros", title: "micro-ROS lessons", short: "micro-ROS", subtitle: "", dir: "microros/lessons", week: null, steps: [] };
const les: Lesson = {
  n: 1,
  title: "hello, one node that counts",
  learn: "One node, one publisher, one timer.",
  file: "",
  path: "",
  readings: [],
  status: "in progress",
  conv_id: null,
  updated: null,
  file_exists: false,
  video: "microros-l1",
  video_info: { id: "microros-l1", title: "One node that counts", summary: "The board, the agent and the graph.", file: "videos/microros/lesson1_node.py", full: { path: "videos/microros/media/lesson1_node/lesson1_node_full.mp4", mtime: 7 } },
  teach: [
    { title: "Three machines", text: "The **board** runs your code. The agent speaks DDS for it." },
    {
      title: "A function",
      text: "Every program starts in a function.",
      file: "cpp_basics/01_build.cpp",
      code: "int main() {\n  return 0;\n}",
      first_line: 3,
      last_line: 5,
      cmd: "g++ -o /tmp/ex 01_build.cpp && /tmp/ex",
      see: "hello",
    },
  ],
  do: [{ text: "Upload lesson 1.", cmd: 'PLATFORMIO_BUILD_FLAGS="-DLESSON=1" pio run -e yahboom -t upload' }],
  check: ["Why a beep and not a printed error?"],
  check_answers: ["Serial carries micro-ROS's own bytes."],
  read: [
    {
      file: "src/lesson1_hello.cpp",
      code: "static void timer_cb(rcl_timer_t *t, int64_t, uintptr_t) {\n  msg.data++;\n}",
      first_line: 28,
      last_line: 30,
      explain: "The executor calls timer_cb once a second. msg.data++ adds one to the number in the message.",
      q: ["Who calls timer_cb?"],
      a: ["The executor, inside spin_some."],
    },
  ],
  make: { text: "Write lesson 1 yourself.", skeleton: "skeletons/lesson1_skeleton.cpp", steps: [{ text: "Copy the skeleton.", cmd: "cp a b" }] },
};
const emptyLog = { prequiz: [], checks: [], reads: [], takeaway: "", confusion: "", updated: null };

function wrap(ui: React.ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("a taught lesson page", () => {
  beforeEach(() => get.mockReset().mockResolvedValue(emptyLog));

  it("teaches before it asks: watch, learn, walk through, do, task, check yourself, what stuck", async () => {
    wrap(<GuidedLesson track={track} les={les} ns={[0, 1, 2]} />);
    await screen.findByRole("region", { name: /Watch/ });
    const titles = screen.getAllByRole("region").map((r) => r.getAttribute("aria-label"));
    expect(titles).toEqual([
      "1 · Watch",
      "2 · Learn",
      "3 · Walk through the code",
      "4 · Do it",
      "5 · Your task",
      "6 · Check yourself",
      "7 · What stuck",
    ]);
    expect(screen.queryByLabelText("Guess 1")).toBeNull(); // no pre-quiz
  });

  it("plays the narrated video, or says how to render it", async () => {
    const { container, unmount } = wrap(<GuidedLesson track={track} les={les} ns={[0, 1, 2]} />);
    await screen.findByRole("region", { name: /Watch/ });
    expect(container.querySelector("video")!.getAttribute("src")).toContain("lesson1_node_full.mp4");
    unmount();
    const unrendered = { ...les, video_info: { ...les.video_info!, full: null } };
    wrap(<GuidedLesson track={track} les={unrendered} ns={[0, 1, 2]} />);
    const watch = await screen.findByRole("region", { name: /Watch/ });
    expect(watch.textContent).toContain("./studio render-videos --id microros-l1");
  });

  it("teaches with prose, code and a command to try", async () => {
    wrap(<GuidedLesson track={track} les={les} ns={[0, 1, 2]} />);
    const learn = await screen.findByRole("region", { name: /Learn/ });
    expect(within(learn).getByText("board").tagName).toBe("STRONG"); // Markdown
    expect(within(learn).getByText("int main() {")).toBeInTheDocument();
    expect(within(learn).getByText("g++ -o /tmp/ex 01_build.cpp && /tmp/ex")).toBeInTheDocument();
    expect(within(learn).getByText("hello")).toBeInTheDocument();
  });

  it("explains the code openly and keeps every question for the end", async () => {
    wrap(<GuidedLesson track={track} les={les} ns={[0, 1, 2]} />);
    const walk = await screen.findByRole("region", { name: /Walk through the code/ });
    expect(walk.textContent).toContain("The executor calls timer_cb once a second.");
    expect(within(walk).queryAllByRole("textbox")).toHaveLength(0);
    const check = screen.getByRole("region", { name: /Check yourself/ });
    expect(within(check).getByLabelText("Answer 1")).toBeInTheDocument();
    expect(within(check).getByLabelText("Code answer 1")).toBeInTheDocument();
    expect(within(check).getByText(/Who calls timer_cb\?/)).toBeInTheDocument();
  });

  it("goes back to lesson 0 from lesson 1", async () => {
    wrap(<GuidedLesson track={track} les={les} ns={[0, 1, 2]} />);
    await screen.findByRole("region", { name: /Watch/ });
    expect(screen.getByRole("button", { name: /Lesson 0/ })).toBeInTheDocument();
    expect(screen.getByText(/lesson 1 of 2/)).toBeInTheDocument();
  });
});
