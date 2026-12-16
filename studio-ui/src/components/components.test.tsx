import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { Markdown } from "./Markdown";
import { CIForest } from "./charts";
import { qs } from "@/lib/api";

describe("Markdown", () => {
  it("turns studio:// links into book citation chips", () => {
    render(
      <MemoryRouter>
        <Markdown text="See [Craig §3.4, p. 81](studio://read/craig?page=81) for frames." />
      </MemoryRouter>,
    );
    const chip = screen.getByRole("button", { name: /Craig §3.4, p. 81/ });
    expect(chip).toHaveAttribute("title", "Open craig at PDF page 81");
  });

  it("renders LaTeX with KaTeX, including \\( \\) delimiters", () => {
    const { container } = render(
      <MemoryRouter>
        <Markdown text={"Inline $\\alpha_{i-1}$ and \\(\\theta_i\\), display:\n\n$$T = R_x(\\alpha)$$"} />
      </MemoryRouter>,
    );
    expect(container.querySelectorAll(".katex").length).toBeGreaterThanOrEqual(3);
  });

  it("resolves relative images against the notes folder with the token", () => {
    const { container } = render(
      <MemoryRouter>
        <Markdown text="![sketch](img/a.jpg)" baseDir="week01/notes" />
      </MemoryRouter>,
    );
    const src = container.querySelector("img")!.getAttribute("src")!;
    expect(src).toContain("/api/files/raw?path=week01%2Fnotes%2Fimg%2Fa.jpg");
    expect(src).toContain("t=");
  });
});

describe("CIForest", () => {
  it("shows rate, k/n and the Wilson interval for each row", () => {
    render(<CIForest rows={[{ key: "a", label: "ACT-v1", k: 16, n: 20, rate: 0.8, lo: 0.584, hi: 0.919 }]} />);
    expect(screen.getByText("ACT-v1")).toBeInTheDocument();
    expect(screen.getByText("80%")).toBeInTheDocument();
    expect(screen.getByText(/16\/20 · \[58%, 92%\]/)).toBeInTheDocument();
  });
});

describe("qs", () => {
  it("encodes arrays as repeated keys and skips empty values", () => {
    expect(qs({ paths: ["a.csv", "b.csv"], metric: "success", x: undefined })).toBe("?paths=a.csv&paths=b.csv&metric=success");
  });
});
