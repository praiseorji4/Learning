import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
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
const put = api.put as unknown as ReturnType<typeof vi.fn>;
const post = api.post as unknown as ReturnType<typeof vi.fn>;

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
  prequiz: ["What number does /hello_count start at?"],
  do: [
    { text: "Open two terminals." },
    {
      text: "Build lesson 1 and upload it.",
      cmd: 'PLATFORMIO_BUILD_FLAGS="-DLESSON=1" pio run -e yahboom -t upload',
      see: "[SUCCESS] Took 40 seconds",
      if: [{ you_see: "Failed to connect to ESP32-S3", do: "Hold BOOT, tap Reset, release BOOT, and upload again." }],
    },
  ],
  check: ["Why a beep and not a printed error?", "Where does Serial go with CDC on?"],
  check_answers: ["Serial carries micro-ROS's own bytes.", "The S3's own USB."],
  reference: "~/robot/docs/microros_course.html, section 4",
};
const emptyLog = { prequiz: [], checks: [], takeaway: "", confusion: "", updated: null };

function wrap(ui: React.ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("a guided lesson page", () => {
  beforeEach(() => {
    get.mockReset();
    put.mockReset();
    post.mockReset();
  });

  it("shows the guesses, the numbered steps and the checks, with no tutor needed", async () => {
    get.mockResolvedValue(emptyLog);
    const { container } = wrap(<GuidedLesson track={track} les={les} count={5} />);
    expect(await screen.findByLabelText("Guess 1")).toBeInTheDocument();
    const steps = screen.getByRole("list", { name: "Steps" });
    expect(within(steps).getAllByRole("listitem")).toHaveLength(2);
    expect(within(steps).getByText(les.do![1].cmd!)).toBeInTheDocument();
    expect(within(steps).getByText("[SUCCESS] Took 40 seconds")).toBeInTheDocument();
    const fix = container.querySelector("details")!;
    expect(fix.open).toBe(false); // the fixes stay folded until needed
    expect(fix.textContent).toContain("Hold BOOT");
    expect(screen.getByLabelText("Answer 2")).toBeInTheDocument();
    expect(screen.getByText(/microros_course\.html/)).toBeInTheDocument();
    expect(container.textContent).not.toMatch(/tutor|Claude/i);
  });

  it("keeps the model answer hidden until you have saved your own", async () => {
    get.mockResolvedValue({ ...emptyLog, checks: ["It would corrupt the stream.", ""] });
    wrap(<GuidedLesson track={track} les={les} count={5} />);
    expect(await screen.findByText("Serial carries micro-ROS's own bytes.")).toBeInTheDocument();
    expect(screen.queryByText("The S3's own USB.")).not.toBeInTheDocument();
  });

  it("copies a command with one click", async () => {
    get.mockResolvedValue(emptyLog);
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.assign(navigator, { clipboard: { writeText } });
    wrap(<GuidedLesson track={track} les={les} count={5} />);
    fireEvent.click(await screen.findByRole("button", { name: "Copy step 2's command" }));
    expect(writeText).toHaveBeenCalledWith(les.do![1].cmd);
  });

  it("Mark done saves what you typed, then marks the lesson done", async () => {
    get.mockResolvedValue(emptyLog);
    post.mockResolvedValue(emptyLog);
    put.mockResolvedValue({ ok: true });
    wrap(<GuidedLesson track={track} les={les} count={5} />);
    fireEvent.change(await screen.findByLabelText("Guess 1"), { target: { value: "0" } });
    fireEvent.change(screen.getByLabelText("Answer 1"), { target: { value: "Serial is busy." } });
    fireEvent.change(screen.getByLabelText("What stuck"), { target: { value: "Static objects." } });
    fireEvent.click(screen.getByRole("button", { name: /Mark lesson done/ }));
    await waitFor(() => expect(put).toHaveBeenCalledWith("/api/tracks/microros/lessons/1/status", { status: "done" }));
    expect(post).toHaveBeenCalledWith("/api/tracks/microros/lessons/1/prequiz", { answers: ["0"] });
    expect(post).toHaveBeenCalledWith("/api/tracks/microros/lessons/1/log", { checks: ["Serial is busy.", ""], takeaway: "Static objects.", confusion: "" });
  });
});
