import { render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import { vi } from "vitest";
import { Markdown } from "@/components/Markdown";
import { ApiError, api } from "@/lib/api";
import { parseManimBlock, repoPath } from "./manimSpec";

vi.mock("@/lib/api", async (orig) => {
  const real = await orig<typeof import("@/lib/api")>();
  return { ...real, api: { get: vi.fn(), post: vi.fn(), put: vi.fn(), del: vi.fn() } };
});
const get = api.get as unknown as ReturnType<typeof vi.fn>;

function wrap(ui: React.ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("manim block spec", () => {
  it("reads file, scene and caption", () => {
    expect(parseManimBlock('{"file": "lesson_02_x.py", "scene": "TurnAboutZ", "caption": "c"}')).toEqual({
      file: "lesson_02_x.py",
      scene: "TurnAboutZ",
      caption: "c",
      quality: undefined,
    });
  });

  it("explains bad blocks in plain words", () => {
    expect(() => parseManimBlock("{nope")).toThrow(/could not be read/);
    expect(() => parseManimBlock('{"scene": "S"}')).toThrow(/needs "file"/);
    expect(() => parseManimBlock('{"file": "../../src/x.py", "scene": "S"}')).toThrow(/isn't a lesson file/);
    expect(() => parseManimBlock('{"file": "C:/x.py", "scene": "S"}')).toThrow(/isn't a lesson file/);
    expect(() => parseManimBlock('{"file": "a.py", "scene": "-o"}')).toThrow(/needs "scene"/);
    expect(() => parseManimBlock('{"file": "a.py", "scene": "S", "quality": "4k"}')).toThrow(/quality/);
  });

  it("resolves files against the lesson folder, or the repo root with a leading /", () => {
    expect(repoPath("lesson_02_x.py", "week01/lessons")).toBe("week01/lessons/lesson_02_x.py");
    expect(repoPath("/learn_manim/lessons/lesson_01_a.py", "week01/lessons")).toBe("learn_manim/lessons/lesson_01_a.py");
    expect(repoPath("week01/lessons/lesson_02_x.py")).toBe("week01/lessons/lesson_02_x.py");
  });
});

describe("videos in markdown", () => {
  it("plays a .mp4 image link as a video from the lesson folder", () => {
    const { container } = wrap(<Markdown text="![turn](media/lesson_02_x/TurnAboutZ.mp4)" baseDir="week01/lessons" />);
    const v = container.querySelector("video")!;
    expect(v).toBeTruthy();
    expect(v.getAttribute("src")).toContain("path=week01%2Flessons%2Fmedia%2Flesson_02_x%2FTurnAboutZ.mp4");
    expect(container.querySelector("img")).toBeNull();
  });

  it("keeps pictures as pictures, and resolves a leading / from the repo root", () => {
    const { container } = wrap(<Markdown text={"![a](a.png)\n\n![b](/week01/results/clip.webm)"} baseDir="week01/notes" />);
    expect(container.querySelector("img")!.getAttribute("src")).toContain("path=week01%2Fnotes%2Fa.png");
    expect(container.querySelector("video")!.getAttribute("src")).toContain("path=week01%2Fresults%2Fclip.webm");
  });
});

describe("manim block in a lesson", () => {
  const block = '```manim\n{"file": "lesson_02_x.py", "scene": "TurnAboutZ", "caption": "B turns about z"}\n```';

  it("offers Render while the scene has no video yet", async () => {
    get.mockImplementation((path: string) =>
      Promise.resolve(
        path === "/api/lessons/scenes"
          ? { file: "week01/lessons/lesson_02_x.py", manim: true, scenes: [{ name: "TurnAboutZ", video: null, still: null }] }
          : { status: "idle", output: "" },
      ),
    );
    const { container } = wrap(<Markdown text={block} baseDir="week01/lessons" />);
    expect(await screen.findByText(/Not rendered yet/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Render video/ })).toBeInTheDocument();
    expect(container.querySelector("[data-manim]")).toBeTruthy();
    expect(screen.getByText("B turns about z")).toBeInTheDocument();
    expect(get).toHaveBeenCalledWith("/api/lessons/scenes", { file: "week01/lessons/lesson_02_x.py" });
  });

  it("plays the rendered video", async () => {
    get.mockImplementation((path: string) =>
      Promise.resolve(
        path === "/api/lessons/scenes"
          ? { manim: true, scenes: [{ name: "TurnAboutZ", video: { path: "week01/lessons/media/lesson_02_x/TurnAboutZ.mp4", mtime: 7, size: 9 }, still: null }] }
          : { status: "idle", output: "" },
      ),
    );
    const { container } = wrap(<Markdown text={block} baseDir="week01/lessons" />);
    await waitFor(() => expect(container.querySelector("video")).toBeTruthy());
    expect(container.querySelector("video")!.getAttribute("src")).toMatch(/TurnAboutZ\.mp4.*&v=7$/);
  });

  it("waits for the tutor to write the file", async () => {
    get.mockImplementation(() => Promise.reject(new ApiError(404, "doesn't exist yet")));
    wrap(<Markdown text={block} baseDir="week01/lessons" />);
    expect(await screen.findByText(/appears here once the tutor writes it/)).toBeInTheDocument();
  });

  it("shows a placeholder while the block is still streaming", () => {
    wrap(<Markdown text={'```manim\n{"file": "lesson_02_x.py", "sc'} baseDir="week01/lessons" streaming />);
    expect(screen.getByText("Drawing the animation…")).toBeInTheDocument();
  });
});
